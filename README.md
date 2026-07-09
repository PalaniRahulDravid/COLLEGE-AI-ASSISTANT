# KIET AI Assistant

An enterprise-grade RAG assistant that answers questions **exclusively** from your
college's uploaded documents. Grounded, cited, hallucination-free.

Built with FastAPI · Gemini · ChromaDB · MongoDB · React 19 · TanStack Router.

---

## Architecture

```
┌──────────────────────────────┐          ┌────────────────────────────────┐
│  React 19 + Vite + TanStack  │  HTTP →  │   FastAPI (Python 3.11)        │
│  Tailwind v4 · Lucide Icons  │  ← JSON  │   Uvicorn · Pydantic v2        │
└──────────────┬───────────────┘          └──────────────┬─────────────────┘
               │                                          │
               ▼                                          ▼
      Dashboard · Chat · KB              Loaders → Chunker → Embeddings
      Documents · Analytics                     ↓
      Settings · Landing                   ChromaDB (vector store)
                                                 ↓
                                           Retriever → Gemini → Answer + Cites
```

## Folder structure

```
.
├── src/                              # Frontend
│   ├── routes/                       # File-based routes (TanStack)
│   │   ├── __root.tsx
│   │   ├── index.tsx                 # Landing
│   │   ├── _shell.tsx                # Sidebar + Topbar layout
│   │   └── _shell.{dashboard,chat,knowledge,documents,analytics,settings}.tsx
│   ├── components/
│   │   ├── layout/ (Sidebar, Topbar)
│   │   └── ui/ (shadcn primitives)
│   ├── contexts/ (ThemeContext)
│   ├── services/ (api.ts — axios/fetch layer)
│   ├── hooks/
│   ├── lib/
│   └── styles.css                    # Tailwind v4 design tokens
│
├── backend/                          # FastAPI
│   ├── app/
│   │   ├── api/                      # Route handlers (health, dashboard, chat, …)
│   │   ├── core/config.py            # Settings via pydantic-settings
│   │   ├── services/
│   │   │   ├── loaders/              # DOCX / XLSX / PDF ingestion
│   │   │   ├── embeddings/           # Sentence-transformers wrapper
│   │   │   ├── vectordb/             # ChromaDB persistence
│   │   │   ├── rag/                  # Retrieval + generation pipeline
│   │   │   └── prompts/              # System prompt templates
│   │   ├── models/  schemas/  utils/  middleware/
│   │   └── main.py                   # FastAPI entrypoint
│   ├── requirements.txt
│   └── .env.example                  # ← Copy this to .env and fill your values
│
├── .env.example                      # Frontend env (VITE_API_BASE_URL)
└── README.md
```

## Environment Variables

> **Security notice:** Never commit `.env` files. They are listed in `.gitignore`.
> Only `.env.example` files (with placeholder values) are tracked by git.

### Backend

```bash
cd backend
cp .env.example .env
# Open .env and fill in your real values (see comments inside the file)
```

Key variables:

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Your Google AI Studio API key |
| `MONGODB_URI` | MongoDB Atlas connection string |
| `JWT_SECRET` | Random 64-char secret — generate with `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `SUPER_ADMIN_EMAIL` | Bootstrap admin account email |
| `SUPER_ADMIN_PASSWORD` | Bootstrap admin account password |
| `GEMINI_MODEL` | Model name (default: `gemini-2.5-flash`) |
| `EMBEDDING_MODEL` | Embedding model (default: `sentence-transformers/all-MiniLM-L6-v2`) |

See [`backend/.env.example`](backend/.env.example) for the full variable list with descriptions.

### Frontend

```bash
cp .env.example .env    # only needed if overriding the API base URL
```

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend API base URL |

---

## Installation

### Frontend

```bash
npm install
cp .env.example .env
npm run dev             # http://localhost:8080
```

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env     # fill in your real values
uvicorn app.main:app --reload --port 8000
# Docs: http://localhost:8000/docs
```

## API surface

| Method | Path         | Purpose                          |
| ------ | ------------ | -------------------------------- |
| GET    | `/health`    | Liveness probe                   |
| GET    | `/dashboard` | Aggregate stats                  |
| GET    | `/documents` | List indexed documents           |
| POST   | `/upload`    | Upload a document (multipart)    |
| POST   | `/chat`      | Ask a grounded question          |
| GET    | `/settings`  | Read current backend config      |

---

Built with intent. Grounded responses — every citation traceable to source.
