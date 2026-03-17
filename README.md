# 🎙️ Voice Agent - Complete Setup Guide

AI-powered voice agent for restaurants, clinics, salons & any business.
Built entirely with **free tools** — no paid APIs required.

---

## 🆓 Free Stack

| Layer | Free Tool | Alternative (also free) |
|---|---|---|
| **STT** | Groq Whisper API (free tier) | OpenAI Whisper (local) |
| **LLM** | Groq LLaMA 3.1 (free tier) | Ollama local (offline) |
| **TTS** | gTTS - Google TTS | pyttsx3 (offline) |
| **Vector DB** | ChromaDB (local) | — |
| **Database** | SQLite | — |
| **Backend** | FastAPI (Python) | — |
| **Frontend** | React + Vite | — |

---

## 📁 Project Structure

```
voice-agent/
├── backend/
│   ├── app/
│   │   ├── main.py                  ← FastAPI app entry point
│   │   ├── core/
│   │   │   └── config.py            ← All settings (STT/LLM/TTS engine choice)
│   │   ├── db/
│   │   │   └── database.py          ← SQLite async setup
│   │   ├── models/
│   │   │   └── company.py           ← DB models: Company, Agent, CallLog, KnowledgeDoc
│   │   ├── services/
│   │   │   ├── stt_service.py       ← Speech-to-Text (Whisper / Groq)
│   │   │   ├── llm_service.py       ← LLM chat (Groq / Ollama)
│   │   │   ├── tts_service.py       ← Text-to-Speech (gTTS / pyttsx3)
│   │   │   ├── knowledge_service.py ← ChromaDB RAG (upload + search)
│   │   │   ├── prompt_service.py    ← System prompts per business type
│   │   │   └── voice_agent_service.py ← Main pipeline orchestrator
│   │   └── api/routes/
│   │       ├── voice.py             ← POST /api/v1/voice-agent
│   │       ├── agents.py            ← Agent CRUD
│   │       ├── companies.py         ← Company CRUD + API key
│   │       ├── knowledge.py         ← Document upload + RAG
│   │       ├── calls.py             ← Call logs + analytics
│   │       └── auth.py              ← API key validation
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  ← Router + auth shell
│   │   ├── index.css                ← Dark theme styles
│   │   ├── pages/
│   │   │   ├── SetupWizard.jsx      ← Onboarding (first run)
│   │   │   ├── Dashboard.jsx        ← Live voice test + analytics
│   │   │   ├── AgentSetup.jsx       ← Create/manage agents
│   │   │   ├── KnowledgePage.jsx    ← Upload docs/text for RAG
│   │   │   └── CallLogsPage.jsx     ← All call history + filters
│   │   ├── components/
│   │   │   ├── Sidebar.jsx          ← Navigation
│   │   │   └── VoiceRecorder.jsx    ← Mic capture + waveform
│   │   └── services/
│   │       └── api.js               ← Axios API client
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
└── start.sh                         ← One-command startup
```

---

## ⚡ Quick Start

### Step 1: Get Free Groq API Key (takes 2 minutes)
1. Go to **https://console.groq.com**
2. Sign up for free
3. Create an API key
4. Free limits: **14,400 requests/day** (LLM) + **7,200 audio seconds/day** (STT)

### Step 2: Backend Setup

```bash
cd voice-agent/backend

# Install Python deps
pip install -r requirements.txt

# Create .env from example
cp .env.example .env

# Edit .env - add your Groq key:
# GROQ_API_KEY=gsk_xxxxxxxxxxxx

# Run the server
uvicorn app.main:app --reload --port 8000
```

API docs available at: **http://localhost:8000/docs**

### Step 3: Frontend Setup

```bash
cd voice-agent/frontend

npm install
npm run dev
```

Frontend at: **http://localhost:5173**

### Step 4: One-command start (both together)

```bash
cd voice-agent
chmod +x start.sh
./start.sh
```

---

## 🔧 Configuration

Edit `backend/.env` to switch engines:

```env
# ── STT ──────────────────────────────────────
STT_ENGINE=groq          # "groq" (fast, free) or "whisper" (offline)
GROQ_API_KEY=gsk_xxx     # From console.groq.com

# ── LLM ──────────────────────────────────────
LLM_ENGINE=groq          # "groq" (fast) or "ollama" (100% offline)
GROQ_LLM_MODEL=llama-3.1-8b-instant

# ── TTS ──────────────────────────────────────
TTS_ENGINE=gtts          # "gtts" (Google) or "pyttsx3" (offline)
TTS_LANGUAGE=en          # en / ta / hi / te / kn / ml

# ── Go 100% Offline ──────────────────────────
# STT_ENGINE=whisper
# LLM_ENGINE=ollama
# TTS_ENGINE=pyttsx3
```

### 100% Offline Mode

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.2

# Set in .env:
STT_ENGINE=whisper
LLM_ENGINE=ollama
TTS_ENGINE=pyttsx3
```

---

## 🌐 API Endpoints

```
POST   /api/v1/voice-agent              ← Main: audio → STT → LLM → TTS
POST   /api/v1/voice-agent/text         ← Test: text → LLM → TTS (no mic needed)
DELETE /api/v1/voice-agent/session/{id} ← End session / clear memory

GET    /api/v1/agents/                  ← List agents
POST   /api/v1/agents/                  ← Create agent
PATCH  /api/v1/agents/{id}              ← Update agent
DELETE /api/v1/agents/{id}              ← Delete agent

POST   /api/v1/knowledge/upload         ← Upload PDF/TXT files
POST   /api/v1/knowledge/text           ← Add text directly
GET    /api/v1/knowledge/{agent_id}     ← List knowledge docs
DELETE /api/v1/knowledge/{agent_id}/all ← Clear all docs

GET    /api/v1/calls/                   ← Call logs (filterable)
GET    /api/v1/calls/analytics          ← Stats: intent, sentiment, volume

POST   /api/v1/companies/               ← Register company (get API key)
GET    /api/v1/companies/{id}           ← Get company details

GET    /health                          ← Health check
```

---

## 🏪 Business Presets

The system has pre-built prompts for each type:

| Type | Capabilities |
|---|---|
| **Restaurant** | Table reservations, menu Q&A, takeout orders, hours |
| **Clinic** | Appointments, patient triage, FAQ, emergency routing |
| **Salon** | Bookings, stylist availability, services, pricing |
| **General** | FAQs, inquiries, message taking, scheduling |

---

## 📦 Adding New Business Types

Edit `backend/app/services/prompt_service.py`:

```python
BUSINESS_PROMPTS["spa"] = """
You are {agent_name}, a relaxing and helpful assistant for {business_name} spa.
...
"""
```

---

## 🌍 Multi-Language Support

Set `TTS_LANGUAGE` in `.env`:

| Code | Language |
|---|---|
| `en` | English |
| `ta` | Tamil |
| `hi` | Hindi |
| `te` | Telugu |
| `kn` | Kannada |
| `ml` | Malayalam |

When creating an agent, set `language` field accordingly. gTTS will automatically respond in that language (the LLM will also need prompting to respond in that language — add it to custom_instructions).

---

## 💡 How to Sell This

Each client gets:
1. Their own **company account** with unique API key
2. **Custom agents** with their business knowledge uploaded
3. A **dashboard** to monitor all calls and analytics
4. Agents that learn from their **uploaded menus / FAQs / policies**

You host the backend once, and serve unlimited clients from it.
