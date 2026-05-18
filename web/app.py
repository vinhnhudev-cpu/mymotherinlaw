"""
FastAPI web server — serves the dashboard and handles scheduled data refresh.
"""

from __future__ import annotations
import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pytz
import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse

# Resolve paths relative to this file
_HERE     = Path(__file__).resolve().parent
DATA_FILE = _HERE / "data" / "latest.json"
HTML_FILE = _HERE / "templates" / "index.html"
DATA_FILE.parent.mkdir(exist_ok=True)

# Add repo root to sys.path so wealth_builder package is importable
sys.path.insert(0, str(_HERE.parent))

SYDNEY_TZ = pytz.timezone("Australia/Sydney")

# ── App state ──────────────────────────────────────────────────────────────
_status: dict = {"state": "idle", "last_updated": None, "error": None}
_refresh_lock = asyncio.Lock()
_executor     = ThreadPoolExecutor(max_workers=2)

# ── WebSocket connection manager ───────────────────────────────────────────
class WSManager:
    def __init__(self):
        self._conns: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._conns.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._conns:
            self._conns.remove(ws)

    async def broadcast(self, payload: dict):
        dead = []
        for ws in self._conns:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

ws_manager = WSManager()

# ── Data refresh ───────────────────────────────────────────────────────────
def _blocking_fetch() -> tuple[dict, dict]:
    """Run in thread pool — yfinance and Claude calls are blocking."""
    from wealth_builder.market_data import fetch_all
    from wealth_builder.insights   import generate_insights
    market_data = fetch_all()
    insights    = generate_insights(market_data)
    return market_data, insights


async def refresh_data():
    global _status
    if _refresh_lock.locked():
        return
    async with _refresh_lock:
        _status = {**_status, "state": "refreshing", "error": None}
        await ws_manager.broadcast({"type": "status", "status": _status})
        try:
            loop = asyncio.get_running_loop()
            market_data, insights = await loop.run_in_executor(_executor, _blocking_fetch)
            ts = datetime.now(SYDNEY_TZ).isoformat()
            payload = {"market_data": market_data, "insights": insights, "timestamp": ts}
            DATA_FILE.write_text(json.dumps(payload, indent=2))
            _status = {"state": "idle", "last_updated": ts, "error": None}
            payload.update({"type": "update", "status": _status})
            await ws_manager.broadcast(payload)
        except Exception as e:
            _status = {**_status, "state": "error", "error": str(e)}
            await ws_manager.broadcast({"type": "status", "status": _status})


# ── FastAPI app ────────────────────────────────────────────────────────────
app = FastAPI(title="Wealth Builder")

@app.on_event("startup")
async def _startup():
    global _status
    scheduler = AsyncIOScheduler(timezone=SYDNEY_TZ)
    scheduler.add_job(refresh_data, "cron", hour=8, minute=0)
    scheduler.start()
    if DATA_FILE.exists():
        try:
            saved = json.loads(DATA_FILE.read_text())
            _status["last_updated"] = saved.get("timestamp")
        except Exception:
            pass
    else:
        asyncio.create_task(refresh_data())


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(HTML_FILE.read_text())


@app.get("/api/latest")
async def api_latest():
    if DATA_FILE.exists():
        return JSONResponse(json.loads(DATA_FILE.read_text()))
    return JSONResponse({"type": "no_data"})


@app.get("/api/status")
async def api_status():
    return _status


@app.post("/api/refresh")
async def api_refresh():
    if _status["state"] != "refreshing":
        asyncio.create_task(refresh_data())
        return {"ok": True}
    return {"ok": False, "reason": "Already refreshing"}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)


def serve(host: str = "0.0.0.0", port: int = 8888):
    uvicorn.run("web.app:app", host=host, port=port, reload=False)
