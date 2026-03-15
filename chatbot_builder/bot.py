"""
bot.py — Top-level Chatbot orchestrator.

Chatbot wires together IntentDetector, SlotFiller, DialogueManager,
SessionManager, and ResponseGenerator into a single ``respond()`` call.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from chatbot_builder.dialogue import DialogueManager
from chatbot_builder.intent import IntentDetector
from chatbot_builder.response import ResponseGenerator
from chatbot_builder.session import SessionManager
from chatbot_builder.slots import SlotFiller, SlotSchema


class Chatbot:
    """Production chatbot orchestrator.

    Wires all framework components together.  Configure the bot by calling
    :meth:`add_intent` and :meth:`add_flow`, then call :meth:`respond` for
    each incoming user message.

    A separate :class:`~chatbot_builder.slots.SlotFiller` and
    :class:`~chatbot_builder.dialogue.DialogueManager` instance is maintained
    per session so that concurrent users do not share mutable state.

    Usage::

        bot = Chatbot()
        bot.add_intent("greeting", examples=["hello", "hi", "hey"])
        bot.add_intent("farewell", examples=["bye", "goodbye"])
        bot.add_flow({
            "greeting": "Hello! How can I help you today?",
            "farewell":  "Goodbye! Have a great day!",
        })

        reply = bot.respond("Hey there!", session_id="user-001")
        print(reply)   # "Hello! How can I help you today?"
    """

    def __init__(
        self,
        confidence_threshold: float = 0.1,
    ) -> None:
        """Initialise the Chatbot.

        Args:
            confidence_threshold: Minimum intent confidence required to treat
                a detection as valid.  Falls back to ``"default"`` below this.
        """
        self._confidence_threshold = confidence_threshold

        # Shared, stateless components
        self._intent_detector = IntentDetector()
        self._response_generator = ResponseGenerator()

        # Shared session store
        self._session_manager = SessionManager()

        # Per-session dialogue managers and slot fillers
        self._dialogue_managers: Dict[str, DialogueManager] = {}
        self._slot_fillers: Dict[str, SlotFiller] = {}

        # Slot schemas registered globally (applied to every session)
        self._slot_schemas: List[SlotSchema] = []

        # Flow: intent -> response template(s)
        self._flow: Dict[str, Union[str, List[str]]] = {}

    # ------------------------------------------------------------------
    # Configuration API
    # ------------------------------------------------------------------

    def add_intent(
        self,
        name: str,
        examples: Optional[List[str]] = None,
        *,
        intent: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Register an intent with the bot's intent detector.

        Accepts either keyword arguments (preferred) or a dict with ``name``
        and ``examples`` keys.

        Args:
            name:     Intent name string.
            examples: List of example phrases.
            intent:   Alternative dict form ``{"name": ..., "examples": [...]}``
                      (used when called from :meth:`add_flow` dict shorthand).
        """
        if intent is not None:
            name = intent.get("name", name)
            examples = intent.get("examples", examples or [])

        if not examples:
            examples = [name]  # fallback: use the name itself as an example

        self._intent_detector.add_intent(name, examples)

    def add_flow(self, flow: Dict[str, Union[str, List[str]]]) -> None:
        """Register a dialogue flow mapping intent names to response templates.

        The flow dict maps intent names to either a single response string or a
        list of response strings (random variation is applied automatically).

        Args:
            flow: Dict of ``{intent_name: response_or_list_of_responses}``.
        """
        for intent_name, templates in flow.items():
            if isinstance(templates, str):
                templates = [templates]
            self._flow[intent_name] = templates
            self._response_generator.add_template(intent_name, templates)

    def add_slot_schema(self, schema: SlotSchema) -> None:
        """Register a global slot schema applied during every turn.

        Args:
            schema: :class:`~chatbot_builder.slots.SlotSchema` to register.
        """
        self._slot_schemas.append(schema)

    def set_required_slots(self, intent: str, slot_names: List[str]) -> None:
        """Declare which slots must be filled before an intent can respond.

        This configures *all* per-session DialogueManager instances that are
        created going forward, and also updates any existing ones.

        Args:
            intent:      Intent name.
            slot_names:  Required slot names.
        """
        for dm in self._dialogue_managers.values():
            dm.set_required_slots(intent, slot_names)
        # Store for sessions created in the future
        self._flow.setdefault("__required_slots__", {})  # type: ignore[assignment]
        if not isinstance(self._flow.get("__required_slots__"), dict):
            self._flow["__required_slots__"] = {}  # type: ignore[assignment]
        self._flow["__required_slots__"][intent] = slot_names  # type: ignore[index]

    def reset_session(self, session_id: str) -> None:
        """Clear all state for a given session.

        Removes the session from the session store, and discards its associated
        dialogue manager and slot filler.

        Args:
            session_id: ID of the session to reset.
        """
        self._session_manager.clear_session(session_id)
        self._dialogue_managers.pop(session_id, None)
        self._slot_fillers.pop(session_id, None)

    # ------------------------------------------------------------------
    # Core respond API
    # ------------------------------------------------------------------

    def respond(self, message: str, session_id: Optional[str] = None) -> str:
        """Process a user message and return a response string.

        This is the primary entry point for all chatbot interactions.

        The method performs the following steps:
        1. Ensures a session exists for *session_id*.
        2. Detects the intent of *message*.
        3. Extracts slot values from *message*.
        4. Asks the dialogue manager for the next action.
        5. If slots are missing, returns the prompt for the first missing slot.
        6. Otherwise, generates and returns a templated response.

        Args:
            message:    Raw user input string.
            session_id: Caller-supplied session identifier.  A new session is
                        created automatically when omitted or unknown.

        Returns:
            Bot response string.
        """
        # Ensure session exists
        if session_id is None or not self._session_manager.session_exists(session_id):
            session_id = self._session_manager.create_session(session_id)

        # Ensure per-session components exist
        dm = self._get_or_create_dialogue_manager(session_id)
        filler = self._get_or_create_slot_filler(session_id)

        # Detect intent
        intent = self._intent_detector.detect(message)
        confidence = self._intent_detector.get_confidence()
        if confidence < self._confidence_threshold:
            intent = "default"

        # Store detected intent in session context
        self._session_manager.update_context(session_id, "last_intent", intent)
        self._session_manager.increment_turn(session_id)

        # Extract slots
        if self._slot_schemas:
            filler.extract(message, self._slot_schemas)

        filled_slots = filler.get_filled_slots()
        session = self._session_manager.get_session(session_id)
        context = session.context if session else {}

        # Get next action from dialogue manager
        action = dm.get_next_action(intent, filled_slots, context)

        # If slots are missing, prompt for the first one
        if action.action_type == "ask_slot" and action.missing_slots:
            first_missing = action.missing_slots[0]
            schema = next(
                (s for s in self._slot_schemas if s.name == first_missing), None
            )
            if schema and schema.prompt:
                return schema.prompt
            return f"Could you please provide your {first_missing}?"

        # Generate response
        response = self._response_generator.generate(action.response_key, filled_slots)
        self._session_manager.update_context(session_id, "last_response", response)
        return response

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    @property
    def intent_detector(self) -> IntentDetector:
        """Direct access to the underlying :class:`IntentDetector`."""
        return self._intent_detector

    @property
    def response_generator(self) -> ResponseGenerator:
        """Direct access to the underlying :class:`ResponseGenerator`."""
        return self._response_generator

    @property
    def session_manager(self) -> SessionManager:
        """Direct access to the underlying :class:`SessionManager`."""
        return self._session_manager

    def get_dialogue_manager(self, session_id: str) -> Optional[DialogueManager]:
        """Return the :class:`DialogueManager` for a session, if it exists."""
        return self._dialogue_managers.get(session_id)

    def get_slot_filler(self, session_id: str) -> Optional[SlotFiller]:
        """Return the :class:`SlotFiller` for a session, if it exists."""
        return self._slot_fillers.get(session_id)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_or_create_dialogue_manager(self, session_id: str) -> DialogueManager:
        if session_id not in self._dialogue_managers:
            dm = DialogueManager()
            # Apply any pre-configured required slots
            required_map = self._flow.get("__required_slots__")
            if isinstance(required_map, dict):
                for intent_name, slots in required_map.items():
                    dm.set_required_slots(intent_name, slots)
            self._dialogue_managers[session_id] = dm
        return self._dialogue_managers[session_id]

    def _get_or_create_slot_filler(self, session_id: str) -> SlotFiller:
        if session_id not in self._slot_fillers:
            self._slot_fillers[session_id] = SlotFiller()
        return self._slot_fillers[session_id]
