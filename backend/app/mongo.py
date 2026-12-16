"""
MongoDB: the document side of the hybrid database. PostgreSQL keeps the structured data; MongoDB keeps chat
conversations (collection `chat_sessions`, one document per conversation with its list of messages).

Conversations unused for CHAT_KEEP_DAYS (18 months) are deleted by a TTL index on updated_at. If MongoDB is off the
chatbot still replies; only the history is not saved (history_ok() is False).
Settings: MONGODB_URL and MONGODB_DB in backend/.env.
"""
import threading

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

from app.config import settings

_client = None
_lock = threading.Lock()
_indexes_done = False
_workshop_index_done = False
CHAT_KEEP_DAYS = 548        # 18 months


def get_db():
    """The SkillMap database. The client connects lazily and is shared by all requests (it is thread-safe)."""
    global _client
    with _lock:
        if _client is None:
            # Short timeout: with MongoDB off, a request waits 2 s at most, not pymongo's default 30 s
            _client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=2000, tz_aware=True)
    return _client[settings.mongodb_db]


def chat_sessions():
    """The chat_sessions collection, with its index made on first use (newest chats of one user first)."""
    global _indexes_done
    col = get_db()["chat_sessions"]
    if not _indexes_done:
        col.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
        # TTL: MongoDB deletes a chat CHAT_KEEP_DAYS after its last message (checked about once a minute)
        col.create_index("updated_at", name="chat_expiry", expireAfterSeconds=CHAT_KEEP_DAYS * 24 * 3600)
        _indexes_done = True
    return col


def workshop_proposals():
    """The career office's saved workshop proposals (routers/workshop.py), one document each: {_id, admin_id,
    title, skills: [...], proposal: {title, facts, background...}, created_at, updated_at}."""
    global _workshop_index_done
    col = get_db()["workshop_proposals"]
    if not _workshop_index_done:
        with _lock:
            if not _workshop_index_done:
                col.create_index([("updated_at", DESCENDING)])
                _workshop_index_done = True
    return col


def gap_snapshots():
    """One copy per week of the admin's "most common skill gaps" (routers/admin.py), so the change over time can be
    shown: {_id: "2026-W47", at, of_students, gaps: [{skill, students}]}. The first count of a week is kept."""
    return get_db()["gap_snapshots"]


def history_ok() -> bool:
    """Is MongoDB reachable? Used at start-up (a warning, not a crash) and by the chat-history endpoints."""
    try:
        get_db().command("ping")
        return True
    except PyMongoError as e:
        print(f"[mongo] not reachable at {settings.mongodb_url}: {type(e).__name__}")
        return False
