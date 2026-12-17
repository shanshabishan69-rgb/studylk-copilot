import hashlib
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
CHUNKS = Path("data/chunks/chunks.jsonl")
OUT_DIR = Path("data/index")
CACHE = OUT_DIR / "cache.npz"
MODEL_NAME = "intfloat/multilingual-e5-small"
STEP = 256


def key_of(text: str) -> str:
    return hashlib.sha256(f"{MODEL_NAME}\n{text}".encode("utf-8")).hexdigest()


def load_cache() -> dict:
    if not CACHE.exists():
        return {}
    with np.load(CACHE) as data:
        return dict(zip(data["keys"].tolist(), data["vectors"]))


def save_cache(cache: dict) -> None:
    np.savez(CACHE, keys=np.array(list(cache)), vectors=np.stack(list(cache.values())))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with CHUNKS.open(encoding="utf-8") as handle:
                texts = [f"{r['doc'].replace('_', ' ').replace('grade', 'grade ')}\n{r['text']}" for r in map(json.loads, filter(str.strip, handle))]
    if not texts:
            raise SystemExit("No chunks found. Run ingest/chunker.py first.")

    keys = [key_of(text) for text in texts]
    cache = load_cache()
    missing = list({k: t for k, t in zip(keys, texts) if k not in cache}.items())
    print(f"Chunks: {len(texts)}  to embed: {len(missing)}")

    if missing:
        model = SentenceTransformer(MODEL_NAME)
        for start in range(0, len(missing), STEP):
            batch = missing[start:start + STEP]
            vectors = model.encode(
                [f"passage: {text}" for _, text in batch],
                normalize_embeddings=True,
            )
            cache.update(zip((key for key, _ in batch), vectors))
            save_cache(cache)
            print(f"Embedded {start + len(batch)}/{len(missing)}", flush=True)

    matrix = np.stack([cache[key] for key in keys])
    np.save(OUT_DIR / "vectors.npy", matrix)
    print(f"Saved vectors: {matrix.shape}")


if __name__ == "__main__":
    main()