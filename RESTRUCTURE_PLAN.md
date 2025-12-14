# Project Restructure Plan

## New Structure

```
J:\Assistant/
├── backend/                          # Backend API (Flask)
│   ├── __init__.py
│   ├── app.py                        # Main Flask app
│   ├── config.py                     # Configuration
│   ├── database.py                   # Database models
│   ├── requirements.txt              # Backend dependencies
│   ├── routes/                       # API routes
│   │   ├── __init__.py
│   │   ├── chat.py
│   │   ├── conversations.py
│   │   ├── integrations.py
│   │   ├── knowledge.py
│   │   ├── settings.py
│   │   └── voice.py
│   ├── services/                     # Business logic
│   │   ├── __init__.py
│   │   ├── llm_council.py
│   │   ├── document_processor.py
│   │   ├── livekit.py
│   │   ├── midscene.py
│   │   └── task_router.py
│   ├── providers/                    # External providers
│   │   ├── __init__.py
│   │   └── tts/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── elevenlabs.py
│   │       └── supertonic.py
│   └── core/                         # Core assistant logic
│       ├── __init__.py
│       ├── pipeline.py
│       ├── llm.py
│       ├── tts_supertonic.py
│       └── integrations/
│           ├── __init__.py
│           ├── manager.py
│           ├── base.py
│           ├── asana.py
│           ├── trello.py
│           ├── microsoft_graph.py
│           ├── google_drive.py
│           ├── google_keep.py
│           ├── notion.py
│           └── dummy.py
│
├── frontend/                         # Frontend (Next.js)
│   ├── package.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── postcss.config.mjs
│   ├── eslint.config.mjs
│   ├── public/
│   └── src/
│       ├── app/
│       ├── components/
│       └── lib/
│
├── scripts/                          # Utility scripts
│   ├── run_assistant.py
│   ├── migrate_user_ownership.py
│   └── setup_environment.py
│
├── tests/                            # All tests
│   ├── __init__.py
│   ├── test_integration.py
│   ├── test_components.py
│   └── test_*.py
│
├── docs/                             # Documentation
│   ├── QUICK_START.md
│   ├── SYSTEM_REMEDIATION_SUMMARY.md
│   ├── FEATURE_ROADMAP.md
│   └── VOICE_CLONING.md
│
├── config/                           # Configuration files
│   └── (existing config files)
│
├── data/                             # Data storage
│   ├── conversations.db
│   └── uploads/
│
├── docker/                           # Docker files
│   ├── docker-compose.yml
│   ├── docker-compose.prod.yml
│   ├── docker-compose.leonel.yml
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
│
├── .env                              # Environment variables
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt                  # Root requirements (for development)
```

## Migration Steps

1. Create new directory structure
2. Move backend files (src/web + src/backend → backend/)
3. Move frontend files (src/web/client → frontend/)
4. Move core assistant logic (src/assistant → backend/core/)
5. Move utility scripts to scripts/
6. Move Docker files to docker/
7. Move documentation to docs/
8. Move database and uploads to data/
9. Update all imports in moved files
10. Test the restructured application
