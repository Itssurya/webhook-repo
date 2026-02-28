"""
MongoDB connection and collection access for webhook events.
"""
import os
from pymongo import MongoClient
from pymongo.collection import Collection


def _get_client():
    uri = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
    return MongoClient(uri)


def get_events_collection() -> Collection:
    """Return the collection used for GitHub webhook events (schema: request_id, author, action, from_branch, to_branch, timestamp)."""
    db_name = os.environ.get("MONGODB_DB", "webhook_events")
    return _get_client()[db_name]["events"]
