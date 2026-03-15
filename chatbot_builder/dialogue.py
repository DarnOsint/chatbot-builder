"""
dialogue.py — State machine-driven dialogue management.

DialogueManager tracks the current conversation state and decides the next
action based on the incoming intent, filled slots, and session context.
Transitions are registered as (state, event) -> next_state mappings.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

class Action(BaseModel):
    """Represents the next action the bot should take.

    Attributes:
        action_type:  One of ``"respond"``, ``"ask_slot"``, ``"transfer"``,
                      ``"end"``, or a custom string.
        response_key: Key used to look up a response template (may be an
                      intent name or a custom key).
        missing_slots: Slots that must be filled before the action completes.
        metadata:     Arbitrary key/value data for the caller to use.
    """

    action_type: str = "respond"
    response_key: str = "default"
    missing_slots: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TransitionRule(BaseModel):
    """A single state-machine transition rule."""

    from_state: str
    event: str
    to_state: str
    guard: Optional[str] = None  # name of a registered guard function


# ---------------------------------------------------------------------------
# DialogueManager
# ---------------------------------------------------------------------------

class DialogueManager:
    """State machine for managing conversation flow.

    States and transitions can be configured programmatically.  The manager
    also supports *slot-gating*: if a required slot is missing the next action
    is automatically set to ``ask_slot`` rather than ``respond``.

    Usage::

        dm = DialogueManager()
        dm.add_transition("idle", "greeting", "greeted")
        dm.add_transition("greeted", "farewell", "idle")
        dm.set_required_slots("book_flight", ["origin", "destination", "date"])

        action = dm.get_next_action("greeting", {}, {})
        print(action.action_type)   # "respond"
        print(dm.get_current_state())  # "greeted"
    """

    def __init__(self, initial_state: str = "idle") -> None:
        self._state: str = initial_state
        self._initial_state: str = initial_state
        # (from_state, event) -> to_state
        self._transitions: Dict[Tuple[str, str], str] = {}
        # intent -> list of required slot names
        self._required_slots: Dict[str, List[str]] = {}
        # Named guard functions callable as guards on transitions
        self._guards: Dict[str, Callable[[Dict[str, Any]], bool]] = {}

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def add_transition(
        self,
        from_state: str,
        event: str,
        to_state: str,
        guard: Optional[str] = None,
    ) -> None:
        """Register a state transition.

        Args:
            from_state: The state this transition originates from.
                        Use ``"*"`` as a wildcard that matches any state.
            event:      The event (usually an intent name) that triggers this
                        transition.
            to_state:   The state to move to when the transition fires.
            guard:      Optional name of a guard function registered via
                        :meth:`add_guard`.  The transition only fires if the
                        guard returns ``True``.
        """
        self._transitions[(from_state, event)] = to_state
        if guard:
            # Store guard association alongside the transition key
            self._transitions[("__guard__", f"{from_state}:{event}")] = guard  # type: ignore[assignment]

    def add_guard(self, name: str, fn: Callable[[Dict[str, Any]], bool]) -> None:
        """Register a named guard function.

        The guard receives the current session context and returns True/False.
        """
        self._guards[name] = fn

    def set_required_slots(self, intent: str, slot_names: List[str]) -> None:
        """Declare which slots must be filled before an intent can proceed.

        Args:
            intent:      The intent name.
            slot_names:  List of slot names that are mandatory for this intent.
        """
        self._required_slots[intent] = list(slot_names)

    def reset(self) -> None:
        """Reset the dialogue state back to the initial state."""
        self._state = self._initial_state

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_next_action(
        self,
        intent: str,
        slots: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Action:
        """Determine the next bot action given the current intent and context.

        The method:
        1. Checks whether required slots for *intent* are all filled.
        2. If slots are missing, returns an ``ask_slot`` action without
           transitioning state.
        3. Otherwise, fires the matching transition (or a wildcard ``"*"``
           transition) and returns a ``respond`` action.
        4. Falls back to a ``respond`` action on the ``"default"`` key when no
           transition matches.

        Args:
            intent:  Detected intent name.
            slots:   Currently filled slots (name -> value).
            context: Current session context dict.

        Returns:
            An :class:`Action` describing what the bot should do next.
        """
        # Check slot requirements
        required = self._required_slots.get(intent, [])
        missing = [s for s in required if s not in slots]
        if missing:
            return Action(
                action_type="ask_slot",
                response_key=intent,
                missing_slots=missing,
            )

        # Attempt state transition
        new_state = self._resolve_transition(intent, context)
        if new_state:
            self._state = new_state

        return Action(
            action_type="respond",
            response_key=intent if intent != "default" else "default",
            missing_slots=[],
        )

    def transition(self, state: str, event: str) -> str:
        """Manually trigger a transition and return the resulting state.

        If no rule matches, the current state is unchanged.

        Args:
            state: The state to transition *from* (usually the current state).
            event: The event to fire.

        Returns:
            The new current state after the transition.
        """
        new_state = (
            self._transitions.get((state, event))
            or self._transitions.get(("*", event))
        )
        if new_state and isinstance(new_state, str):
            self._state = new_state
        return self._state

    def get_current_state(self) -> str:
        """Return the current dialogue state name."""
        return self._state

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_transition(
        self, event: str, context: Dict[str, Any]
    ) -> Optional[str]:
        """Look up and evaluate a transition for the current state and event."""
        candidates = [
            (self._state, event),
            ("*", event),
        ]
        for key in candidates:
            new_state = self._transitions.get(key)
            if new_state is None or not isinstance(new_state, str):
                continue
            # Check guard if one is registered
            guard_key = ("__guard__", f"{key[0]}:{key[1]}")
            guard_name = self._transitions.get(guard_key)
            if guard_name and isinstance(guard_name, str):
                guard_fn = self._guards.get(guard_name)
                if guard_fn and not guard_fn(context):
                    continue
            return new_state
        return None
