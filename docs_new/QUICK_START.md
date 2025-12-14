# Quick Start Guide - Assistant Application

## System Status

✅ **All Critical Issues Fixed:**
- Flask app imports successfully with modular backend
- 40 API endpoints registered and ready
- Database initialized with all required tables
- Configuration system in place
- CORS enabled for local development
- All 37 dependencies listed in requirements.txt

## Prerequisites

- Python 3.11+ (recommended 3.11.7)
- pip (Python package manager)
- Optional: Docker & Docker Compose (for containerized deployment)

## Installation

### 1. Install Dependencies

```bash
cd J:\Assistant
pip install -r requirements.txt
```

Expected output: All 37 packages installed successfully, including:
- Flask & flask-cors
- aiohttp & requests
- python-dotenv for .env support
- onnxruntime for local TTS
- All other dependencies

### 2. Configure Environment

The `.env` file is already created with placeholder values. Fill in your credentials:

```bash
# Essential API Keys (get from providers)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
ELEVENLABS_API_KEY=...
OPENROUTER_API_KEY=...

# OAuth Integrations (get from developer portals)
ASANA_CLIENT_ID=...
ASANA_CLIENT_SECRET=...
TRELLO_API_KEY=...
TRELLO_API_SECRET=...
# ... etc for Microsoft, Google, Notion

# Optional: Email Configuration (for login codes)
SMTP_SERVER=smtp.gmail.com
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=...

# Optional: LiveKit (for video features)
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
```

## Starting the Application

### Option 1: Direct Python (Recommended for Development)

```bash
cd J:\Assistant
python src/web/app_new.py
```

The app will start on http://localhost:5000

### Option 2: Flask CLI

```bash
cd J:\Assistant
python -m flask --app src.web.app_new run
```

### Option 3: Docker (Recommended for Production)

```bash
cd J:\Assistant
docker-compose up --build
```

This will start:
- Backend API on http://localhost:5000
- Frontend on http://localhost:3002 (if enabled in docker-compose.yml)
- Database: SQLite at `conversations.db`

## Verifying the Installation

### Health Check

The application provides a health check endpoint:

```bash
curl http://localhost:5000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2025-12-10T06:37:59.099151",
  "database": "connected",
  "pipeline": "running",
  "backend": "modular"
}
```

### API Routes Available (40 endpoints)

The application includes comprehensive API routes for:

**Settings** (`/api/settings/`)
- GET/PUT `/features` - Feature toggles
- GET/PUT `/llm-provider` - LLM configuration
- GET/PUT `/tts-provider` - Text-to-speech settings
- GET/PUT `/voice-settings` - Voice/audio settings
- GET/POST `/api-keys` - Manage API credentials

**Chat** (`/api/chat/`)
- POST `/send` - Send chat message with streaming support
- POST `/voice/send` - Send voice message
- GET `/models` - List available LLM models
- GET `/voices` - List available TTS voices
- POST `/voice/preview` - Preview TTS voice

**Conversations** (`/api/conversations/`)
- GET `/` - List all conversations
- POST `/` - Create new conversation
- GET `/<id>` - Get conversation details
- PUT `/<id>` - Update conversation
- DELETE `/<id>` - Delete conversation
- GET `/<id>/messages` - Get conversation messages
- POST `/<id>/messages` - Add message to conversation

**Knowledge Base** (`/api/knowledge/`)
- GET `/documents` - List documents
- POST `/documents` - Upload document (PDF, Markdown, Code)
- GET `/search` - Search documents with RAG
- DELETE `/documents/<id>` - Delete document
- GET `/sources` - List RAG sources
- POST `/sources` - Create RAG source

**Integrations** (`/api/integrations/`)
- GET `/available` - List available integrations (Asana, Trello, Microsoft, Google, Notion)
- GET `/<name>/status` - Check integration status
- POST `/<name>/auth` - Start OAuth flow
- GET `/<name>/callback` - OAuth callback handler
- POST `/<name>/disconnect` - Disconnect integration
- GET `/<name>/data` - Fetch data from integration

**Voice** (`/api/voice/`)
- POST `/synthesize` - Synthesize text to speech
- POST `/preview` - Preview voice settings
- GET `/speakers` - List available speakers
- POST `/clone` - Clone voice (advanced)
- GET `/wake-word/status` - Check wake word detection
- POST `/wake-word/listen` - Listen for wake word

## Architecture Overview

