"""
slots.py — Slot filling and validation.

A slot is a named piece of information the bot needs to collect from the user
(e.g. city, date, quantity).  SlotFiller extracts candidate values from raw
text using configurable extraction strategies and applies optional validation
rules.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

class SlotSchema(BaseModel):
    """Definition of a single slot the bot wants to extract.

    Attributes:
        name:       Unique slot identifier (e.g. ``"city"``).
        required:   Whether this slot must be filled before proceeding.
        slot_type:  One of ``"text"``, ``"number"``, ``"email"``, ``"date"``,
                    ``"phone"``, or ``"pattern"``.
        pattern:    A regex pattern string used when ``slot_type="pattern"``.
        prompt:     Question to ask the user when this slot is missing.
    """

    name: str
    required: bool = True
    slot_type: str = "text"  # text | number | email | date | phone | pattern
    pattern: Optional[str] = None
    prompt: str = ""


class SlotValue(BaseModel):
    """A successfully extracted slot value."""

    name: str
    raw: str
    value: Any
    valid: bool = True


# ---------------------------------------------------------------------------
# Built-in extraction patterns
# ---------------------------------------------------------------------------

_PATTERNS: Dict[str, re.Pattern] = {
    "number": re.compile(r"\b\d+(?:[.,]\d+)?\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    "date": re.compile(
        r"\b(?:\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}"
        r"|\d{4}[/\-]\d{1,2}[/\-]\d{1,2}"
        r"|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,?\s*\d{4})?)\b",
        re.IGNORECASE,
    ),
    "phone": re.compile(
        r"\b(?:\+?\d[\d\s\-().]{7,}\d)\b"
    ),
}


def _extract_by_type(slot_type: str, pattern: Optional[str], text: str) -> Optional[str]:
    """Return the first match for the given slot type, or None."""
    if slot_type == "text":
        # For generic text slots we return the whole input trimmed.
        stripped = text.strip()
        return stripped if stripped else None

    if slot_type == "pattern" and pattern:
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(0) if m else None

    compiled = _PATTERNS.get(slot_type)
    if compiled:
        m = compiled.search(text)
        return m.group(0) if m else None

    return None


# ---------------------------------------------------------------------------
# SlotFiller
# ---------------------------------------------------------------------------

class SlotFiller:
    """Extracts and validates named slot values from user input.

    Usage::

        filler = SlotFiller()
        schemas = [
            SlotSchema(name="city", slot_type="text", prompt="Which city?"),
            SlotSchema(name="date", slot_type="date", prompt="What date?"),
        ]
        filler.extract("I want to fly to Paris on 2025-06-01", schemas)
        print(filler.get_filled_slots())   # {"city": "Paris on 2025-06-01", "date": "2025-06-01"}
        print(filler.get_missing_slots())  # []
    """

    def __init__(self) -> None:
        self._filled: Dict[str, SlotValue] = {}
        self._schemas: Dict[str, SlotSchema] = {}
        self._validators: Dict[str, Callable[[Any], bool]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, text: str, slots: List[SlotSchema]) -> Dict[str, Any]:
        """Extract slot values from *text* using the provided slot schemas.

        Previously filled slots are preserved; only missing or invalid slots
        are re-attempted.

        Args:
            text:  Raw user input.
            slots: List of :class:`SlotSchema` objects describing what to extract.

        Returns:
            Dict mapping slot name to extracted (raw string) value for slots
            that were successfully extracted in this call.
        """
        newly_filled: Dict[str, Any] = {}

        for schema in slots:
            self._schemas[schema.name] = schema

            # Skip slots already validly filled.
            existing = self._filled.get(schema.name)
            if existing and existing.valid:
                continue

            raw = _extract_by_type(schema.slot_type, schema.pattern, text)
            if raw is None:
                continue

            valid = self.validate_slot(schema.name, raw)
            coerced = self._coerce(schema.slot_type, raw)
            slot_val = SlotValue(name=schema.name, raw=raw, value=coerced, valid=valid)
            self._filled[schema.name] = slot_val
            newly_filled[schema.name] = raw

        return newly_filled

    def get_filled_slots(self) -> Dict[str, Any]:
        """Return all validly filled slots as a ``{name: value}`` dict."""
        return {
            name: sv.value
            for name, sv in self._filled.items()
            if sv.valid
        }

    def get_missing_slots(self) -> List[str]:
        """Return names of required slots that have not yet been validly filled.

        Only slots whose schemas have been registered via :meth:`extract` are
        considered.
        """
        missing = []
        for name, schema in self._schemas.items():
            if not schema.required:
                continue
            sv = self._filled.get(name)
            if sv is None or not sv.valid:
                missing.append(name)
        return missing

    def validate_slot(self, name: str, value: Any) -> bool:
        """Run the registered validator (if any) for *name* against *value*.

        Falls back to ``True`` when no custom validator has been registered.

        Args:
            name:  Slot name.
            value: Candidate value to validate.

        Returns:
            ``True`` if the value passes validation, ``False`` otherwise.
        """
        validator = self._validators.get(name)
        if validator is None:
            return True
        try:
            return bool(validator(value))
        except Exception:
            return False

    def add_validator(self, name: str, fn: Callable[[Any], bool]) -> None:
        """Register a custom validation function for a slot.

        Args:
            name: Slot name to attach the validator to.
            fn:   Callable that accepts the candidate value and returns bool.
        """
        self._validators[name] = fn

    def reset(self) -> None:
        """Clear all filled slots (schemas and validators are retained)."""
        self._filled = {}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _coerce(slot_type: str, raw: str) -> Any:
        """Attempt type coercion on *raw* based on *slot_type*."""
        if slot_type == "number":
            try:
                cleaned = raw.replace(",", ".")
                return float(cleaned) if "." in cleaned else int(cleaned)
            except ValueError:
                return raw
        return raw
