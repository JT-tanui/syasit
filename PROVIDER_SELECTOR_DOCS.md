# Provider Selector Integration Documentation

## Overview

The Provider Selector component provides a unified interface for users to select and configure LLM and TTS providers. It supports multiple providers including local (Ollama, Supertonic) and cloud-based (OpenAI, Anthropic, Google Gemini, OpenRouter, ElevenLabs) services.

## Architecture

### Frontend Components

**File:** `frontend/src/components/ProviderSelector.tsx`

The `ProviderSelector` component is a React component that manages provider selection and configuration. It provides:

- **Provider Selection Grid**: Visual selection of available providers
- **Model Selection**: Dynamic loading and selection of models for each provider
- **API Key Management**: Secure storage of provider API keys
- **Settings Persistence**: Saves selected provider and model preferences per profile

#### Supported Providers

**LLM Providers:**
- `ollama` - Local LLM (Ollama)
- `openai` - OpenAI GPT models
- `anthropic` - Anthropic Claude models
- `gemini` - Google Gemini models
- `openrouter` - OpenRouter (multi-model API)

**TTS Providers:**
- `supertonic` - Local TTS (Supertonic)
- `elevenlabs` - ElevenLabs cloud TTS
- `browser` - Browser built-in TTS

### Backend API Endpoints

All endpoints use the header `X-Profile-ID` to identify the user profile.

#### 1. Provider Settings

**Get LLM Provider Settings**
```
GET /api/settings/llm-provider
Headers: X-Profile-ID: <profile_id>

Response:
{
  "provider": "ollama",
  "model": "llama2"
}
```

**Update LLM Provider Settings**
```
PATCH /api/settings/llm-provider
Headers: X-Profile-ID: <profile_id>
Body: {
  "provider": "openai",
  "model": "gpt-4"
}

Response:
{
  "provider": "openai",
  "model": "gpt-4"
}
```

**Get TTS Provider Settings**
```
GET /api/settings/tts-provider
Headers: X-Profile-ID: <profile_id>

Response:
{
  "provider": "supertonic",
  "voice": "default"
}
```

**Update TTS Provider Settings**
```
PATCH /api/settings/tts-provider
Headers: X-Profile-ID: <profile_id>
Body: {
  "provider": "elevenlabs",
  "voice": "Rachel"
}

Response:
{
  "provider": "elevenlabs",
  "voice": "Rachel"
}
```

#### 2. Models Endpoint

**Get Models for Provider (Dynamic)**
```
GET /api/settings/models?provider=<provider_id>
Headers: X-Profile-ID: <profile_id>

Response:
{
  "models": [
    {
      "id": "gpt-4",
      "name": "GPT-4",
      "created": 1687882411,
      "owned_by": "openai-dev"
    },
    ...
  ]
}
```

This endpoint routes to the appropriate provider-specific endpoint:

**Get Ollama Models**
```
GET /api/settings/models/ollama
Headers: X-Profile-ID: <profile_id>, X-Ollama-URL: http://localhost:11434

Response:
{
  "models": [
    {
      "id": "llama2",
      "name": "llama2",
      "size": 3826087936,
      "modified_at": "2024-01-15T10:30:00Z"
    },
    ...
  ]
}
```

**Get OpenAI Models**
```
GET /api/settings/models/openai
Headers: X-Profile-ID: <profile_id>, X-API-Key: sk-...

Response:
{
  "models": [
    {
      "id": "gpt-4",
      "name": "gpt-4",
      "created": 1687882411,
      "owned_by": "openai-dev"
    },
    ...
  ]
}
```

**Get Anthropic Models**
```
GET /api/settings/models/anthropic
Headers: X-Profile-ID: <profile_id>, X-API-Key: sk-ant-...

Response:
{
  "models": [
    {
      "id": "claude-3-opus-20240229",
      "name": "claude-3-opus-20240229",
      "created_at": "2024-02-29T00:00:00Z",
      "input_tokens": 200000,
      "output_tokens": 4096
    },
    ...
  ]
}
```

