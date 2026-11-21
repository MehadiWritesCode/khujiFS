import numpy as np

DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


class Embedder:
    """Wraps a sentence-transformers model. The model loads lazily on first use."""

    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def _prefix(self, kind: str) -> str:
        # e5 models were trained with explicit "query: " / "passage: " prefixes
        if "e5" in self.model_name.lower():
            return "query: " if kind == "query" else "passage: "
        return ""

    def _encode(self, texts: list[str], kind: str, batch_size: int) -> np.ndarray:
        prefix = self._prefix(kind)
        vectors = self._load().encode(
            [prefix + t for t in texts],
            batch_size=batch_size,
            normalize_embeddings=True,  # unit length, so inner product = cosine
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.ascontiguousarray(vectors, dtype="float32")

    def encode_documents(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        return self._encode(texts, "passage", batch_size)

    def encode_queries(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        return self._encode(texts, "query", batch_size)
