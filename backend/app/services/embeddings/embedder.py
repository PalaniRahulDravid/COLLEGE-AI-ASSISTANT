"""Sentence-transformer embedder — production-grade lazy singleton.

The SentenceTransformer model is intentionally NOT loaded at import time or
application startup.  It is loaded exactly once, on the first call to
``get_embedder()``, using a double-checked locking pattern backed by a
``threading.Lock``.  All subsequent calls return the cached instance
without any locking overhead.

Thread-safety guarantee
-----------------------
* ``_lock`` serialises the critical section where ``_instance`` is ``None``.
* The outer ``if _instance is None`` guard is an optimisation that prevents
  lock contention once the singleton has been created (the common-case path).
* The inner ``if _instance is None`` guard (inside the lock) prevents a
  second thread that was blocked at ``_lock`` from creating a duplicate
  instance after the first thread already initialised it.

This pattern is safe under CPython's GIL *and* under any future no-GIL
build, because the lock is always taken before mutating ``_instance``.
"""
from __future__ import annotations

import threading
from typing import Sequence

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Module-level singleton state — never accessed directly by callers.
# ---------------------------------------------------------------------------
_instance: Embedder | None = None  # type: ignore[name-defined]  # forward ref resolved below
_lock: threading.Lock = threading.Lock()


class Embedder:
    """Thin wrapper around SentenceTransformer that exposes a stable embed API.

    The heavy ``SentenceTransformer`` import and model download/load happen
    inside ``__init__``, which is only called once (by ``get_embedder()``).
    """

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        log.info("Loading embedding model: %s", model_name)
        self.model_name = model_name
        self._model = SentenceTransformer(model_name)
        self.dim = self._model.get_sentence_embedding_dimension()
        log.info(
            "Embedding model ready: %s (dim=%d)", model_name, self.dim
        )

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return L2-normalised embeddings for a batch of texts."""
        if not texts:
            return []
        vectors = self._model.encode(
            list(texts),
            batch_size=32,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return vectors.tolist()

    def embed_one(self, text: str) -> list[float]:
        """Convenience wrapper — embed a single string."""
        return self.embed([text])[0]


def get_embedder() -> Embedder:
    """Return the process-wide ``Embedder`` singleton.

    Uses double-checked locking so that:

    * The model loads exactly once, no matter how many threads call this
      function simultaneously on the very first request.
    * After initialisation, all subsequent calls return immediately with
      zero locking overhead (the outer ``if`` check is lock-free).

    Example
    -------
    >>> embedder = get_embedder()          # loads model on first call
    >>> embedder is get_embedder()         # True — same instance always
    """
    global _instance  # noqa: PLW0603

    # Fast path — model already loaded; no lock needed.
    if _instance is not None:
        return _instance

    # Slow path — first call or concurrent race; serialise with the lock.
    with _lock:
        # Re-check inside the lock: another thread may have completed
        # initialisation while we were waiting to acquire the lock.
        if _instance is None:
            settings = get_settings()
            _instance = Embedder(settings.embedding_model)

    return _instance
