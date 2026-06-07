# Rana Mahmod Engagement Reply Bot

Automatically reads social media comments from a CSV, categorizes them, drafts on-brand replies, flags urgent issues, logs everything to Google Sheets, and sends Gmail alerts for comments that need immediate attention.

---

## What It Does

1. Reads comments from `sample_comments.csv`
2. Categorizes each comment: **Question / Complaint / Compliment / Spam / Urgent**
3. Drafts an on-brand reply for every non-Spam comment using your brand voice
4. Flags URGENT comments (complaints, strong negativity, unresolved issues)
5. Logs results to Google Sheets: Date, Platform, Username, Comment, Category, Reply, Urgency, Status
6. Sends a Gmail alert if any URGENT comments are found
7. Saves `engagement_log.json` locally

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/ranamahmod/label-ai-engagement-reply-bot.git
cd label-ai-engagement-reply-bot
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Your API key |
| `GOOGLE_SHEET_ID` | Sheet ID from your Google Sheet URL |
| `GMAIL_SENDER` | Gmail address sending the alert |
| `GMAIL_RECIPIENT` | Gmail address receiving the alert |

### 4. Add Google credentials

Save your Service Account JSON key as `credentials.json`. Enable **Google Sheets API**, **Google Drive API**, and **Gmail API**. Share your Sheet with the service account email.

---

## CSV Format Guide

The agent reads `sample_comments.csv`. Required columns:

| Column | Description |
|---|---|
| `platform` | Instagram, Facebook, TikTok, LinkedIn |
| `username` | The commenter's handle (e.g., `@username`) |
| `comment` | The full comment text |
| `post_url` | Direct URL to the post |

Example:

```csv
platform,username,comment,post_url
Instagram,@mariafe,"This looks amazing! How do I sign up?",https://instagram.com/p/example1
Facebook,@juandelacruz,"I ordered 3 days ago and still no update.",https://facebook.com/post/example2
```

To use your own comments, replace `sample_comments.csv` with your exported data or paste comments directly into the file.

---

## brand_voice.json Guide

| Field | Description |
|---|---|
| `tone` | How your brand sounds |
| `audience` | Who you are talking to |
| `industry` | Your sector |
| `example_posts` | Sample posts for style reference |
| `banned_words` | Words that must never appear |

---

## Running the Agent

```bash
python main.py
```

The bot processes every row in the CSV, prints live progress, and saves all results.

---

## Example Output with Categorized Replies

**Comment:** "This looks amazing! How do I sign up?"
**Category:** Question
**Urgency:** NO
**Reply:** "Hi @mariafe! We're so glad you love it! You can sign up here [link] — it only takes a few minutes and we'd love to have you. Feel free to DM us if you have any questions! 💜"

---

**Comment:** "I ordered 3 days ago and still no update. Very disappointed."
**Category:** Complaint (flagged URGENT)
**Urgency:** YES
**Reply:** "Hi @juandelacruz, we're so sorry to hear this — that is definitely not the experience we want for you. Please DM us your order details and we'll sort this out right away. Thank you for your patience."

---

**Comment:** "Love this content! Keep it up 💜"
**Category:** Compliment
**Urgency:** NO
**Reply:** "This made our day, @techgirl_ph! Thank you so much — we'll keep the content coming just for you! 💜"

---

**Comment:** "Follow for follow? Check my page"
**Category:** Spam
**Urgency:** NO
**Reply:** *(no reply drafted)*

---

## Google Sheets and Gmail Setup

**Google Sheets:**
1. Enable Sheets API and Drive API in Google Cloud Console
2. Create a Service Account, download JSON as `credentials.json`
3. Share the Sheet (Editor access) with the service account email
4. Add the Sheet ID to `.env`

**Gmail:**
1. Enable Gmail API in the same Google Cloud project
2. The service account must have domain-wide delegation enabled if sending on behalf of a user
3. Add `GMAIL_SENDER` and `GMAIL_RECIPIENT` to `.env`

---

## Screenshots

> Add your own screenshots here after running the agent.

**Terminal output:**

![Terminal screenshot placeholder](https://via.placeholder.com/800x400?text=Terminal+Output)

**Google Sheet log:**

![Google Sheet placeholder](https://via.placeholder.com/800x400?text=Google+Sheet+Log)

**Gmail urgent alert:**

![Gmail alert placeholder](https://via.placeholder.com/800x400?text=Gmail+Alert)

---

## License

MIT — see [LICENSE](LICENSE)
