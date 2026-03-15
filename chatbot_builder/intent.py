"""
intent.py — Intent detection via example-based matching.

IntentDetector compares incoming text against registered example phrases using
normalised token overlap, producing a confidence score in [0.0, 1.0] for every
registered intent and returning the highest-scoring one.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class IntentEntry(BaseModel):
    """Internal representation of a registered intent."""

    name: str
    examples: List[str] = Field(default_factory=list)
    # Pre-tokenised examples stored for efficient comparison
    token_sets: List[frozenset] = Field(default_factory=list)

    model_config = {"arbitrary_types_allowed": True}


class ClassificationResult(BaseModel):
    """Full classification result returned by classify()."""

    intent: str
    confidence: float
    scores: Dict[str, float]


def _tokenise(text: str) -> frozenset:
    """Lower-case and split text into a set of alphabetic tokens."""
    return frozenset(re.findall(r"[a-z]+", text.lower()))


def _jaccard(a: frozenset, b: frozenset) -> float:
    """Jaccard similarity between two token sets."""
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


class IntentDetector:
    """
    Detects user intent from raw text using example-based similarity matching.

    Usage::

        detector = IntentDetector()
        detector.add_intent("greeting", ["hello", "hi", "hey"])
        detector.add_intent("farewell", ["bye", "goodbye", "see you"])

        intent = detector.detect("Hey there!")
        print(intent)          # "greeting"
        print(detector.get_confidence())  # e.g. 0.5
    """

    def __init__(self) -> None:
        self._intents: Dict[str, IntentEntry] = {}
        self._last_result: Optional[ClassificationResult] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_intent(self, name: str, examples: List[str]) -> None:
        """Register a named intent with a list of example phrases.

        If the intent already exists, the new examples are appended to the
        existing ones.

        Args:
            name:     Unique intent label (e.g. ``"greeting"``).
            examples: List of representative utterances for this intent.
        """
        if not name:
            raise ValueError("Intent name must be a non-empty string.")
        if not examples:
            raise ValueError("At least one example phrase is required.")

        if name in self._intents:
            entry = self._intents[name]
            for ex in examples:
                entry.examples.append(ex)
                entry.token_sets.append(_tokenise(ex))
        else:
            self._intents[name] = IntentEntry(
                name=name,
                examples=list(examples),
                token_sets=[_tokenise(ex) for ex in examples],
            )

    def detect(self, text: str) -> str:
        """Run intent detection and return the best-matching intent name.

        Falls back to ``"default"`` when no intent is registered or no
        example produces a non-zero similarity score.

        Args:
            text: Raw user input string.

        Returns:
            The name of the matched intent.
        """
        result = self._run_classification(text)
        self._last_result = result
        return result.intent

    def get_confidence(self) -> float:
        """Return the confidence score from the most recent ``detect()`` call.

        Returns:
            Confidence in ``[0.0, 1.0]``, or ``0.0`` if ``detect()`` has not
            been called yet.
        """
        if self._last_result is None:
            return 0.0
        return self._last_result.confidence

    def classify(self) -> Optional[ClassificationResult]:
        """Return the full classification result from the last ``detect()`` call.

        Returns:
            A :class:`ClassificationResult` containing the winning intent,
            its confidence, and the raw score for every registered intent.
            ``None`` if ``detect()`` has not been called yet.
        """
        return self._last_result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _run_classification(self, text: str) -> ClassificationResult:
        """Score every registered intent against *text* and return a result."""
        if not self._intents:
            return ClassificationResult(intent="default", confidence=0.0, scores={})

        query_tokens = _tokenise(text)
        scores: Dict[str, float] = {}

        for name, entry in self._intents.items():
            if not entry.token_sets:
                scores[name] = 0.0
                continue
            best = max(_jaccard(query_tokens, ts) for ts in entry.token_sets)
            scores[name] = round(best, 4)

        best_intent = max(scores, key=lambda k: scores[k])
        best_score = scores[best_intent]

        if best_score == 0.0:
            best_intent = "default"

        return ClassificationResult(
            intent=best_intent,
            confidence=best_score,
            scores=scores,
        )
