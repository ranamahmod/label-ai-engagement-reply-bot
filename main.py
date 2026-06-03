"""
Label AI Engagement Reply Bot
Reads social media comments, categorizes them, drafts on-brand replies,
flags urgent items, logs to Google Sheets, and sends Gmail alerts.
"""

from __future__ import annotations

import base64
import json
import os
from datetime import date, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

import anthropic
import gspread
import pandas as pd
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GMAIL_SENDER = os.getenv("GMAIL_SENDER", "")
GMAIL_RECIPIENT = os.getenv("GMAIL_RECIPIENT", "")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

MODEL = "claude-sonnet-4-6"
LOG_FILE = Path("engagement_log.json")

CATEGORIES = ["Question", "Complaint", "Compliment", "Spam", "Urgent"]

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/gmail.send",
]


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------


def load_comments(path: str = "sample_comments.csv") -> pd.DataFrame:
    """Load comments from CSV file."""
    df = pd.read_csv(path)
    print(f"[CSV] Loaded {len(df)} comments from {path}.")
    return df


def load_brand_voice(path: str = "brand_voice.json") -> dict[str, Any]:
    """Load brand voice configuration."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Claude processing
# ---------------------------------------------------------------------------


def build_system_prompt(brand: dict[str, Any]) -> str:
    """Build a system prompt embedding brand voice."""
    banned = ", ".join(brand.get("banned_words", []))
    examples = "\n".join(f"- {p}" for p in brand.get("example_posts", []))
    return (
        f"You are a community manager for a brand with the following voice:\n"
        f"Tone: {brand['tone']}\n"
        f"Audience: {brand['audience']}\n"
        f"Industry: {brand['industry']}\n"
        f"Brand examples:\n{examples}\n"
        f"NEVER use: {banned}\n\n"
        "Your job is to:\n"
        "1. Categorize each comment as one of: Question, Complaint, Compliment, Spam, Urgent\n"
        "2. Draft a warm, on-brand reply for non-Spam comments\n"
        "3. Mark as Urgent if the comment contains an unresolved complaint, "
        "a safety issue, or strong negative sentiment\n"
        "Always return valid JSON."
    )


def process_comment(
    client: anthropic.Anthropic,
    system_prompt: str,
    row: dict[str, Any],
) -> dict[str, Any]:
    """Send a single comment to Claude and return categorized result."""
    user_msg = (
        f"Platform: {row['platform']}\n"
        f"Username: {row['username']}\n"
        f"Comment: {row['comment']}\n"
        f"Post URL: {row['post_url']}\n\n"
        "Return ONLY valid JSON:\n"
        "{\n"
        '  "category": "Question|Complaint|Compliment|Spam|Urgent",\n'
        '  "drafted_reply": "...",\n'
        '  "urgency_flag": true|false\n'
        "}"
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=512,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_msg}],
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    result: dict[str, Any] = json.loads(raw)
    return result


# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------


def get_sheet() -> gspread.Worksheet | None:
    """Return the configured Google Sheet worksheet."""
    if not GOOGLE_SHEET_ID or not Path(GOOGLE_CREDENTIALS_FILE).exists():
        print("[Sheets] Skipping — credentials or Sheet ID missing.")
        return None

    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    gc = gspread.authorize(creds)
    sheet = gc.open_by_key(GOOGLE_SHEET_ID).sheet1

    existing = sheet.row_values(1)
    if not existing:
        sheet.append_row(
            [
                "Date", "Platform", "Username", "Original Comment",
                "Category", "Drafted Reply", "Urgency Flag", "Status",
            ],
            value_input_option="RAW",
        )
    return sheet


def log_to_sheet(
    sheet: gspread.Worksheet | None,
    row: dict[str, Any],
    result: dict[str, Any],
    status: str = "Pending",
) -> None:
    """Append one comment result row to the Google Sheet."""
    if sheet is None:
        return
    sheet.append_row(
        [
            date.today().isoformat(),
            row["platform"],
            row["username"],
            row["comment"],
            result.get("category", ""),
            result.get("drafted_reply", ""),
            "YES" if result.get("urgency_flag") else "NO",
            status,
        ],
        value_input_option="RAW",
    )
    print(f"[Sheets] Logged {row['username']} ({result.get('category')}).")


# ---------------------------------------------------------------------------
# Gmail alert
# ---------------------------------------------------------------------------


def send_urgent_alert(urgent_items: list[dict[str, Any]]) -> None:
    """Send a Gmail alert listing all urgent comments."""
    if not urgent_items:
        return
    if not GMAIL_SENDER or not GMAIL_RECIPIENT:
        print("[Gmail] GMAIL_SENDER or GMAIL_RECIPIENT not set — skipping alert.")
        return
    if not Path(GOOGLE_CREDENTIALS_FILE).exists():
        print("[Gmail] Credentials missing — skipping alert.")
        return

    print(f"[Gmail] Sending urgent alert for {len(urgent_items)} comment(s)…")
    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    service = build("gmail", "v1", credentials=creds)

    lines = [f"URGENT COMMENTS ALERT — {date.today().isoformat()}\n", "=" * 40]
    for item in urgent_items:
        lines.append(
            f"\nPlatform: {item['platform']}\n"
            f"Username: {item['username']}\n"
            f"Comment: {item['comment']}\n"
            f"Post URL: {item['post_url']}\n"
        )

    msg = MIMEMultipart()
    msg["From"] = GMAIL_SENDER
    msg["To"] = GMAIL_RECIPIENT
    msg["Subject"] = f"[URGENT] Social Media Comments Need Attention — {date.today().isoformat()}"
    msg.attach(MIMEText("\n".join(lines), "plain"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print("[Gmail] Urgent alert sent.")


# ---------------------------------------------------------------------------
# Local log
# ---------------------------------------------------------------------------


def append_local_log(entries: list[dict[str, Any]]) -> None:
    """Append processed entries to local JSON log."""
    existing: list[dict[str, Any]] = []
    if LOG_FILE.exists():
        with open(LOG_FILE, "r", encoding="utf-8") as fh:
            existing = json.load(fh)
    existing.extend(entries)
    with open(LOG_FILE, "w", encoding="utf-8") as fh:
        json.dump(existing, fh, indent=2, ensure_ascii=False)
    print(f"[Log] Saved {len(entries)} entries to {LOG_FILE}.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    print("=== Label AI Engagement Reply Bot ===\n")

    df = load_comments()
    brand = load_brand_voice()
    print(f"[Config] Brand tone: {brand['tone']}\n")

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    system_prompt = build_system_prompt(brand)
    sheet = get_sheet()

    entries: list[dict[str, Any]] = []
    urgent_items: list[dict[str, Any]] = []

    for _, csv_row in df.iterrows():
        row = csv_row.to_dict()
        print(f"[Processing] {row['username']} on {row['platform']}: {row['comment'][:60]}…")

        try:
            result = process_comment(client, system_prompt, row)
        except Exception as exc:
            print(f"[Error] Failed to process comment from {row['username']}: {exc}")
            result = {"category": "Error", "drafted_reply": "", "urgency_flag": False}

        category = result.get("category", "")
        print(f"  Category: {category} | Urgent: {result.get('urgency_flag', False)}")

        if category != "Spam":
            print(f"  Draft reply: {result.get('drafted_reply', '')[:80]}…")

        log_to_sheet(sheet, row, result)

        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "platform": row["platform"],
            "username": row["username"],
            "comment": row["comment"],
            "post_url": row["post_url"],
            "category": category,
            "drafted_reply": result.get("drafted_reply", ""),
            "urgency_flag": result.get("urgency_flag", False),
            "status": "Pending",
        }
        entries.append(entry)

        if result.get("urgency_flag"):
            urgent_items.append(row)

    print(f"\n[Summary] {len(urgent_items)} urgent comment(s) found.")
    send_urgent_alert(urgent_items)
    append_local_log(entries)

    print("\n[Done] All comments processed.")


if __name__ == "__main__":
    main()
