## 💖 Support This Project — Donations Keep It Free!

Built for the developer and AI agent community. If this saved you hours of work, please consider donating:

- **Bitcoin (BTC):** `bc1pzwa89e05x3ym25729tdduc0t77ktpe2xf24mwlw6ryamx3dz6v9q478eul`
- **Solana (SOL):** `DScse4Skd1JpW3sc7RrdMeJdZVkUpXw6X98B28Uv9Gmp`

Every contribution keeps this project free and actively maintained. Thank you! 🙏

---

# chatbot-builder

A Python framework for rapidly building production-ready chatbots with intent detection, slot filling, dialogue management, and multi-channel deployment.

---

## Features

- **Intent Detection** — Keyword and example-based intent matching with confidence scoring
- **Slot Filling** — Extract and validate named entities from user input
- **Dialogue Management** — State machine-driven conversation flow with context tracking
- **Session Management** — Isolated per-user session state with context persistence
- **Response Generation** — Template-based response generation with random variation support
- **Multi-channel Ready** — Clean API surface suitable for REST, WebSocket, CLI, or messaging platform integration

---

## Installation

```bash
git clone https://github.com/DarnOsint/chatbot-builder.git
cd chatbot-builder
pip install -r requirements.txt
pip install -e .
```

---

## Quick Start

```python
from chatbot_builder.bot import Chatbot
from chatbot_builder.intent import IntentDetector
from chatbot_builder.slots import SlotFiller
from chatbot_builder.dialogue import DialogueManager
from chatbot_builder.response import ResponseGenerator

bot = Chatbot()

bot.add_intent("greeting", examples=["hello", "hi", "hey", "good morning"])
bot.add_intent("farewell", examples=["bye", "goodbye", "see you", "later"])

bot.add_flow({
    "greeting": "Hello! How can I help you today?",
    "farewell": "Goodbye! Have a great day!",
    "default": "I'm not sure I understand. Could you rephrase that?"
})

response = bot.respond("Hello there!", session_id="user-123")
print(response)
```

---

## Project Structure

```
chatbot-builder/
├── chatbot_builder/
│   ├── __init__.py         # Package exports
│   ├── bot.py              # Main Chatbot orchestrator
│   ├── intent.py           # IntentDetector
│   ├── slots.py            # SlotFiller
│   ├── dialogue.py         # DialogueManager
│   ├── session.py          # SessionManager
│   └── response.py         # ResponseGenerator
├── examples/
│   ├── simple_chatbot.py   # Minimal working chatbot
│   └── faq_bot.py          # FAQ bot with slot filling
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Module Reference

### `Chatbot` (`bot.py`)

The top-level orchestrator that wires all components together.

| Method | Description |
|---|---|
| `respond(message, session_id)` | Process a user message and return a response string |
| `add_intent(intent)` | Register an intent (dict or IntentDetector entry) |
| `add_flow(flow)` | Register a dialogue flow mapping intents to responses |
| `reset_session(session_id)` | Clear all session state for a given user |

### `IntentDetector` (`intent.py`)

Detects user intent from raw text using example-based matching.

| Method | Description |
|---|---|
| `detect(text)` | Run detection and return the best matching intent name |
| `add_intent(name, examples)` | Register a named intent with example phrases |
| `get_confidence()` | Return the confidence score from the last `detect()` call |
| `classify()` | Return full classification result with all intent scores |

### `SlotFiller` (`slots.py`)

Extracts and validates slot values from user input.

| Method | Description |
|---|---|
| `extract(text, slots)` | Extract slot values from text given a slot schema |
| `get_filled_slots()` | Return dict of successfully filled slots |
| `get_missing_slots()` | Return list of required slots not yet filled |
| `validate_slot(name, value)` | Run validation logic for a named slot |

### `DialogueManager` (`dialogue.py`)

State machine for managing conversation flow.

| Method | Description |
|---|---|
| `get_next_action(intent, slots, context)` | Determine the next action based on intent and context |
| `transition(state, event)` | Trigger a state transition |
| `get_current_state()` | Return the current dialogue state |

### `SessionManager` (`session.py`)

Manages isolated per-user session state.

| Method | Description |
|---|---|
| `create_session()` | Create and return a new session ID |
| `get_session(id)` | Retrieve session data by ID |
| `update_context(id, key, val)` | Set a context key/value in a session |
| `clear_session(id)` | Delete all data for a session |

### `ResponseGenerator` (`response.py`)

Generates natural language responses from templates.

| Method | Description |
|---|---|
| `generate(template, slots)` | Render a template string with slot values |
| `add_template(intent, templates)` | Register one or more response templates for an intent |
| `random_variation()` | Return a randomly selected template for the last matched intent |

---

## Multi-Channel Deployment

The `Chatbot.respond()` method is stateless from the caller's perspective — it accepts a `session_id` and returns a plain string. You can wrap it in any transport layer:

**REST API (Flask example):**
```python
from flask import Flask, request, jsonify
from chatbot_builder.bot import Chatbot

app = Flask(__name__)
bot = Chatbot()
# ... configure bot ...

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json
    reply = bot.respond(data["message"], session_id=data["session_id"])
    return jsonify({"reply": reply})
```

**WebSocket / Slack / Telegram:** Pass the incoming message text and a stable user ID as `session_id` to `bot.respond()` and forward the return value to the channel.

---

## Examples

Run the included examples directly:

```bash
python examples/simple_chatbot.py
python examples/faq_bot.py
```

---

## Contributing

Pull requests are welcome. Please open an issue first for significant changes.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit your changes
4. Open a pull request

---

## License

MIT License — see [LICENSE](LICENSE) for full text.
