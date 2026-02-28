# webhook-repo

Flask webhook endpoint that receives GitHub events (Push, Pull Request, Merge) from **action-repo** and stores them in MongoDB. A minimal UI polls the stored data every 15 seconds and displays the latest repo activity.

---

## How it works

1. **action-repo** (a GitHub repo) has a **webhook** configured. When you push, open a PR, or merge a PR there, GitHub sends an HTTP POST to your webhook URL.
2. **webhook-repo** (this app) receives that POST at `/webhook`, figures out whether it’s a PUSH, PULL_REQUEST, or MERGE, and saves one document per event into **MongoDB** (with `author`, `action`, `from_branch`, `to_branch`, `timestamp`, etc.).
3. The **UI** at `http://localhost:5000` calls **`/api/events` every 15 seconds**, gets the latest events from MongoDB, and shows lines like:
   - *"Travis pushed to staging on 1st April 2021 - 9:30 PM UTC"*
   - *"Travis submitted a pull request from staging to master on ..."*
   - *"Travis merged branch dev to master on ..."*

So: **GitHub → your /webhook → MongoDB → UI (polling every 15s).**

---

## How to run

**You need:** Python 3.9+ and MongoDB running (locally or a cloud URI).

```bash
cd webhook-repo

# 1. Create virtualenv and install dependencies
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Set MongoDB (optional if MongoDB is already on localhost:27017)
cp .env.example .env
# Edit .env and set MONGODB_URI if needed, e.g.:
# MONGODB_URI=mongodb://localhost:27017
# MONGODB_DB=webhook_events

# 3. Load .env and start the app
export $(grep -v '^#' .env | xargs)
python app.py
```

Then open **http://localhost:5000** in your browser. You’ll see the UI; it will stay empty until events are stored (after you configure the webhook in **action-repo** and trigger pushes/PRs/merges).

**To receive webhooks from GitHub**, your server must be reachable from the internet. For local testing use [ngrok](https://ngrok.com): run `ngrok http 5000`, then in **action-repo** on GitHub set **Settings → Webhooks → Payload URL** to `https://<your-ngrok-host>/webhook`.

---

## GitHub webhook (action-repo)

In your **action-repo** on GitHub:

- **Settings → Webhooks → Add webhook**
- **Payload URL:** `https://<your-webhook-server>/webhook`
- **Content type:** `application/json`
- **Events:** “Just the push event” and “Pull requests” (or “Send me everything”)
- Save.

Use a tunnel (e.g. ngrok) for local testing: `ngrok http 5000` and use the HTTPS URL as Payload URL.

---

## How to test (see webhooks in the browser)

1. **Start the app** (with `.env` loaded and MongoDB running):
   ```bash
   cd webhook-repo && source venv/bin/activate
   export $(grep -v '^#' .env | xargs)
   python app.py
   ```

2. **Start ngrok** (so GitHub can reach your machine):
   ```bash
   ngrok http 5000
   ```
   Copy the HTTPS URL (e.g. `https://abc12.ngrok-free.app`).

3. **Add the webhook in action-repo** on GitHub:
   - Open **action-repo** → **Settings** → **Webhooks** → **Add webhook**
   - **Payload URL:** `https://<your-ngrok-url>/webhook` (e.g. `https://abc12.ngrok-free.app/webhook`)
   - **Content type:** `application/json`
   - **Which events:** enable **Push** and **Pull requests** → **Add webhook**

4. **Open the UI in your browser:** go to **http://localhost:5000** (you use localhost for the UI; GitHub uses the ngrok URL only for sending webhooks).

5. **Trigger events** in **action-repo**:
   - **PUSH:** Make a commit and push to any branch (e.g. `git push origin main`).
   - **PULL_REQUEST:** Create a PR from one branch to another (e.g. branch `staging` → `main`).
   - **MERGE:** Merge that PR (Merge pull request button).

6. **See results:** The UI polls every 15 seconds. Within about 15 seconds after each action you should see a new line (e.g. *"YourName pushed to main on ..."*). If nothing appears, check the **webhook** page on GitHub for the last delivery and any error response.

---

## API

- `GET /` — UI (polls `/api/events` every 15 seconds).
- `GET /api/events` — Returns latest events from MongoDB (for polling).
- `POST /webhook` — Receives GitHub webhooks; stores Push, Pull Request, and Merge (closed + merged PR) in MongoDB.

## MongoDB schema

Each stored document:

| Field         | Type     | Description                                      |
|---------------|----------|--------------------------------------------------|
| `_id`         | ObjectID | MongoDB default                                  |
| `request_id`  | string   | Commit hash (push) or PR number (pull/merge)     |
| `author`      | string   | GitHub user who performed the action             |
| `action`      | string   | `PUSH`, `PULL_REQUEST`, or `MERGE`               |
| `from_branch` | string   | Source branch (LHS)                              |
| `to_branch`   | string   | Target branch (RHS)                              |
| `timestamp`   | string   | UTC datetime of the action                      |
