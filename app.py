"""
Flask webhook receiver for GitHub events.
Stores push, pull_request, and merge events in MongoDB.
"""
import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template

from db import get_events_collection

app = Flask(__name__)


def _branch_name(ref):
    """Extract branch name from ref (e.g. refs/heads/main -> main)."""
    if not ref:
        return ""
    return ref.replace("refs/heads/", "") if ref.startswith("refs/heads/") else ref


def _parse_push(payload):
    """Extract schema fields from GitHub push event."""
    ref = payload.get("ref", "")
    to_branch = _branch_name(ref)
    head_commit = payload.get("head_commit") or {}
    commits = payload.get("commits") or []
    commit = head_commit if head_commit else (commits[0] if commits else {})
    author = (
        (commit.get("author") or {}).get("name")
        or (payload.get("pusher") or {}).get("name")
        or (payload.get("sender") or {}).get("login")
        or "Unknown"
    )
    request_id = (commit.get("id") or payload.get("after") or "").strip()
    ts = (commit.get("timestamp") or head_commit.get("timestamp") or "").strip()
    if ts:
        try:
            # GitHub sends ISO format; normalize to UTC datetime string
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            timestamp = dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        except Exception:
            timestamp = ts
    else:
        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return {
        "request_id": request_id or str(payload.get("after", "")),
        "author": author,
        "action": "PUSH",
        "from_branch": "",  # Push has no explicit "from" branch
        "to_branch": to_branch,
        "timestamp": timestamp,
    }


def _parse_pull_request(payload):
    """Extract schema fields from GitHub pull_request event. Treat closed+merged as MERGE."""
    pr = payload.get("pull_request") or {}
    action = (payload.get("action") or "").lower()
    merged = pr.get("merged", False)
    if action == "closed" and merged:
        action_type = "MERGE"
    else:
        action_type = "PULL_REQUEST"
    head = pr.get("head") or {}
    base = pr.get("base") or {}
    from_branch = _branch_name(head.get("ref", ""))
    to_branch = _branch_name(base.get("ref", ""))
    author = (
        (pr.get("user") or {}).get("login")
        or (payload.get("sender") or {}).get("login")
        or "Unknown"
    )
    request_id = str(pr.get("number", ""))
    raw_ts = pr.get("updated_at") or pr.get("created_at") or ""
    if raw_ts:
        try:
            dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
            timestamp = dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        except Exception:
            timestamp = raw_ts
    else:
        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return {
        "request_id": request_id,
        "author": author,
        "action": action_type,
        "from_branch": from_branch,
        "to_branch": to_branch,
        "timestamp": timestamp,
    }


@app.route("/")
def index():
    """Serve the UI that polls for events."""
    return render_template("index.html")


@app.route("/api/events", methods=["GET"])
def api_events():
    """Return latest events from MongoDB for UI polling (e.g. every 15s)."""
    try:
        coll = get_events_collection()
        cursor = coll.find().sort("timestamp", -1).limit(50)
        events = []
        for doc in cursor:
            doc["_id"] = str(doc["_id"])
            events.append(doc)
        return jsonify(events)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/webhook", methods=["POST"])
def webhook():
    """Receive GitHub webhooks and store push, pull_request (and merge) in MongoDB."""
    event = request.headers.get("X-GitHub-Event", "")
    payload = request.get_json(force=True, silent=True) or {}

    doc = None
    if event == "push":
        doc = _parse_push(payload)
    elif event == "pull_request":
        doc = _parse_pull_request(payload)
    else:
        return jsonify({"status": "ignored", "event": event}), 200

    if not doc or not doc.get("request_id"):
        return jsonify({"status": "skipped", "reason": "missing data"}), 200

    try:
        coll = get_events_collection()
        coll.insert_one(doc)
        return jsonify({"status": "ok", "id": str(doc.get("request_id"))}), 201
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")
