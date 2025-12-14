# External Services Integration Guide

This document describes how to connect and use the external services integrated with the Assistant backend.

## Overview

The Assistant backend includes bridges to four external services:

1. **CloudMeet** - Meeting scheduler (Cloudflare-based)
2. **LLM-Council** - Multi-model consensus system
3. **Midscene** - Visual automation for web/mobile
4. **Norish** - Next.js application

## Architecture

External services are managed by the `ExternalServicesManager` class in `backend/external_services.py`. Each service has its own bridge class that handles communication.

## Configuration

### Enable External Services

Edit `.env` file in the root directory:

```env
# CloudMeet - Meeting scheduler
ENABLE_CLOUDMEET=true
CLOUDMEET_URL=http://localhost:8787

# LLM-Council - Multi-model consensus system
ENABLE_LLM-COUNCIL=true
LLM_COUNCIL_URL=http://localhost:8000

# Midscene - Visual automation
ENABLE_MIDSCENE=true
MIDSCENE_URL=http://localhost:3000

# Norish - Next.js application
ENABLE_NORISH=true
NORISH_URL=http://localhost:3001
```

## Service Details

### 1. CloudMeet

**Purpose:** Self-hosted meeting scheduler (alternative to Calendly)

**Features:**
- Schedule meetings with Google Calendar/Outlook integration
- Automatic Google Meet/Teams link creation
- Email notifications
- Availability checking

**Setup:**
1. Navigate to `CloudMeet/` directory
2. Follow CloudMeet's deployment guide
3. Deploy to Cloudflare Workers or run locally
4. Set `CLOUDMEET_URL` in `.env`

**API Usage:**
```python
from backend.external_services import ExternalServicesManager

manager = ExternalServicesManager()

# Schedule a meeting
result = manager.cloudmeet.schedule_meeting(
    title="Team Sync",
    duration_minutes=30,
    attendees=["user@example.com"],
    description="Weekly team sync"
)

# Check availability
availability = manager.cloudmeet.get_availability("user123")
```

### 2. LLM-Council

**Purpose:** Multi-model consensus system for better LLM responses

**How it works:**
1. **Stage 1:** Query multiple LLMs (GPT-4, Claude, Gemini, etc.)
2. **Stage 2:** Each model reviews others' responses and ranks them
3. **Stage 3:** Chairman model synthesizes final answer

**Setup:**
1. Navigate to `llm-council/` directory
2. Install dependencies: `uv sync` (backend), `npm install` (frontend)
3. Configure OpenRouter API key
4. Run backend: `uv run python -m backend.main`
5. Run frontend: `npm run dev`
6. Set `LLM_COUNCIL_URL` in `.env`

**Note:** The Assistant backend already has a built-in `LLMCouncil` service in `backend/services/llm_council.py`. You can use either:
- **Built-in service**: Integrated directly, no external process needed
- **External app**: Run llm-council as separate service for advanced features

**API Usage:**
```python
from backend.external_services import ExternalServicesManager

manager = ExternalServicesManager()

# Query the council
response = manager.llm_council.query_council(
    prompt="What are the best practices for API design?",
    council_models=["gpt-4", "claude-3-opus", "gemini-pro"],
    chairman_model="gpt-4"
)

# Response includes:
# - final_answer: Chairman's synthesis
# - council_responses: Individual model responses
# - rankings: Cross-review results
```

### 3. Midscene

**Purpose:** Visual-driven AI operator for web/Android/iOS automation

**Features:**
- Natural language task automation
- Visual UI understanding
- Puppeteer/Playwright integration
- Screenshot capture
- Mobile app automation (Android/iOS)

**Setup:**
1. Navigate to `midscene/` directory
2. Install: `npm install`
3. Build: `npm run build`
4. Start server (if needed): `npm start`
5. Set `MIDSCENE_URL` in `.env`

**API Usage:**
```python
from backend.external_services import ExternalServicesManager

manager = ExternalServicesManager()

# Automate a web task
result = manager.midscene.automate_task(
    instruction="Go to google.com and search for 'AI news'",
    platform="web",
    target_url="https://google.com"
)

# Capture screenshot
screenshot = manager.midscene.capture_screenshot(platform="web")
```

### 4. Norish

**Purpose:** Next.js application (purpose to be determined)

