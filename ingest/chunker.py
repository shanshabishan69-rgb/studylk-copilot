import json
import re
from pathlib import Path
IN_DIR = Path("data/clean")
OUT_FILE = Path("data/chunks/chunks.jsonl")
SIZE = 200
OVERLAP = 30


def split_units(text: str, size: int) -> list[str]:
    units = []
    for part in re.split(r"(?<=[.?!])\s+|\n", text):
        words = part.split()
        for start in range(0, len(words), size):
            units.append(" ".join(words[start:start + size]))
    return units


def chunk_text(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    chunks = []
    current: list[str] = []
    count = 0
    for unit in split_units(text, size):
        length = len(unit.split())
        if current and count + length > size:
            chunks.append("\n".join(current))
            tail: list[str] = []
            tail_count = 0
            for previous in reversed(current):
                words = len(previous.split())
                if tail_count + words > overlap or tail_count + words + length > size:
                    break
                tail.insert(0, previous)
                tail_count += words
            current, count = tail, tail_count
        current.append(unit)
        count += length
    if current:
        chunks.append("\n".join(current))
    return chunks


def year_of(doc: str) -> str | None:
    match = re.search(r"20\d\d(_\d\d)?", doc)
    return match.group() if match else None


def main() -> None:
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    totals: dict[str, int] = {}
    words = 0
    with OUT_FILE.open("w", encoding="utf-8") as out:
        for path in sorted(IN_DIR.glob("*.jsonl")):
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    page = json.loads(line)
                    for index, text in enumerate(chunk_text(page["text"])):
                        record = {
                            "id": f"{page['doc']}-p{page['page']}-{index}",
                            "doc": page["doc"],
                            "page": page["page"],
                            "lang": page["lang"],
                            "year": year_of(page["doc"]),
                            "text": text,
                        }
                        out.write(json.dumps(record, ensure_ascii=False) + "\n")
                        totals[page["lang"]] = totals.get(page["lang"], 0) + 1
                        words += len(text.split())
    count = sum(totals.values())
    print(f"Chunks: {count}")
    print(f"By language: {totals}")
    if count:
        print(f"Average words per chunk: {words / count:.0f}")


if __name__ == "__main__":
    main()