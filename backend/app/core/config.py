from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from env vars / .env file."""

    app_env: str = "development"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:8080",
        "http://localhost:3000",
    ]

    # AI stack
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval — base top_k (used as fallback)
    top_k: int = 5

    # Dynamic top_k per query type (added for RAG quality upgrade).
    # These override `top_k` when the query classifier matches.
    # - aggregate: "how many", "count", "total" → fetch large candidate pool
    # - listing:   "list all", "show all", "give me all" → fetch all matches
    # - lookup:    specific name / roll-number search → small precise pool
    # - policy:    default for PDF/DOCX rules & policy questions
    top_k_aggregate: int = 500
    top_k_listing: int = 500
    top_k_lookup: int = 10
    top_k_policy: int = 10

    # Storage
    data_dir: str = "./data"
    documents_dir: str = "./data/documents"
    chroma_persist_dir: str = "./data/chroma"
    chroma_collection: str = "college_docs"

    # MongoDB
    mongodb_uri: str = ""
    mongodb_db: str = "college_ai"

    # Auth
    jwt_secret: str = ""
    jwt_expire_minutes: int = 720
    jwt_algorithm: str = "HS256"

    # Super admin bootstrap
    super_admin_name: str = ""
    super_admin_email: str = ""
    super_admin_password: str = ""

    # ── Gmail SMTP (App Password required) ─────────────────────────────────
    # Credentials must be set via environment variables. Never hardcode here.
    # Accepts both SMTP_USERNAME and SMTP_USER for backward-compatible deploys.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""     # primary env key: SMTP_USERNAME
    smtp_user: str = ""         # alias env key:   SMTP_USER
    smtp_password: str = ""
    email_from: str = ""
    smtp_from_name: str = "KIET AI Assistant"

    # ── Application URL — used in email links (no trailing slash) ──────────
    # Development:  http://localhost:5173
    # Production:   https://your-production-domain.com
    app_url: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        """Resolve SMTP_USER alias and strip trailing slash from app_url."""
        import os
        # SMTP_USER is an alias; SMTP_USERNAME takes priority when both are set
        resolved = self.smtp_username or self.smtp_user or os.environ.get("SMTP_USER", "")
        object.__setattr__(self, "smtp_username", resolved)
        # Strip trailing slash to prevent double-slash URLs in email links
        object.__setattr__(self, "app_url", self.app_url.rstrip("/"))

    def ensure_dirs(self) -> None:
        for p in (self.data_dir, self.documents_dir, self.chroma_persist_dir):
            Path(p).mkdir(parents=True, exist_ok=True)

    def smtp_configured(self) -> bool:
        """Return True only when all required SMTP fields are present."""
        return bool(self.smtp_host and self.smtp_username and self.smtp_password)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
