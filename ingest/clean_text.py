import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

IN_DIR = Path("data/processed")
OUT_DIR = Path("data/clean")

PAGE_NUMBER = re.compile(r"(page\s*)?\d{1,3}|[ivxl]+", re.IGNORECASE)


def split_lines(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", text)
    lines = (re.sub(r"[ \t\xa0]+", " ", line).strip() for line in text.split("\n"))
    return [line for line in lines if line]


def line_key(line: str) -> str:
    return re.sub(r"^\d+\s+|\s+\d+$", "", line)


def edge_indexes(lines: list[str]) -> set[int]:
    total = len(lines)
    return {i for i in (0, 1, total - 2, total - 1) if 0 <= i < total}


def find_repeated(pages: list[list[str]]) -> set[str]:
    counts = Counter()
    for lines in pages:
        counts.update({line_key(lines[i]) for i in edge_indexes(lines)})
    limit = max(3, len(pages) * 0.3)
    return {key for key, n in counts.items() if n > limit and any(c.isalpha() for c in key)}


def clean_page(lines: list[str], repeated: set[str]) -> str:
    edges = edge_indexes(lines)
    kept = [
        line
        for i, line in enumerate(lines)
        if not (i in edges and (PAGE_NUMBER.fullmatch(line) or line_key(line) in repeated))
    ]
    return re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", "\n".join(kept))


def problem_with(records: list[dict]) -> str | None:
    if not records:
        return "no pages"
    empty = sum(1 for r in records if len(r["text"]) < 30)
    if empty / len(records) > 0.5:
        return "scanned, needs OCR"
    joined = "".join(r["text"] for r in records)
    ranges = {"si": ("\u0d80", "\u0dff"), "ta": ("\u0b80", "\u0bff")}
    lang = records[0]["lang"]
    if lang in ranges:
        low, high = ranges[lang]
        if sum(1 for c in joined if low <= c <= high) < len(joined) * 0.2:
            return "garbled font"
    return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(IN_DIR.glob("*.jsonl")):
        with path.open(encoding="utf-8") as handle:
            records = [json.loads(line) for line in handle if line.strip()]
        problem = problem_with(records)
        if problem:
            print(f"SKIP {path.stem}: {problem}")
            continue
        pages = [split_lines(r["text"]) for r in records]
        repeated = find_repeated(pages)
        before = after = 0
        with (OUT_DIR / path.name).open("w", encoding="utf-8") as handle:
            for record, lines in zip(records, pages):
                text = clean_page(lines, repeated)
                before += len(record["text"])
                after += len(text)
                if len(text) >= 30:
                    handle.write(json.dumps({**record, "text": text}, ensure_ascii=False) + "\n")
        removed = 100 * (before - after) / before if before else 0
        print(f"OK {path.stem}: removed {removed:.1f}%")


if __name__ == "__main__":
    main()