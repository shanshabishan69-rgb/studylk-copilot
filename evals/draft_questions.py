import json
import os
import random
from pathlib import Path

from dotenv import load_dotenv
from google import genai
CHUNKS = Path("data/chunks/chunks.jsonl")
DRAFT = Path("evals/draft.jsonl")

PROMPT = """For each passage, write one question a Sri Lankan student might ask that the passage clearly answers.
Use different words from the passage. The question must make sense on its own.
Write it in the language of the passage.
Skip passages with no clear fact.
Return a JSON list of objects with the keys "number" and "question".

{passages}
"""


def main() -> None:
    load_dotenv()
    with CHUNKS.open(encoding="utf-8") as handle:
        chunks = [json.loads(line) for line in handle if line.strip()]
    usable = [
        c for c in chunks
        if c["year"] in (None, "2025_26") and len(c["text"].split()) > 80
    ]
    picked = random.Random(1).sample(usable, min(25, len(usable)))
    passages = "\n\n".join(f"Passage {n}:\n{c['text']}" for n, c in enumerate(picked))

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=PROMPT.format(passages=passages),
        config={"response_mime_type": "application/json"},
    )

    with DRAFT.open("w", encoding="utf-8") as out:
        for item in json.loads(response.text):
            chunk = picked[int(item["number"])]
            case = {"question": item["question"], "expected": [[chunk["doc"], chunk["page"]]]}
            out.write(json.dumps(case, ensure_ascii=False) + "\n")
    print(f"Saved drafts to {DRAFT}")


if __name__ == "__main__":
    main()