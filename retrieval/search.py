import json
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
CHUNKS = Path("data/chunks/chunks.jsonl")
VECTORS = Path("data/index/vectors.npy")
MODEL_NAME = "intfloat/multilingual-e5-small"


def load_index() -> tuple[list[dict], np.ndarray]:
    with CHUNKS.open(encoding="utf-8") as handle:
        chunks = [json.loads(line) for line in handle if line.strip()]
    vectors = np.load(VECTORS)
    if len(chunks) != len(vectors):
        raise SystemExit("Chunks and vectors differ. Run ingest/embed.py again.")
    return chunks, vectors


def search(query: str, model: SentenceTransformer, chunks: list[dict], vectors: np.ndarray, top: int = 5) -> list[tuple[float, dict]]:
    vector = model.encode(f"query: {query}", normalize_embeddings=True)
    scores = vectors @ vector
    best = np.argsort(scores)[::-1][:top]
    return [(float(scores[i]), chunks[i]) for i in best]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    query = " ".join(sys.argv[1:])
    if not query:
        raise SystemExit('Usage: python retrieval/search.py "your question"')
    chunks, vectors = load_index()
    model = SentenceTransformer(MODEL_NAME)
    for score, chunk in search(query, model, chunks, vectors):
        print(f"\n[{score:.3f}] {chunk['doc']} page {chunk['page']}")
        print(chunk["text"][:300])


if __name__ == "__main__":
    main()