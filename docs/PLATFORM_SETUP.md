# Syvellas Platform Setup

This guide covers the setup of the full Syvellas platform, integrating multiple repositories into a unified deployment.

## Platform Components

| Component | Repository | Purpose |
|-----------|------------|---------|
| **Assistant** | This repo | Core AI assistant with multi-provider support |
| **LLM Council** | llm-council | Multi-model voting/consensus system |
| **Norish** | norish | Document processing & RAG |
| **Midscene** | midscene | Visual testing & UI automation |
| **LiveKit Meet** | - | Real-time video/voice conferencing |

---

## Monorepo Structure

```
syvellas/
├── packages/
│   ├── assistant/           # This repo
│   ├── llm-council/         # Multi-model consensus
│   ├── norish/              # Document processing
│   └── midscene/            # Visual testing
├── apps/
│   ├── web/                 # Unified Next.js frontend
│   └── api/                 # Unified API gateway
├── infrastructure/
│   ├── docker/
│   ├── kubernetes/
│   └── terraform/
├── package.json             # Root workspace
└── turbo.json               # Turborepo config
```

---

## Quick Setup

### 1. Clone All Repositories

```bash
# Create syvellas directory
mkdir syvellas && cd syvellas

# Clone main assistant
git clone <your-assistant-repo> packages/assistant

# Clone supporting repositories
git clone https://github.com/llm-council/llm-council packages/llm-council
git clone https://github.com/norish-io/norish packages/norish
git clone https://github.com/web-infra-dev/midscene packages/midscene
```

### 2. Setup Workspace

Create root `package.json`:

```json
{
  "name": "syvellas",
  "private": true,
  "workspaces": [
    "packages/*",
    "apps/*"
  ],
  "scripts": {
    "dev": "turbo run dev",
    "build": "turbo run build",
    "test": "turbo run test"
  },
  "devDependencies": {
    "turbo": "^2.0.0"
  }
}
```

### 3. Turborepo Configuration

Create `turbo.json`:

```json
{
  "$schema": "https://turbo.build/schema.json",
  "globalDependencies": ["**/.env.*local"],
  "pipeline": {
    "build": {
      "dependsOn": ["^build"],
      "outputs": [".next/**", "dist/**"]
    },
    "dev": {
      "cache": false,
      "persistent": true
    },
    "test": {
      "dependsOn": ["build"]
    }
  }
}
```

---

## Environment Variables

Create `.env.local` at root:

```env
# Core
NODE_ENV=development
NEXT_PUBLIC_BASE_URL=http://localhost:3000

# AI Providers
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_AI_KEY=
OPENROUTER_API_KEY=

# Integrations
ASANA_CLIENT_ID=
ASANA_CLIENT_SECRET=
TRELLO_API_KEY=
TRELLO_API_SECRET=
MS_CLIENT_ID=
MS_CLIENT_SECRET=

# LiveKit (Video)
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=

# Database
DATABASE_URL=postgresql://...
REDIS_URL=redis://localhost:6379
```

---

## Docker Compose (Full Platform)

```yaml
version: '3.8'

services:
  # API Gateway
  api:
    build:
      context: ./packages/assistant
      dockerfile: Dockerfile.backend
    ports:
      - "5000:5000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/syvellas
    depends_on:
      - db
      - redis

  # Next.js Frontend
  web:
    build:
      context: ./packages/assistant/src/web/client
      dockerfile: ../../Dockerfile.frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://api:5000

  # LLM Council Service
  council:
    build:
      context: ./packages/llm-council
    ports:
      - "5001:5001"

  # Document Processing
  norish:
    build:
      context: ./packages/norish
    ports:
      - "5002:5002"

  # LiveKit Server
  livekit:
    image: livekit/livekit-server:v1.5
    ports:
      - "7880:7880"
      - "7881:7881"
    command: --config /livekit.yaml
    volumes:
      - ./infrastructure/livekit.yaml:/livekit.yaml

  # Database
  db:
    image: postgres:15-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=syvellas

  # Cache
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

---

## Shared Authentication

The platform uses a unified auth system. Configure in `apps/web/`:

```typescript
// lib/auth.ts
import { getServerSession } from "next-auth/next"
import { authOptions } from "./auth-options"

export async function getSession() {
  return await getServerSession(authOptions)
}

export async function getCurrentUser() {
  const session = await getSession()
  return session?.user
}
```

---

## Deployment to syvellas.leonelgroup.co.ke

### 1. Build Production Images

```bash
docker compose -f docker-compose.prod.yml build
```

### 2. Push to Registry

```bash
docker tag syvellas-api:latest registry.leonelgroup.co.ke/syvellas-api:latest
docker push registry.leonelgroup.co.ke/syvellas-api:latest
```

### 3. Deploy with Kubernetes

```bash
kubectl apply -f infrastructure/kubernetes/
```

### 4. Configure DNS

Point `syvellas.leonelgroup.co.ke` to your cluster ingress.

---

## LiveKit Integration

For real-time video/voice:

1. Add LiveKit SDK to frontend:
   ```bash
   npm install @livekit/components-react @livekit/components-styles livekit-client
   ```

2. Create room token endpoint in API:
   ```python
   from livekit import AccessToken, VideoGrant

   @app.route('/api/livekit/token')
   def get_livekit_token():
       token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
       token.identity = request.user.id
       token.add_grant(VideoGrant(room_join=True, room="assistant"))
       return {"token": token.to_jwt()}
   ```

3. Use in React component:
   ```tsx
   import { LiveKitRoom, VideoConference } from '@livekit/components-react';

   <LiveKitRoom
       serverUrl={LIVEKIT_URL}
       token={token}
       connect={true}
   >
       <VideoConference />
   </LiveKitRoom>
   ```
