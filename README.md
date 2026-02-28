# Webhook Repository — Assignment Submission

A Flask application that implements a **GitHub webhook receiver**. It accepts Push, Pull Request, and Merge events from a configured repository (**action-repo**), persists them in MongoDB, and exposes a minimal web UI that polls and displays the latest repository activity every 15 seconds.

---

## Overview

This project fulfills the assignment requirements as follows:

- **Webhook endpoint:** Receives GitHub webhook payloads at `POST /webhook`.
- **Event handling:** Parses and stores **Push**, **Pull Request**, and **Merge** (merged PR) events.
- **Storage:** Events are saved to MongoDB with structured fields (author, action, branches, timestamp).
- **UI:** A simple interface at the root URL polls `/api/events` every 15 seconds and displays the latest activity (e.g. *"User pushed to branch on date"*, *"User submitted a pull request from X to Y"*, *"User merged branch A to B"*).

**Flow:** GitHub → `POST /webhook` → MongoDB → UI (polling every 15s).

---

## Tech Stack

- **Python 3.9+** with **Flask**
- **MongoDB** (local or cloud)
- **Jinja2** templates for the UI

---

## How to Run

**Prerequisites:** Python 3.9+ and a running MongoDB instance (local or cloud URI).

```bash
# 1. Create virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Configure environment (optional if MongoDB is on localhost:27017)
cp .env.example .env
# Edit .env and set MONGODB_URI if needed, e.g.:
# MONGODB_URI=mongodb://localhost:27017
# MONGODB_DB=webhook_events

# 3. Load .env and start the application
export $(grep -v '^#' .env | xargs)
python app.py
```

Open **http://localhost:5000** in a browser. The UI remains empty until webhook events are received (after configuring the webhook in **action-repo** and triggering pushes, PRs, or merges).

**Note:** For GitHub to reach the server, it must be publicly accessible. For local development, use a tunnel such as [ngrok](https://ngrok.com): run `ngrok http 5000` and set the webhook **Payload URL** in **action-repo** to `https://<your-ngrok-host>/webhook`.

---

## GitHub Webhook Setup (action-repo)

In the **action-repo** repository on GitHub:

1. Go to **Settings → Webhooks → Add webhook**.
2. **Payload URL:** `https://<your-webhook-server>/webhook`
3. **Content type:** `application/json`
4. **Which events:** enable **Push** and **Pull requests** (or "Send me everything").
5. Save the webhook.

For local testing, use a tunnel (e.g. `ngrok http 5000`) and set the Payload URL to the tunnel’s HTTPS URL + `/webhook`.

---

## How to Test (End-to-End)

1. **Start the application** (with `.env` loaded and MongoDB running):
   ```bash
   source venv/bin/activate
   export $(grep -v '^#' .env | xargs)
   python app.py
   ```

2. **Start ngrok** so GitHub can reach the machine:
   ```bash
   ngrok http 5000
   ```
   Copy the HTTPS URL (e.g. `https://abc12.ngrok-free.app`).

3. **Add the webhook in action-repo** on GitHub:
   - **Settings → Webhooks → Add webhook**
   - **Payload URL:** `https://<your-ngrok-url>/webhook`
   - **Content type:** `application/json`
   - Enable **Push** and **Pull requests** → **Add webhook**

4. **Open the UI:** go to **http://localhost:5000** (GitHub sends events to the ngrok URL; the UI is accessed via localhost).

5. **Trigger events** in **action-repo**:
   - **PUSH:** Commit and push to any branch (e.g. `git push origin main`).
   - **PULL_REQUEST:** Create a PR from one branch to another (e.g. `staging` → `main`).
   - **MERGE:** Merge the PR via "Merge pull request".

6. **Verify:** The UI polls every 15 seconds. Within about 15 seconds after each action, a new line should appear (e.g. *"YourName pushed to main on ..."*). If not, check the webhook **Recent Deliveries** on GitHub for errors.

---

## API Reference

| Method | Path           | Description                                                                 |
|--------|----------------|-----------------------------------------------------------------------------|
| GET    | `/`            | Web UI; polls `/api/events` every 15 seconds.                              |
| GET    | `/api/events`  | Returns the latest stored events from MongoDB (used by the UI).             |
| POST   | `/webhook`     | Receives GitHub webhooks; stores Push, Pull Request, and Merge in MongoDB.  |

---

## MongoDB Schema

Each stored event document:

| Field         | Type     | Description                                   |
|---------------|----------|-----------------------------------------------|
| `_id`         | ObjectID | MongoDB default                               |
| `request_id`  | string   | Commit hash (push) or PR number (pull/merge)  |
| `author`      | string   | GitHub user who performed the action          |
| `action`      | string   | `PUSH`, `PULL_REQUEST`, or `MERGE`            |
| `from_branch` | string   | Source branch (LHS)                           |
| `to_branch`   | string   | Target branch (RHS)                           |
| `timestamp`   | string   | UTC datetime of the action                    |

---

## Project Structure

- `app.py` — Flask app, routes (`/`, `/api/events`, `/webhook`), and webhook parsing.
- `db.py` — MongoDB connection and event storage helpers.
- `templates/index.html` — UI template for displaying events.
- `requirements.txt` — Python dependencies.
- `.env.example` — Example environment variables (copy to `.env` and configure).