**Get Google Gemini Models**
```
GET /api/settings/models/gemini
Headers: X-Profile-ID: <profile_id>, X-API-Key: AIzaSy...

Response:
{
  "models": [
    {
      "id": "gemini-pro",
      "name": "Gemini Pro",
      "description": "...",
      "version": "001"
    },
    ...
  ]
}
```

**Get OpenRouter Models**
```
GET /api/settings/models/openrouter
Headers: X-Profile-ID: <profile_id>, X-API-Key: sk-or-...

Response:
{
  "models": [
    {
      "id": "openai/gpt-4",
      "name": "OpenAI GPT-4",
      "description": "...",
      "context_length": 8000,
      "pricing": {...}
    },
    ...
  ]
}
```

#### 3. API Key Management

**Check API Key Status**
```
GET /api/settings/api-key/<provider_id>/status
Headers: X-Profile-ID: <profile_id>

Response:
{
  "hasKey": true
}
```

**Save API Key**
```
POST /api/settings/api-key/<provider_id>
Headers: X-Profile-ID: <profile_id>
Body: {
  "apiKey": "sk-..."
}

Response:
{
  "success": true
}
```

**Delete API Key**
```
DELETE /api/settings/api-key/<provider_id>
Headers: X-Profile-ID: <profile_id>

Response:
{
  "success": true
}
```

## Database Schema

### api_keys Table
```sql
CREATE TABLE api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    provider_id TEXT NOT NULL,
    api_key TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(profile_id, provider_id)
)
```

## Usage in Settings Page

The ProviderSelector is used in the Settings page (`frontend/src/app/settings/page.tsx`):

```tsx
import ProviderSelector from '../../components/ProviderSelector';

export default function Settings() {
  return (
    <div>
      <h2>AI Provider</h2>
      <ProviderSelector type="llm" profileId={currentProfile.id} />
      
      <h2>Voice Provider</h2>
      <ProviderSelector type="tts" profileId={currentProfile.id} />
    </div>
  );
}
```

## API Key Storage

API keys are:
1. Encrypted in the database (handled by `database.py`)
2. Never transmitted in responses
3. Only checked for existence via the `/status` endpoint
4. Stored per profile for multi-user support

## Error Handling

The frontend handles errors gracefully:
- If a provider's API key is not set, a password input appears
- If models cannot be loaded, an error message is displayed
- The component defaults to local providers (Ollama, Supertonic) that don't require API keys

## Adding a New Provider

To add a new provider:

1. **Add to ProviderSelector** (`frontend/src/components/ProviderSelector.tsx`):
   ```tsx
   const LLM_PROVIDERS = [
     // ... existing providers
     { id: 'newprovider', name: 'New Provider', requiresApiKey: true },
   ];
   ```

2. **Add API Key methods** (if not already present):
   - The database already supports generic API key storage via `save_api_key()` and `get_api_key()`

3. **Add Models Endpoint** (`backend/routes/settings.py`):
   ```python
   @settings_bp.route('/models/newprovider', methods=['GET'])
   def get_newprovider_models():
       # ... implementation
   ```

4. **Update the routing** in the `/api/settings/models` endpoint:
   ```python
   elif provider == 'newprovider':
       return get_newprovider_models()
   ```

## Testing

Use the included test script:
```bash
python test_provider_endpoints.py
```

This will test:
- Provider settings endpoints
- Model fetching for each provider
- API key status checks

## Security Considerations

1. **API Key Encryption**: All API keys should be encrypted at rest (implement in `database.py` if not already done)
2. **CORS**: API keys should never be sent to the frontend; use header-based auth only
3. **Rate Limiting**: Consider implementing rate limiting for model fetching endpoints
4. **Profile Access Control**: The `ensure_profile_access()` function validates that users can only access their own profiles
