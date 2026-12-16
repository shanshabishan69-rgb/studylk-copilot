import re
import time
from pathlib import Path

import requests

SOURCES = Path("data/sources.txt")
OUT_DIR = Path("data/raw")
HEADERS = {"User-Agent": "Mozilla/5.0 (StudyLK student research project)"}


def safe_name(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name.strip())


def download(name: str, url: str) -> None:
    dest = OUT_DIR / f"{safe_name(name)}.pdf"
    if dest.exists():
        print(f"SKIP (already have): {dest.name}")
        return
    response = requests.get(url, headers=HEADERS, timeout=60)
    response.raise_for_status()
    if not response.content.startswith(b"%PDF"):
        print(f"NOT A PDF: {name} (the link opens a web page, not a PDF file)")
        return
    dest.write_bytes(response.content)
    print(f"OK: {dest.name} ({len(response.content) // 1024} KB)")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for line in SOURCES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        name, url = (part.strip() for part in line.split("|", 1))
        try:
            download(name, url)
        except Exception as error:
            print(f"FAILED: {name}: {error}")
        time.sleep(2)  # be polite to the website


if __name__ == "__main__":
    main()