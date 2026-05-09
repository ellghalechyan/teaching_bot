# Agentic Telegram Teaching Assistant

A Telegram bot that turns lecture slides into a full teaching package using a local LLM.

## What it does

1. You upload lecture slides (PDF)
2. Bot extracts text, summarizes content, builds a concept map
3. Generates a full timed lesson plan with exercises
4. Finds 3 supporting web resources
5. Drafts a professional email
6. Sends the email only after your confirmation

## Project Structure

```
teaching_bot/
├── bot.py                  # Telegram bot, all commands
├── llm_backend.py          # Wraps llama.cpp server
├── requirements.txt        # Python dependencies
├── .env.example            # Token template
├── agents/
│   ├── orchestrator.py     # Chains all steps together
│   └── prompts.py          # All LLM prompts
├── tools/
│   ├── slides.py           # PDF text extraction
│   ├── web_search.py       # SerpAPI web search
│   └── email.py            # Gmail SMTP
└── examples/
    ├── sample_slides.pdf   # Sample input
    └── sample_output.md    # Sample generated output
```

## Setup

### 1. Clone the repo
```bash
git clone <your-repo-url>
cd teaching_bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
```

Open `.env` and fill in:

| Variable | Where to get it |
|---|---|
| `TELEGRAM_BOT_TOKEN` | @BotFather on Telegram |
| `SERPAPI_KEY` | serpapi.com  |
| `EMAIL_ADDRESS` | Your Gmail address |
| `EMAIL_APP_PASSWORD` | myaccount.google.com/apppasswords |

### 3. Install llama.cpp
```bash
brew install llama.cpp
```

### 4. Download the model
```bash
curl -L -o phi3-mini.gguf \
  https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf
```

### 5. Start the LLM server
Open a terminal and run (keep it running):
```bash
llama-server -m phi3-mini.gguf --port 8080 --ctx-size 4096
```

### 6. Start the bot
Open another terminal and run:
```bash
source venv/bin/activate
python bot.py
```

## Commands

| Command | Description |
|---|---|
| `/start` | Welcome message and instructions |
| `/help` | List all commands and limitations |
| `/plan` | Generate teaching package from slides |
| `/research` | Find supporting web resources |
| `/status` | Show current progress |
| `/send` | Send approved plan by email |
| `/reset` | Clear session and start fresh |

## Model Info

| Property | Value |
|---|---|
| Model | Phi-3-mini-4k-instruct |
| Format | GGUF |
| Quantization | Q4 (4-bit) |
| Size | ~2.4 GB |
| Context length | 4096 tokens |
| Backend | llama.cpp (CPU) |
| Approx. speed | 5-15 tokens/sec on Apple M2 |

**Server start command:**
```bash
llama-server -m phi3-mini.gguf --port 8080 --ctx-size 4096
```

## Architecture

```
Telegram Bot API
      │
      ▼
Session State (orchestrator.py)
      │
      ▼
Agent Orchestrator
      │
      ├── Slide Parser    (tools/slides.py)
      ├── Web Search      (tools/web_search.py)
      ├── Email Sender    (tools/email.py)
      └── Local LLM       (llm_backend.py)
                │
                ▼
          llama.cpp server
                │
                ▼
        phi3-mini.gguf
```

## Agent Workflow Steps

1. **Slide ingestion** — extract text with page references
2. **Slide summary** — 3-4 sentence overview of content
3. **Concept map** — main concepts and prerequisites
4. **Teaching plan** — timed plan with objectives, exercises, recap
5. **Revision** — LLM self-checks the plan for quality
6. **Web research** — 3 real URLs with descriptions
7. **Email draft** — professional email shown as preview
8. **Send** — email sent only after user confirmation

