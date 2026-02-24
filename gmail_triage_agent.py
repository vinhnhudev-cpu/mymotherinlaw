#!/usr/bin/env python3
"""Gmail Triage Agent — uses Claude to categorize and prioritize your inbox.

Setup:
  1. pip install google-auth-oauthlib google-api-python-client anthropic
  2. Create OAuth credentials at console.cloud.google.com:
       - Enable the Gmail API for your project
       - Create an OAuth 2.0 Client ID  (Desktop app)
       - Download and save as credentials.json in this directory
  3. export ANTHROPIC_API_KEY=sk-ant-...
  4. python gmail_triage_agent.py --dry-run --max 5
     (first run opens a browser for Gmail authorization)

Usage:
  python gmail_triage_agent.py --dry-run --max 5   # safe preview
  python gmail_triage_agent.py --max 30             # apply Triage/* labels
"""

import argparse
import base64
import json
import os
import re
import sys
from email.utils import parseaddr
from pathlib import Path

import anthropic
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ── Config ────────────────────────────────────────────────────────────────────

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"
MODEL = "claude-opus-4-6"

CATEGORIES = {
    "URGENT":           "🔴 Urgent — needs immediate attention",
    "ACTION_REQUIRED":  "🟡 Action required — needs a response or action",
    "FYI":              "🟢 FYI — informational, no action needed",
    "NEWSLETTER":       "📰 Newsletter / marketing",
    "SPAM":             "🗑️  Spam / unwanted",
}

# ── Gmail helpers ─────────────────────────────────────────────────────────────

def get_gmail_service():
    """Authenticate (OAuth2) and return a Gmail API service object."""
    creds = None
    if Path(TOKEN_FILE).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not Path(CREDENTIALS_FILE).exists():
                print(
                    f"\nERROR: {CREDENTIALS_FILE} not found.\n\n"
                    "Download your OAuth credentials from Google Cloud Console:\n"
                    "  1. Go to console.cloud.google.com\n"
                    "  2. Enable the Gmail API for your project\n"
                    "  3. Create an OAuth 2.0 Client ID  (Desktop app)\n"
                    f"  4. Save the downloaded JSON as '{CREDENTIALS_FILE}'\n",
                    file=sys.stderr,
                )
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as fh:
            fh.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def _decode_b64(data: str) -> str:
    try:
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _extract_text(payload) -> str:
    """Recursively extract plain text from a MIME payload."""
    mime = payload.get("mimeType", "")

    if mime == "text/plain":
        return _decode_b64(payload.get("body", {}).get("data", ""))

    if mime == "text/html":
        html = _decode_b64(payload.get("body", {}).get("data", ""))
        text = re.sub(r"<[^>]+>", " ", html)
        return re.sub(r"\s+", " ", text).strip()

    if "parts" in payload:
        # Prefer plain text; fall back to html
        for preferred in ("text/plain", "text/html"):
            for part in payload["parts"]:
                result = _extract_text(part) if part.get("mimeType") == preferred else ""
                if result:
                    return result
        # Recurse into multipart children
        for part in payload["parts"]:
            result = _extract_text(part)
            if result:
                return result

    return ""


def fetch_emails(service, max_emails: int) -> list[dict]:
    """Return up to *max_emails* unread inbox messages as dicts."""
    result = (
        service.users()
        .messages()
        .list(userId="me", labelIds=["INBOX", "UNREAD"], maxResults=max_emails)
        .execute()
    )
    stubs = result.get("messages", [])

    emails = []
    for stub in stubs:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=stub["id"], format="full")
            .execute()
        )
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
        body = _extract_text(msg["payload"])
        emails.append(
            {
                "id": msg["id"],
                "thread_id": msg["threadId"],
                "subject": headers.get("Subject", "(no subject)"),
                "sender": headers.get("From", "(unknown)"),
                "date": headers.get("Date", ""),
                "body": body[:4000],  # cap for API efficiency
                "labels": msg.get("labelIds", []),
            }
        )
    return emails


def _get_or_create_label(service, name: str) -> str:
    """Return the label ID for *name*, creating it if necessary."""
    all_labels = service.users().labels().list(userId="me").execute().get("labels", [])
    existing = next((lb["id"] for lb in all_labels if lb["name"] == name), None)
    if existing:
        return existing
    new_lb = (
        service.users()
        .labels()
        .create(
            userId="me",
            body={
                "name": name,
                "labelListVisibility": "labelShow",
                "messageListVisibility": "show",
            },
        )
        .execute()
    )
    return new_lb["id"]