**Setup:**
1. Navigate to `norish/` directory
2. Install: `pnpm install`
3. Build: `pnpm build`
4. Run: `pnpm start`
5. Set `NORISH_URL` in `.env`

**Note:** Review Norish documentation to understand its purpose and integration requirements.

## API Endpoints

### Check External Services Status

```bash
# Get all services status
curl http://localhost:5000/api/external-services

# Get specific service status
curl http://localhost:5000/api/external-services/cloudmeet/status
curl http://localhost:5000/api/external-services/llm-council/status
curl http://localhost:5000/api/external-services/midscene/status
curl http://localhost:5000/api/external-services/norish/status
```

### Health Check (includes external services)

```bash
curl http://localhost:5000/health
```

Response includes:
```json
{
  "status": "healthy",
  "services": {
    "llm_council": "running",
    "task_router": "running",
    ...
  },
  "external_services": {
    "cloudmeet": {
      "name": "cloudmeet",
      "enabled": true,
      "url": "http://localhost:8787",
      "available": true
    },
    ...
  }
}
```

## Development Workflow

### Running All Services

**Backend:**
```bash
cd J:\Assistant
python backend/app.py
```

**Frontend:**
```bash
cd frontend
npm install  # First time only
npm run dev
```

**CloudMeet (optional):**
```bash
cd CloudMeet
wrangler dev  # Cloudflare Workers development
```

**LLM-Council (optional):**
```bash
cd llm-council

# Backend
cd backend
uv sync
uv run python -m backend.main

# Frontend
cd frontend
npm install
npm run dev
```

**Midscene (optional):**
```bash
cd midscene
npm install
npm start
```

**Norish (optional):**
```bash
cd norish
pnpm install
pnpm dev
```

## Service Discovery

The `ExternalServicesManager` automatically checks service availability on startup. Services are marked as:

- **enabled**: Set to `true` in `.env`
- **available**: Service is running and responding to health checks
- **unavailable**: Service is not reachable

You can check which services are available programmatically:

```python
manager = ExternalServicesManager()
available = manager.get_available_services()
print(f"Available services: {available}")
```

## Integration vs. Standalone

### Integrated Services
- **Integration Manager**: OAuth integrations (Asana, Trello, Notion, etc.) - Built into backend
- **LLM Council**: Available as both built-in service and external app
- **Task Router**: Built-in service
- **Document Processor**: Built-in service

### External Services (Optional)
- **CloudMeet**: Standalone Cloudflare app (separate deployment)
- **LLM-Council**: Can run as external app for advanced features
- **Midscene**: Library/service for automation tasks
- **Norish**: Separate Next.js application

## Troubleshooting

### Service Not Available

1. Check if service is enabled in `.env`:
   ```env
   ENABLE_CLOUDMEET=true
   ```

2. Check if service URL is correct:
   ```env
   CLOUDMEET_URL=http://localhost:8787
   ```

3. Check if service is running:
   ```bash
   # For CloudMeet
   curl http://localhost:8787/health
   
   # For LLM-Council
   curl http://localhost:8000/health
   ```

4. Check backend logs:
   ```bash
   # Look for initialization messages
   ✓ cloudmeet is available at http://localhost:8787
   ✗ midscene is not available (enabled: false)
   ```

### CORS Issues

If external services need to be accessed from the frontend, ensure CORS is configured:

```python
# In external service
from flask_cors import CORS

CORS(app, origins=["http://localhost:3002"])
```

### Timeouts

External service calls have timeouts:
- Health checks: 5 seconds
- API calls: 10-120 seconds (depending on operation)

Adjust timeouts in `backend/external_services.py` if needed.

## Best Practices

1. **Development**: Run services locally for development
2. **Production**: Deploy CloudMeet to Cloudflare, others as needed
3. **Fallbacks**: Built-in services (LLMCouncil) work even if external services are down
4. **Monitoring**: Check `/health` endpoint regularly
5. **Logging**: External service errors are logged but don't crash the backend

## Next Steps

1. Review each external service's README for detailed setup
2. Decide which services to enable for your use case
3. Configure OAuth credentials for integrations
4. Test service connectivity using health endpoints
5. Implement custom integrations as needed

## Support

- CloudMeet: See `CloudMeet/README.md`
- LLM-Council: See `llm-council/README.md`
- Midscene: See `midscene/README.md`
- Norish: See `norish/README.md`
