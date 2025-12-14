# Tanui Assistant 🎙️ (Syvellas Platform)

A modern AI voice assistant with multi-provider LLM support, Text-to-Speech, wake word detection, and comprehensive platform integrations.

## ✨ Features

### 🤖 Multi-Provider AI
- **5 LLM Providers**: OpenAI, Anthropic, Gemini, Ollama, OpenRouter
- **Smart Routing**: DeepSeek-style query classification
- **Response Modes**: Quick Reply, Auto, Deep Think
- **Temperature & Tone**: Adjustable creativity settings

### 🎙️ Voice Capabilities
- **Wake Word Detection**: "Hey Tanui" activation
- **Voice Activity Detection (VAD)**: Auto-stop recording
- **Multiple TTS Providers**: Supertonic (local), ElevenLabs (cloud)
- **Voice Preview**: Test voices before selecting

### 📚 Knowledge Base (RAG)
- **Document Upload**: Drag-and-drop support
- **Vector Embeddings**: Semantic search with Ollama
- **Source Attribution**: Transparent citations
- **Context Preview**: See RAG sources being used

### 🔗 Platform Integrations
- **Asana**: Projects & tasks management
- **Trello**: Boards & cards management
- **Microsoft 365**: To Do, OneDrive, Calendar, Mail
- **Google Drive**: File storage
- **Notion**: Notes & pages

### 📹 Real-Time Communication
- **LiveKit Meet**: Video/voice conferencing
- **Call Mode**: Hands-free conversation

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- Ollama (optional, for local models)

### Installation

```bash
# Clone and setup
git clone <your-repo-url>
cd Assistant

# Backend
pip install -r requirements.txt

# Frontend
cd src/web/client && npm install && cd ../../..

# Configure
cp .env.example .env
# Edit .env with your API keys
```

### Running

```bash
# Option 1: Docker (recommended)
docker compose up -d

# Option 2: Local development
python src/backend/main.py   # API on :5001
cd src/web/client && npm run dev   # Frontend on :3000
```

---

## 📁 Architecture

```
Assistant/
├── src/
│   ├── backend/                    # NEW: Modular Flask backend
│   │   ├── main.py                 # App factory
│   │   ├── config.py               # Feature settings
│   │   ├── routes/
│   │   │   ├── settings.py         # Feature toggles
│   │   │   ├── chat.py             # Chat endpoints
│   │   │   ├── conversations.py    # CRUD
│   │   │   ├── integrations.py     # OAuth
│   │   │   ├── knowledge.py        # RAG
│   │   │   └── voice.py            # TTS preview
│   │   ├── providers/
│   │   │   ├── llm/                # AI providers
│   │   │   │   ├── openai.py
│   │   │   │   ├── anthropic.py
│   │   │   │   ├── gemini.py
│   │   │   │   ├── ollama.py
│   │   │   │   └── openrouter.py
│   │   │   └── tts/                # Voice providers
│   │   │       ├── supertonic.py
│   │   │       └── elevenlabs.py
│   │   ├── services/
│   │   │   ├── task_router.py      # Smart routing
│   │   │   └── livekit.py          # Video tokens
│   │   └── knowledge/
│   │       ├── embeddings.py       # Vector search
│   │       └── attribution.py      # Citations
│   │
│   ├── assistant/                  # Core AI logic
│   │   ├── pipeline.py             # Main processing
│   │   ├── integrations/           # OAuth integrations
│   │   │   ├── asana.py
│   │   │   ├── trello.py
│   │   │   └── microsoft_graph.py
│   │   └── ...
│   │
│   └── web/
│       ├── app.py                  # Legacy Flask app
│       └── client/                 # Next.js frontend
│           └── src/components/
│               ├── FeatureToggles.tsx
│               ├── ProviderSelector.tsx
│               ├── KnowledgeManager.tsx
│               ├── VoicePreview.tsx
│               ├── ContextPreview.tsx
│               ├── IntegrationHub.tsx
│               └── LiveKitMeet.tsx
│
├── config/
│   └── livekit.yaml               # Video server config
├── docker-compose.yml             # Development
├── docker-compose.prod.yml        # Production
└── docs/
    └── PLATFORM_SETUP.md          # Full deployment guide
```

---

## 🔧 Environment Variables

```env
# AI Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_AI_KEY=...
OPENROUTER_API_KEY=sk-or-v1-...
OLLAMA_HOST=http://localhost:11434

# Integrations
ASANA_CLIENT_ID=
ASANA_CLIENT_SECRET=
TRELLO_API_KEY=
TRELLO_API_SECRET=
MS_CLIENT_ID=
MS_CLIENT_SECRET=

# LiveKit (Video)
LIVEKIT_URL=wss://...
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=

# Database
DATABASE_URL=sqlite:///conversations.db
```

---

## 🎯 API Endpoints

### Settings
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/PATCH | `/api/settings/features` | Feature toggles |
| GET/PATCH | `/api/settings/llm-provider` | AI provider |
| GET/PATCH | `/api/settings/tts-provider` | Voice provider |
| POST | `/api/settings/api-key/:provider` | Store API key |

### Knowledge (RAG)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/rag/sources` | List/upload sources |
| DELETE | `/api/rag/sources/:id` | Remove source |
| POST | `/api/rag/search` | Search knowledge |
| POST | `/api/rag/context` | Get context for chat |

### Voice
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/voice/preview` | Generate voice sample |
| GET | `/api/voice/voices` | List available voices |
| POST | `/api/voice/synthesize` | TTS synthesis |

### Integrations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/integrations` | List all integrations |
| POST | `/api/integrations/connect` | Start OAuth flow |
| DELETE | `/api/integrations/:id` | Disconnect |
| POST | `/api/integrations/:id/test` | Test connection |

---

## 🚢 Production Deployment

See [docs/PLATFORM_SETUP.md](docs/PLATFORM_SETUP.md) for full deployment guide.

```bash
# Build and deploy
docker compose -f docker-compose.prod.yml up -d

# View logs
docker compose -f docker-compose.prod.yml logs -f api
```

---

## 🤝 Contributing

Pull requests welcome! Please open an issue first to discuss major changes.

## 📄 License

MIT
