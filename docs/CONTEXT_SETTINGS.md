# Context Settings Feature

## Overview
The Context Settings feature allows users to configure cross-conversation context and personality learning in the AI assistant.

## Location
- **Frontend UI**: Settings page → AI & Models section
- **Component**: `src/web/client/src/components/ContextSettings.tsx`
- **Backend API**: `/api/settings/context/*` endpoints in `backend/routes/settings.py`

## Features

### 1. Cross-Context Learning Toggle
- Enable/disable personality learning from past conversations
- When enabled, AI loads messages from previous conversations to build long-term understanding
- Settings persist to localStorage per profile

### 2. Message Limit Slider
- Configurable range: 5-20 messages
- Controls how many messages are loaded from past conversations
- Higher values = more context but more token usage
- Default: 10 messages

### 3. Context Memory Statistics
- **Conversations in Memory**: Number of conversations marked for context learning
- **Messages Available**: Total messages available for cross-context
- Real-time display updates after reset

### 4. Reset Personality Learning
- Clears all learned personality traits
- Sets `use_as_context=0` on all conversations
- Does NOT delete conversation history
- Requires confirmation before execution
- Shows success/error feedback

## Technical Implementation

### Frontend
```typescript
// Settings saved to localStorage
localStorage.setItem('syvellas_context_config_{profileId}', JSON.stringify({
    crossContextLimit: 10,
    enableCrossContext: true
}));

// Loaded via hook in main page
const contextSettings = useContextSettings(currentProfile?.id);
```

### Backend Flow
1. **Chat Request**: 
   - Frontend sends `use_cross_context` and `cross_context_limit` params
   - Backend loads messages via `get_all_context_messages(limit=cross_context_limit)`
   
2. **Context Building**:
   ```python
   # Current conversation: Last 10 messages
   # Cross-context: Up to cross_context_limit messages from other conversations
   context_parts = [
       "# Long-term personality & context from previous conversations:",
       ...cross_messages,
       "# Current conversation:",
       ...current_messages
   ]
   ```

3. **Context Reset**:
   ```sql
   UPDATE conversations 
   SET use_as_context = 0 
   WHERE profile_id = ?
   ```

### API Endpoints

#### GET `/api/settings/context/stats`
Returns context memory statistics for current profile.

**Response:**
```json
{
    "conversation_count": 5,
    "message_count": 42
}
```

#### POST `/api/settings/context/reset`
Resets personality learning by clearing context flags.

**Response:**
```json
{
    "success": true,
    "reset_count": 5,
    "message": "Reset 5 conversations from context memory"
}
```

## User Workflow

1. Navigate to **Settings** → **AI & Models**
2. Scroll to **Cross-Context Learning** section
3. Configure:
   - Toggle "Enable Long-Term Personality Learning"
   - Adjust "Cross-Context Message Limit" slider
4. View statistics in **Context Memory Status**
5. Click **Reset Context Memory** to clear learning (optional)

## Data Flow

```
User Sends Message
    ↓
Page.tsx (loads contextSettings via useContextSettings hook)
    ↓
useStreamingChat (adds cross_context_limit to payload)
    ↓
Backend /api/chat/stream
    ↓
get_all_context_messages(limit=cross_context_limit)
    ↓
Build context prompt with personality section
    ↓
LLM generates response with long-term context
```

## Storage

### LocalStorage
- Key: `syvellas_context_config_{profileId}`
- Schema:
  ```json
  {
      "crossContextLimit": 10,
      "enableCrossContext": true
  }
  ```

### Database
- Table: `conversations`
- Column: `use_as_context` (INTEGER, default 1)
- When `use_as_context=1`, conversation messages are included in cross-context

## Benefits

1. **Personalized Responses**: AI learns communication style over time
2. **Contextual Continuity**: References knowledge from past conversations
3. **User Control**: Full transparency and control over learning
4. **Token Optimization**: Configurable limit prevents excessive token usage
5. **Privacy**: Easy reset to clear all learned patterns

## Future Enhancements

- [ ] Context weighting (prioritize recent vs. relevant)
- [ ] Topic-based context filtering
- [ ] Export/import personality profiles
- [ ] Context quality scoring
- [ ] Auto-tune limit based on conversation complexity