def apply_triage_label(service, email_id: str, category: str) -> None:
    """Apply the Triage/<category> label to the message."""
    label_id = _get_or_create_label(service, f"Triage/{category}")
    service.users().messages().modify(
        userId="me",
        id=email_id,
        body={"addLabelIds": [label_id]},
    ).execute()


# ── Claude triage ─────────────────────────────────────────────────────────────

_TRIAGE_SCHEMA = """\
{
  "category": "URGENT" | "ACTION_REQUIRED" | "FYI" | "NEWSLETTER" | "SPAM",
  "priority": 1-5  (1 = most urgent),
  "summary": "one-sentence summary of the email",
  "suggested_action": "brief suggested action, or null",
  "reasoning": "1-2 sentences explaining the categorisation"
}"""


def triage_email(client: anthropic.Anthropic, email: dict) -> dict:
    """Call Claude to triage one email; returns a parsed dict."""
    prompt = (
        f"Triage this email. Reply with valid JSON only — no other text.\n\n"
        f"From:    {email['sender']}\n"
        f"Date:    {email['date']}\n"
        f"Subject: {email['subject']}\n\n"
        f"Body:\n{email['body']}\n\n"
        f"Required JSON schema:\n{_TRIAGE_SCHEMA}"
    )

    with client.messages.stream(
        model=MODEL,
        max_tokens=600,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        final = stream.get_final_message()

    raw = next((b.text for b in final.content if b.type == "text"), "{}")

    # Parse JSON — tolerate minor wrapping text
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

    return {
        "category": "FYI",
        "priority": 3,
        "summary": "Could not parse triage response",
        "suggested_action": None,
        "reasoning": "JSON parse error",
    }


# ── Output ────────────────────────────────────────────────────────────────────

def print_result(email: dict, triage: dict, index: int, total: int, dry_run: bool) -> None:
    category = triage.get("category", "FYI")
    desc = CATEGORIES.get(category, f"⚪ {category}")
    priority = triage.get("priority", "?")

    print(f"\n{'─' * 64}")
    print(f"[{index}/{total}]  {desc}  (Priority {priority})")
    print(f"  From:    {email['sender'][:70]}")
    print(f"  Subject: {email['subject'][:70]}")
    print(f"  Summary: {triage.get('summary', '')}")
    action = triage.get("suggested_action")
    if action:
        print(f"  Action:  {action}")
    print(f"  Reason:  {triage.get('reasoning', '')}")
    if dry_run:
        print("  ── dry-run: no changes made ──")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Claude-powered Gmail triage agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python gmail_triage_agent.py --dry-run --max 5\n"
            "  python gmail_triage_agent.py --max 30\n"
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Analyse emails but do not apply any labels",
    )
    parser.add_argument(
        "--max",
        type=int,
        default=10,
        metavar="N",
        help="Maximum number of unread emails to process (default: 10)",
    )
    args = parser.parse_args()

    print("╔══════════════════════════════════════╗")
    print("║      Gmail Triage Agent (Claude)     ║")
    print("╚══════════════════════════════════════╝")
    mode = "DRY RUN — read-only, no labels applied" if args.dry_run else "LIVE — Triage/* labels will be applied"
    print(f"Mode : {mode}")
    print(f"Max  : {args.max} emails\n")

    print("→ Connecting to Gmail …")
    service = get_gmail_service()

    print("→ Initialising Claude client …")
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

    print(f"→ Fetching up to {args.max} unread inbox emails …")
    emails = fetch_emails(service, args.max)
    print(f"→ Found {len(emails)} email(s).\n")

    if not emails:
        print("Inbox is empty (or no unread messages). Nothing to triage.")
        return

    counts: dict[str, int] = {cat: 0 for cat in CATEGORIES}

    for i, email in enumerate(emails, 1):
        subj_preview = email["subject"][:50]
        print(f"  Triaging {i}/{len(emails)}: {subj_preview!r} …", end="\r", flush=True)

        triage = triage_email(client, email)
        category = triage.get("category", "FYI")
        counts[category] = counts.get(category, 0) + 1

        print_result(email, triage, i, len(emails), args.dry_run)

        if not args.dry_run:
            try:
                apply_triage_label(service, email["id"], category)
            except Exception as exc:
                print(f"  ⚠ Could not apply label: {exc}")

    # Summary table
    print(f"\n{'═' * 64}")
    print("  Triage Summary")
    print(f"{'═' * 64}")
    for cat, desc in CATEGORIES.items():
        n = counts.get(cat, 0)
        if n:
            print(f"  {desc}: {n}")
    print(f"\n  Total processed: {len(emails)}")
    if args.dry_run:
        print("\n  ── DRY RUN complete. Run without --dry-run to apply labels. ──")


if __name__ == "__main__":
    main()
