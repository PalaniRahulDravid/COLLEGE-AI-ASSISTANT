# College AI Assistant

An enterprise-grade RAG assistant that answers questions **exclusively** from your
college's uploaded documents. Grounded, cited, hallucination-free.

> **Phase 1 (this repo):** production-ready architecture, UI, routing, backend
> foundation, and placeholder APIs. **Phase 2:** wire up Gemini + Sentence
> Transformers + ChromaDB.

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
│   │   │   ├── loaders/              # DOCX / XLSX / PDF ingestion   (phase 2)
│   │   │   ├── embeddings/           # Sentence-transformers wrapper (phase 2)
│   │   │   ├── vectordb/             # ChromaDB persistence          (phase 2)
│   │   │   ├── rag/                  # Retrieval + generation        (phase 2)
│   │   │   └── prompts/              # System templates              (phase 2)
│   │   ├── models/  schemas/  utils/  middleware/
│   │   └── main.py                   # FastAPI entrypoint
│   ├── requirements.txt
│   └── .env.example
│
├── .env.example                      # Frontend env
└── README.md
```

## Installation

### Frontend

```bash
bun install          # or: npm install / pnpm install
cp .env.example .env
bun dev              # http://localhost:8080
```

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
# Docs: http://localhost:8000/docs
```

## API surface (phase 1 — placeholder JSON)

| Method | Path         | Purpose                          |
| ------ | ------------ | -------------------------------- |
| GET    | `/health`    | Liveness probe                   |
| GET    | `/dashboard` | Aggregate stats                  |
| GET    | `/documents` | List indexed documents           |
| POST   | `/upload`    | Upload a document (multipart)    |
| POST   | `/chat`      | Ask a question (placeholder)     |
| GET    | `/settings`  | Read current backend config      |

## Roadmap

- **Phase 2 — AI integration:** Gemini 1.5 Flash, MiniLM embeddings, ChromaDB persistence, DOCX/XLSX/PDF loaders, streaming responses with inline citations.
- **Phase 3 — Multi-tenancy:** workspace isolation, per-department corpora, RBAC.
- **Phase 4 — Faculty co-pilot:** syllabus/quiz/rubric generation grounded in institutional style.

---

Built with intent. No AI slop, no purple gradients — a foundation you can ship on.