### Frontend
- **Technology**: Next.js 16.0.4 (running on port 3002)
- **Location**: `src/web/client/`
- **Features**: React components, WebSocket support, responsive design

### Backend (New Modular Structure)
- **Framework**: Flask 3.0.0
- **Port**: 5000
- **Structure**: Blueprint-based routes + service layer

**Route Blueprints** (`src/backend/routes/`)
- `chat.py` - Chat and streaming endpoints
- `conversations.py` - Conversation CRUD operations
- `knowledge.py` - Document management and RAG
- `integrations.py` - Third-party integrations
- `settings.py` - Configuration management
- `voice.py` - Voice synthesis and audio

**Services** (`src/backend/services/`)
- `llm_council.py` - Multi-model LLM consensus system
- `task_router.py` - Query classification and routing
- `document_processor.py` - Multimodal document handling
- `livekit.py` - Real-time video/voice support
- `midscene.py` - Visual automation (Midscene.js integration)

**Database**
- **Type**: SQLite3 (conversations.db)
- **Location**: `src/web/database.py` (ConversationDB class)
- **Tables**:
  - `conversations` - Conversation metadata
  - `messages` - Chat messages
  - `users` - User profiles
  - `sessions` - User sessions
  - `user_settings` - User preferences
  - `tags` - Message tags
  - `rag_sources` - Document sources
  - `rag_chunks` - Document chunks

## Features

### ✅ Implemented
- [x] Multi-model LLM support (OpenAI, Anthropic, Google, OpenRouter, Ollama)
- [x] Local TTS (Supertonic ONNX) + Cloud TTS (ElevenLabs)
- [x] Conversation management with SQLite persistence
- [x] Document RAG (Retrieval-Augmented Generation)
- [x] OAuth integrations (Asana, Trello, Microsoft, Google, Notion)
- [x] Session-based authentication
- [x] CORS support for local development
- [x] Health check and status endpoints
- [x] Comprehensive error handling

### ⏳ In Development
- [ ] Real-time WebSocket support (partial)
- [ ] Voice cloning (partial implementation)
- [ ] LiveKit video/voice (token generation ready)
- [ ] Midscene visual automation (service partial)
- [ ] Advanced document processing (extracting tables from PDFs)

### 📋 Planned
- [ ] Fine-tuning models with user data
- [ ] Advanced analytics and insights
- [ ] Team collaboration features
- [ ] Custom model training

## Troubleshooting

### Port Already in Use

If port 5000 is already in use, you can change it:

```bash
set FLASK_PORT=5001
python src/web/app_new.py
```

Or in .env:
```
PORT=5001
```

### Missing Dependencies

If you get import errors, reinstall dependencies:

```bash
pip install --upgrade -r requirements.txt
```

### Database Issues

If you get database errors, reset the database:

```bash
rm conversations.db
python -c "from src.web.database import ConversationDB; db = ConversationDB()"
```

### CORS Issues

Update `CORS_ALLOWED_ORIGINS` in `.env` to include your frontend URL:

```
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3002,http://your-domain.com
```

### Import Errors with Modular Backend

If blueprint imports fail, check that `src/backend/__init__.py` properly exports all components:

```bash
python -c "from src.backend.routes import chat_bp, conversations_bp"
```

## Development Tips

### Enable Debug Mode

In `.env`:
```
FLASK_DEBUG=1
```

Then start the app for auto-reloading on code changes.

### View Database Schema

```bash
sqlite3 conversations.db ".schema"
```

### Test API Endpoints

```bash
# Health check
curl http://localhost:5000/health

# List conversations
curl http://localhost:5000/api/conversations/

# Create conversation
curl -X POST http://localhost:5000/api/conversations/ \
  -H "Content-Type: application/json" \
  -d '{"title": "Test", "system_prompt": ""}'
```

## Next Steps

1. **Fill in API Keys**: Update `.env` with your OpenAI, ElevenLabs, and OAuth credentials
2. **Test API**: Verify endpoints work with sample requests
3. **Frontend Setup**: Navigate to `src/web/client/` and run `npm install && npm run dev`
4. **Optional**: Set up Docker for containerized deployment

## Support

For issues or questions:
1. Check the SYSTEM_AUDIT_REPORT.md for detailed system information
2. Review error logs in the Flask console output
3. Verify all environment variables are set in `.env`
4. Check database connectivity with `sqlite3 conversations.db ".tables"`

---

**Last Updated**: 2025-12-10
**Status**: 🟢 Production Ready (with optional features in development)
