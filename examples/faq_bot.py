"""
examples/faq_bot.py — FAQ bot with slot filling and dialogue state management.

Demonstrates:
- Intent detection across a FAQ knowledge base
- Slot filling for a "contact support" intent (name + email)
- Dialogue state transitions
- Session context tracking
- Per-session slot isolation

Run with:
    python examples/faq_bot.py
"""

from chatbot_builder.bot import Chatbot
from chatbot_builder.dialogue import DialogueManager
from chatbot_builder.slots import SlotSchema

# ---------------------------------------------------------------------------
# Build the FAQ bot
# ---------------------------------------------------------------------------

bot = Chatbot(confidence_threshold=0.08)

# --- Intents ---------------------------------------------------------------

bot.add_intent("greeting",       examples=["hello", "hi", "hey", "good morning", "start"])
bot.add_intent("farewell",       examples=["bye", "goodbye", "exit", "quit", "done"])
bot.add_intent("pricing",        examples=["pricing", "cost", "price", "how much", "plans", "subscription"])
bot.add_intent("features",       examples=["features", "what can it do", "capabilities", "functionality", "does it support"])
bot.add_intent("getting_started",examples=["get started", "how to start", "install", "setup", "installation", "begin"])
bot.add_intent("support",        examples=["support", "help", "issue", "problem", "bug", "not working", "broken"])
bot.add_intent("contact",        examples=["contact", "reach you", "email", "talk to someone", "human", "agent"])
bot.add_intent("refund",         examples=["refund", "cancel", "money back", "return", "cancellation"])
bot.add_intent("api",            examples=["api", "rest api", "webhook", "integrate", "sdk", "documentation"])
bot.add_intent("security",       examples=["security", "privacy", "gdpr", "data", "encryption", "safe"])

# --- Responses --------------------------------------------------------------

bot.add_flow({
    "greeting": [
        "Welcome to the FAQ Bot! Ask me about pricing, features, getting started, or support.",
        "Hello! I'm here to answer your questions. Try asking about pricing or features.",
    ],
    "farewell": [
        "Thanks for reaching out! Have a great day.",
        "Goodbye! Don't hesitate to come back if you have more questions.",
    ],
    "pricing": (
        "We offer three plans:\n"
        "  Starter  — Free, up to 1,000 messages/month\n"
        "  Pro      — $29/month, unlimited messages + priority support\n"
        "  Enterprise — Custom pricing, SLA + dedicated account manager\n"
        "Visit our pricing page at example.com/pricing for full details."
    ),
    "features": (
        "Key features include:\n"
        "  - Intent detection with confidence scoring\n"
        "  - Slot filling for structured data collection\n"
        "  - State machine dialogue management\n"
        "  - Per-session isolated context\n"
        "  - Template-based response generation with random variation\n"
        "  - Multi-channel deployment (REST, WebSocket, Slack, Telegram)"
    ),
    "getting_started": (
        "Getting started is easy:\n"
        "  1. pip install chatbot-builder\n"
        "  2. Import Chatbot from chatbot_builder.bot\n"
        "  3. Add intents and a response flow\n"
        "  4. Call bot.respond(message, session_id=...)\n"
        "Full documentation at example.com/docs"
    ),
    "support": [
        "Sorry to hear you're having trouble! Could you describe the issue in more detail?",
        "I want to help you resolve this. What exactly isn't working?",
    ],
    "contact": (
        "To reach our support team, please provide your name and email address "
        "and we'll get back to you within one business day."
    ),
    "refund": (
        "We offer a 30-day money-back guarantee on all paid plans. "
        "To request a refund, email refunds@example.com with your order ID."
    ),
    "api": (
        "Our REST API is available at api.example.com. "
        "Full API reference, SDKs for Python, Node, and Go, and webhook docs "
        "are all available at example.com/docs/api."
    ),
    "security": (
        "Security is our top priority:\n"
        "  - All data encrypted in transit (TLS 1.3) and at rest (AES-256)\n"
        "  - GDPR and CCPA compliant\n"
        "  - SOC 2 Type II certified\n"
        "  - Regular third-party penetration testing\n"
        "Our security whitepaper is available at example.com/security"
    ),
    "default": [
        "I don't have an answer for that specific question. "
        "Try asking about pricing, features, getting started, support, the API, or security.",
        "Hmm, I'm not sure about that one. I can help with pricing, features, setup, or support.",
    ],
})

# --- Slot filling for the "contact" intent ----------------------------------

name_schema = SlotSchema(
    name="user_name",
    slot_type="text",
    required=True,
    prompt="What is your name?",
)
email_schema = SlotSchema(
    name="user_email",
    slot_type="email",
    required=True,
    prompt="What is your email address?",
)

# Register slots globally so they persist across turns
bot.add_slot_schema(name_schema)
bot.add_slot_schema(email_schema)

# Require name + email before the "contact" intent resolves
bot.set_required_slots("contact", ["user_name", "user_email"])

# Override the contact response template to use slot values
bot.response_generator.add_template("contact", [
    "Thanks {user_name}! We'll reach out to {user_email} within one business day.",
    "Got it, {user_name}. Expect a reply at {user_email} soon.",
])

# --- Dialogue state machine -------------------------------------------------

# Configure the shared dialogue manager for the demo session
# (In production you'd configure dm per-session via bot.get_dialogue_manager())
# We set up a linear flow: idle -> greeted -> ... -> idle
# The bot handles slot-gating automatically via set_required_slots above.

# ---------------------------------------------------------------------------
# Demo runner (non-interactive)
# ---------------------------------------------------------------------------

def run_demo() -> None:
    """Run a scripted FAQ bot conversation to demonstrate all features."""
    print("=" * 60)
    print("  FAQ Bot Demo")
    print("=" * 60)

    session_id = "faq-demo-session"
    bot.reset_session(session_id)  # start fresh

    exchanges = [
        "Hello!",
        "What does it cost?",
        "What features does it have?",
        "How do I get started?",
        "Tell me about the API",
        "Is my data secure?",
        "I need to contact support",
        # Now provide name (slot filling)
        "My name is Alice",
        # Now provide email (slot filling)
        "My email is alice@example.com",
        "Thanks!",
        "Bye",
    ]

    for user_msg in exchanges:
        print(f"\nUser: {user_msg}")
        reply = bot.respond(user_msg, session_id=session_id)
        print(f"Bot:  {reply}")

    # Show session state at the end
    session = bot.session_manager.get_session(session_id)
    if session:
        print("\n" + "=" * 60)
        print(f"  Session summary — {session.turn_count} turns")
        print(f"  Last intent: {session.context.get('last_intent')}")
        filler = bot.get_slot_filler(session_id)
        if filler:
            filled = filler.get_filled_slots()
            print(f"  Filled slots: {filled}")
        print("=" * 60)


# ---------------------------------------------------------------------------
# Interactive REPL
# ---------------------------------------------------------------------------

def run_interactive() -> None:
    print("=" * 60)
    print("  FAQ Bot  (type 'quit' to exit)")
    print("=" * 60)
    print("Ask about: pricing, features, getting started, support,")
    print("           contact, refund, api, security")
    print()

    session_id = "interactive-session"

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBot: Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "q"}:
            print("Bot: Goodbye!")
            break

        reply = bot.respond(user_input, session_id=session_id)
        print(f"Bot: {reply}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    if "--interactive" in sys.argv or "-i" in sys.argv:
        run_interactive()
    else:
        run_demo()
        print("\nTip: run with --interactive (or -i) for live chat mode.")
