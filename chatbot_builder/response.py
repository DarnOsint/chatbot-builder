"""
response.py — Template-based response generation.

ResponseGenerator stores one or more response templates per intent and renders
them by substituting slot values.  When multiple templates are registered for
an intent, random_variation() selects one at random to keep conversations
feeling natural.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional


class ResponseGenerator:
    """Generates natural language responses from registered templates.

    Templates use ``{slot_name}`` placeholders which are replaced with values
    from the *slots* dict passed to :meth:`generate`.

    Usage::

        rg = ResponseGenerator()
        rg.add_template("greeting", [
            "Hello, {name}! How can I help?",
            "Hi {name}! What can I do for you today?",
        ])
        rg.add_template("farewell", ["Goodbye, {name}! Take care."])

        # Render a specific template
        print(rg.generate("greeting", {"name": "Alice"}))

        # Pick a random variation for the last matched intent
        print(rg.random_variation())
    """

    def __init__(self) -> None:
        # intent -> list of template strings
        self._templates: Dict[str, List[str]] = {
            "default": ["I'm not sure I understand. Could you rephrase that?"],
        }
        self._last_intent: Optional[str] = None
        self._last_rendered: Optional[str] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_template(self, intent: str, templates: List[str]) -> None:
        """Register one or more response templates for an intent.

        If templates already exist for *intent*, the new ones are appended.

        Args:
            intent:    Intent name these templates respond to.
            templates: List of template strings.  Each may contain
                       ``{slot_name}`` placeholders.
        """
        if not intent:
            raise ValueError("Intent name must be a non-empty string.")
        if not templates:
            raise ValueError("At least one template string is required.")

        if intent in self._templates:
            self._templates[intent].extend(templates)
        else:
            self._templates[intent] = list(templates)

    def generate(self, template_key: str, slots: Optional[Dict[str, Any]] = None) -> str:
        """Render a response for *template_key* substituting *slots*.

        Picks a random template from the registered list for *template_key*,
        renders it, and caches the result for :meth:`random_variation`.

        Falls back to the ``"default"`` template when *template_key* has no
        registered templates.

        Args:
            template_key: Intent name (or any registered key) to look up.
            slots:        Dict of slot name -> value used for placeholder
                          substitution.  Unresolved placeholders are left as-is.

        Returns:
            Rendered response string.
        """
        self._last_intent = template_key
        templates = self._templates.get(template_key) or self._templates.get("default", [""])
        chosen = random.choice(templates)
        rendered = self._render(chosen, slots or {})
        self._last_rendered = rendered
        return rendered

    def random_variation(self) -> str:
        """Return a new random variation for the last matched intent.

        Re-renders a randomly selected template from the same intent that was
        used in the most recent :meth:`generate` call.

        Returns:
            A fresh rendered response string, or an empty string if
            :meth:`generate` has not been called yet.
        """
        if self._last_intent is None:
            return ""
        # Re-use generate which already handles the random pick and render
        return self.generate(self._last_intent)

    def get_template(self, intent: str) -> List[str]:
        """Return all registered templates for *intent*.

        Args:
            intent: Intent name to look up.

        Returns:
            List of template strings, or an empty list if none are registered.
        """
        return list(self._templates.get(intent, []))

    def list_intents(self) -> List[str]:
        """Return the list of intents that have registered templates."""
        return list(self._templates.keys())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _render(template: str, slots: Dict[str, Any]) -> str:
        """Substitute ``{key}`` placeholders in *template* with *slots* values.

        Unknown placeholders are left unchanged.
        """
        def replacer(match: re.Match) -> str:
            key = match.group(1)
            return str(slots[key]) if key in slots else match.group(0)

        return re.sub(r"\{(\w+)\}", replacer, template)
