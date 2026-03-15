"""
examples/simple_chatbot.py — Minimal working chatbot demonstration.

Run with:
    python examples/simple_chatbot.py
"""

from chatbot_builder.bot import Chatbot

# ---------------------------------------------------------------------------
# Build the bot
# ---------------------------------------------------------------------------

bot = Chatbot(confidence_threshold=0.1)

# Register intents with example phrases
bot.add_intent("greeting",   examples=["hello", "hi", "hey", "good morning", "howdy"])
bot.add_intent("farewell",   examples=["bye", "goodbye", "see you", "later", "take care"])
bot.add_intent("thanks",     examples=["thank you", "thanks", "cheers", "appreciated"])
bot.add_intent("help",       examples=["help", "what can you do", "commands", "options"])
bot.add_intent("weather",    examples=["weather", "forecast", "temperature", "rain", "sunny"])
bot.add_intent("joke",       examples=["joke", "tell me a joke", "make me laugh", "funny"])

# Register response flow: intent -> response template(s)
bot.add_flow({
    "greeting": [
        "Hello! How can I help you today?",
        "Hi there! What can I do for you?",
        "Hey! Great to hear from you. What do you need?",
    ],
    "farewell": [
        "Goodbye! Have a great day!",
        "See you later! Take care.",
        "Bye! Come back anytime.",
    ],
    "thanks": [
        "You're welcome!",
        "Happy to help!",
        "Anytime!",
    ],
    "help": (
        "I can help with: greetings, weather info, jokes, and general chat. "
        "Just type naturally and I'll do my best!"
    ),
    "weather": (
        "I don't have live weather data right now, but you can check "
        "weather.com or your local forecast app for up-to-date info."
    ),
    "joke": [
        "Why don't scientists trust atoms? Because they make up everything!",
        "What do you call a fake noodle? An impasta!",
        "Why did the scarecrow win an award? He was outstanding in his field!",
    ],
    "default": [
        "I'm not sure I understand. Could you rephrase that?",
        "Sorry, I didn't quite catch that. Try asking something else.",
    ],
})

# ---------------------------------------------------------------------------
# Interactive REPL
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 50)
    print("  Simple Chatbot  (type 'quit' to exit)")
    print("=" * 50)

    session_id = "demo-session"

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBot: Goodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in {"quit", "exit", "q"}:
            print("Bot: Goodbye!")
            break

        reply = bot.respond(user_input, session_id=session_id)
        print(f"Bot: {reply}")

        # Show intent debug info
        intent = bot.intent_detector.detect(user_input)
        confidence = bot.intent_detector.get_confidence()
        print(f"     [intent={intent}, confidence={confidence:.2f}]")


if __name__ == "__main__":
    main()
