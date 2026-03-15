"""
session.py — Per-user session state management.

SessionManager stores isolated context dictionaries for each active session.
Sessions are identified by a UUID string generated at creation time or
supplied by the caller.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

class Session(BaseModel):
    """Holds all state for a single conversation session.

    Attributes:
        session_id:  UUID string identifying this session.
        context:     Arbitrary key/value store for conversation context.
        created_at:  UTC timestamp of session creation.
        updated_at:  UTC timestamp of the last context update.
        turn_count:  Number of turns (respond() calls) in this session.
    """

    session_id: str
    context: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    turn_count: int = 0

    model_config = {"arbitrary_types_allowed": True}


# ---------------------------------------------------------------------------
# SessionManager
# ---------------------------------------------------------------------------

class SessionManager:
    """Manages isolated per-user session state.

    All sessions are stored in memory.  For production use, replace the
    ``_store`` dict with a Redis or database-backed implementation while
    keeping the same interface.

    Usage::

        sm = SessionManager()
        sid = sm.create_session()
        sm.update_context(sid, "username", "Alice")
        session = sm.get_session(sid)
        print(session.context["username"])  # "Alice"
        sm.clear_session(sid)
    """

    def __init__(self) -> None:
        self._store: Dict[str, Session] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_session(self, session_id: Optional[str] = None) -> str:
        """Create a new session and return its ID.

        Args:
            session_id: Optional explicit session ID.  A UUID4 is generated
                        when omitted.  If the ID already exists the existing
                        session is returned unchanged.

        Returns:
            The session ID string.
        """
        sid = session_id or str(uuid.uuid4())
        if sid not in self._store:
            self._store[sid] = Session(session_id=sid)
        return sid

    def get_session(self, session_id: str) -> Optional[Session]:
        """Retrieve a session by ID.

        Args:
            session_id: ID of the session to retrieve.

        Returns:
            The :class:`Session` object, or ``None`` if not found.
        """
        return self._store.get(session_id)

    def update_context(self, session_id: str, key: str, val: Any) -> None:
        """Set a context value within a session.

        Creates the session automatically if it does not exist.

        Args:
            session_id: Target session ID.
            key:        Context key to set.
            val:        Value to store.
        """
        if session_id not in self._store:
            self.create_session(session_id)
        session = self._store[session_id]
        session.context[key] = val
        session.updated_at = datetime.now(timezone.utc)

    def increment_turn(self, session_id: str) -> int:
        """Increment the turn counter for a session and return the new count.

        Creates the session if it does not exist.

        Args:
            session_id: Target session ID.

        Returns:
            Updated turn count.
        """
        if session_id not in self._store:
            self.create_session(session_id)
        session = self._store[session_id]
        session.turn_count += 1
        session.updated_at = datetime.now(timezone.utc)
        return session.turn_count

    def clear_session(self, session_id: str) -> None:
        """Delete all state for a session.

        No-op if the session does not exist.

        Args:
            session_id: ID of the session to clear.
        """
        self._store.pop(session_id, None)

    def list_sessions(self) -> list:
        """Return a list of all active session IDs."""
        return list(self._store.keys())

    def session_exists(self, session_id: str) -> bool:
        """Return True if a session with the given ID is active."""
        return session_id in self._store
