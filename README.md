# KIET AI Assistant

A RAG-based AI assistant for colleges. Upload your documents — handbooks, syllabi, policy PDFs — and let students ask questions. Every answer is cited and grounded strictly in your uploaded files. No hallucinations.

Built with **FastAPI · Gemini 2.5 Flash · ChromaDB · MongoDB · React 19 · TanStack Router · Tailwind CSS v4**

---

## Project Overview

| Layer | Tech |
|---|---|
| Frontend | React 19, Vite 8, TanStack Router, Tailwind CSS v4, shadcn/ui |
| Backend | Python 3.11, FastAPI 0.115, Uvicorn 0.32, Pydantic v2 |
| LLM | Google Gemini 2.5 Flash (`google-generativeai 0.8.3`) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (runs locally) |
| Vector Store | ChromaDB 0.5.15 (persistent, local) |
| Database | MongoDB Atlas (users, chats, analytics) |
| Auth | JWT (PyJWT 2.9) + bcrypt, Role-based (SUPER_ADMIN / ADMIN / STUDENT) |
| Document Formats | DOCX, XLSX, XLSM, PDF |

**How it works:**
1. Admin uploads documents → chunked (1000 chars / 200 overlap) → embedded → stored in ChromaDB
2. User asks a question → top-5 chunks retrieved → grounded Gemini prompt → cited answer
3. If no relevant chunk is found (score < 0.25), Gemini is never called — safe fallback returned

---

## Installation & Setup

### Prerequisites

- Python 3.11+
- Node.js 18+ (or Bun)
- MongoDB Atlas account (free tier works)
- Google Gemini API key — get one free at https://aistudio.google.com/app/apikey

---

### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
copy .env.example .env        # Windows
cp .env.example .env          # macOS / Linux
```

Open `backend/.env` and fill in these required values:

```env
GEMINI_API_KEY=your_key_here
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/?appName=myapp
JWT_SECRET=generate_with_python_below
SUPER_ADMIN_NAME=Your Name
SUPER_ADMIN_EMAIL=admin@yourdomain.com
SUPER_ADMIN_PASSWORD=StrongPassword123!
```

Generate a JWT secret:
```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Start the backend:
```bash
uvicorn app.main:app --reload --port 8000
```

> On first run, the Super Admin account is created automatically, and the embedding model (~90 MB) is downloaded.
>
> API docs available at: http://localhost:8000/docs

---

### Frontend

```bash
# From the project root
npm install        # or: bun install
npm run dev        # or: bun run dev
```

Frontend runs at: http://localhost:8080

If your backend is on a different URL, copy and edit the frontend env:
```bash
copy .env.example .env     # Windows
cp .env.example .env       # macOS / Linux
# Set VITE_API_BASE_URL=http://your-backend-url
```

---

## Project Structure

```
academix-aid-hub/
├── src/                        # React frontend
│   ├── routes/                 # File-based pages (TanStack Router)
│   │   ├── index.tsx           # Landing page
│   │   ├── login.tsx           # Login
│   │   ├── _shell.tsx          # Sidebar + Topbar layout
│   │   ├── _shell.dashboard.tsx
│   │   ├── _shell.chat.tsx
│   │   ├── _shell.documents.tsx
│   │   ├── _shell.students.tsx
│   │   ├── _shell.admins.tsx
│   │   ├── _shell.analytics.tsx
│   │   └── _shell.settings.tsx
│   ├── components/ui/          # shadcn/ui components
│   ├── services/               # API fetch layer
│   └── styles.css              # Tailwind v4 tokens
│
├── backend/
│   ├── app/
│   │   ├── api/                # Route handlers (auth, chat, documents, students, admins…)
│   │   ├── core/config.py      # All env var settings (pydantic-settings)
│   │   ├── db/mongo.py         # MongoDB connection
│   │   ├── middleware/auth.py  # JWT decode + RBAC guards
│   │   ├── repositories/       # DB CRUD layer
│   │   ├── schemas/            # Pydantic request/response models
│   │   └── services/
│   │       ├── loaders/        # DOCX / XLSX / PDF parsers
│   │       ├── chunker.py      # Text splitter
│   │       ├── embeddings/     # sentence-transformers wrapper
│   │       ├── vectordb/       # ChromaDB store
│   │       ├── rag/            # Full retrieval + generation pipeline
│   │       └── llm/            # Gemini client
│   ├── data/                   # Created on first run (gitignored)
│   │   ├── documents/          # Uploaded files
│   │   └── chroma/             # Vector DB files
│   ├── requirements.txt
│   └── .env.example
│
├── package.json
├── vite.config.ts
└── .env.example                # Frontend env template
```

---

*Every citation traceable to source. No hallucinations.*
