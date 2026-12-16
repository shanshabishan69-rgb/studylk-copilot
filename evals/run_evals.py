import json
import sys
from pathlib import Path

from sentence_transformers import SentenceTransformer

from answer import TOP, latest_only
from search import MODEL_NAME, load_index, search
GOLDEN = Path("evals/golden_set.jsonl")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with GOLDEN.open(encoding="utf-8") as handle:
        cases = [json.loads(line) for line in handle if line.strip()]
    chunks, vectors = load_index()
    model = SentenceTransformer(MODEL_NAME)
    hits = 0
    for case in cases:
        question = case["question"]
        results = search(question, model, chunks, vectors, top=len(chunks))
        picked = latest_only(results, question)[:TOP]
        found = {(c["doc"], c["page"]) for _, c in picked}
        hit = any((doc, page) in found for doc, page in case["expected"])
        hits += hit
        print(f"{'PASS' if hit else 'MISS'}  {question}")
    print(f"\nHit@{TOP}: {hits}/{len(cases)} = {100 * hits / len(cases):.0f}%")


if __name__ == "__main__":
    main()