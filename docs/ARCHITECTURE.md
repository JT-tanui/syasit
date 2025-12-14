# Syvellas Platform Architecture

## System Overview

```mermaid
graph TB
    subgraph Frontend["🖥️ Frontend (Next.js :3000)"]
        UI[Main Chat UI]
        FT[FeatureToggles.tsx]
        CM[CouncilMode.tsx]
        SS[ServiceSettings.tsx]
        LK[LiveKitMeet.tsx]
    end

    subgraph Backend["⚙️ Backend (Flask :5001)"]
        subgraph Routes["API Routes"]
            CR["/api/chat"]
            SR["/api/settings/*"]
            COR["/api/council/*"]
            MR["/api/midscene/*"]
            DR["/api/documents/*"]
            LR["/api/livekit/*"]
        end
        
        subgraph Services["Service Layer"]
            LLC[llm_council.py]
            MS[midscene.py]
            DP[document_processor.py]
            LKS[livekit.py]
            TR[task_router.py]
        end
        
        subgraph Config["Configuration"]
            CFG[config.py]
            ENV[".env file"]
            UIC["UI Settings Override"]
        end
    end

    subgraph External["🌐 External Services"]
        OR[OpenRouter API]
        OL[Ollama Local]
        LKV[LiveKit Server]
        CF[Cloudflare Workers]
    end

    subgraph Repos["📦 Cloned Repositories"]
        LLM["llm-council/<br/>(karpathy)"]
        MID["midscene/<br/>(web-infra-dev)"]
        NOR["norish/<br/>(norish-recipes)"]
        CLM["CloudMeet/<br/>(dennisklappe)"]
        SUP["supertonic/<br/>(TTS Engine)"]
    end

    %% Frontend to Backend
    UI --> CR
    FT --> SR
    CM --> COR
    SS --> SR
    LK --> LR

    %% Routes to Services
    COR --> LLC
    MR --> MS
    DR --> DP
    LR --> LKS
    CR --> TR

    %% Services to External
    LLC --> OR
    TR --> OL
    LKS --> LKV
    MS -.-> CF

    %% Config flow
    ENV --> CFG
    UIC --> CFG
    CFG --> Services

    %% Repos provide patterns
    LLM -.->|"3-stage consensus logic"| LLC
    MID -.->|"visual automation patterns"| MS
    NOR -.->|"AI processing patterns"| DP
    CLM -.->|"video architecture ref"| LKS
    SUP -->|"actual TTS engine"| Backend

    classDef frontend fill:#3b82f6,stroke:#1d4ed8,color:#fff
    classDef backend fill:#8b5cf6,stroke:#6d28d9,color:#fff
    classDef external fill:#10b981,stroke:#059669,color:#fff
    classDef repos fill:#f59e0b,stroke:#d97706,color:#fff

    class UI,FT,CM,SS,LK frontend
    class CR,SR,COR,MR,DR,LR,LLC,MS,DP,LKS,TR,CFG backend
    class OR,OL,LKV,CF external
    class LLM,MID,NOR,CLM,SUP repos
```

---

## Data Flow

### 1. Council Mode Query
```
User types question
        ↓
CouncilMode.tsx → POST /api/council/query
        ↓
llm_council.py
        ↓
    ┌───────────────────────────────────────┐
    │ Stage 1: Query 4 models in parallel   │
    │   → OpenRouter API                    │
    │   → gpt-4o, gemini, claude, llama     │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │ Stage 2: Each model ranks others      │
    │   (anonymized as Response A, B, C, D) │
    └───────────────────────────────────────┘
        ↓
    ┌───────────────────────────────────────┐
    │ Stage 3: Chairman synthesizes         │
    │   → Final consensus response          │
    └───────────────────────────────────────┘
        ↓
Response shown in UI with all 3 stages visible
```

### 2. Configuration Priority
```
┌─────────────────────────────────────────┐
│ 1. UI Settings (ServiceSettings.tsx)    │ ← Highest priority
├─────────────────────────────────────────┤
│ 2. .env file                            │ ← Default fallback
├─────────────────────────────────────────┤
│ 3. Hardcoded defaults in config.py      │ ← Last resort
└─────────────────────────────────────────┘
```

---

## File Structure

```
j:\Assistant\
├── src/
│   ├── backend/
│   │   ├── main.py              ← Flask app entry
│   │   ├── config.py            ← All service configs
│   │   ├── routes/
│   │   │   ├── settings.py      ← /api/settings/*
│   │   │   ├── chat.py          ← /api/chat
│   │   │   └── ...
│   │   └── services/
│   │       ├── llm_council.py   ← Council logic
│   │       ├── midscene.py      ← Visual automation
│   │       ├── document_processor.py
│   │       └── livekit.py
│   │
│   └── web/client/src/components/
│       ├── FeatureToggles.tsx   ← Mode selection
│       ├── CouncilMode.tsx      ← Council UI
│       ├── ServiceSettings.tsx  ← Config UI
│       └── LiveKitMeet.tsx      ← Video calls
│
├── midscene/                    ← Cloned repo
├── llm-council/                 ← Cloned repo
├── norish/                      ← Cloned repo
├── CloudMeet/                   ← Cloned repo
├── supertonic/                  ← Cloned repo (TTS)
│
├── .env                         ← Your config (copy from .env.example)
└── .env.example                 ← Template with all vars
```

---

## API Endpoints Summary

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/council/query` | POST | Run full 3-stage council |
| `/api/council/quick` | POST | Quick council response only |
| `/api/council/models` | GET | List available council models |
| `/api/midscene/automate` | POST | Run visual automation task |
| `/api/midscene/scrape` | POST | Scrape data from URL |
| `/api/documents/process` | POST | Process uploaded document |
| `/api/settings/services` | GET | Check service availability |
| `/api/settings/service-config` | GET/POST | UI config overrides |
| `/api/livekit/token` | POST | Get LiveKit access token |

---

## Quick Start

```bash
# Terminal 1: Backend
cd j:\Assistant\src
python -m backend.main
# → Running on http://localhost:5001

# Terminal 2: Frontend
cd j:\Assistant\src\web\client
npm run dev
# → Running on http://localhost:3000
```
