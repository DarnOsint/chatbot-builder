"""
chatbot_builder — A framework for rapidly building production chatbots.

Public API surface:
    Chatbot          — top-level orchestrator
    IntentDetector   — intent classification
    SlotFiller       — entity extraction and validation
    DialogueManager  — state machine conversation flow
    SessionManager   — per-user session state
    ResponseGenerator — template-based response generation
"""

from chatbot_builder.bot import Chatbot
from chatbot_builder.intent import IntentDetector
from chatbot_builder.slots import SlotFiller
from chatbot_builder.dialogue import DialogueManager
from chatbot_builder.session import SessionManager
from chatbot_builder.response import ResponseGenerator

__all__ = [
    "Chatbot",
    "IntentDetector",
    "SlotFiller",
    "DialogueManager",
    "SessionManager",
    "ResponseGenerator",
]

__version__ = "0.1.0"
__author__ = "DarnOsint"
__license__ = "MIT"
