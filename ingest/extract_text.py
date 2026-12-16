import json
from pathlib import Path

from pypdf import PdfReader

RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")

SINHALA = (0x0D80, 0x0DFF)
TAMIL = (0x0B80, 0x0BFF)


def count_range(text: str, rng: tuple[int, int]) -> int:
    return sum(1 for ch in text if rng[0] <= ord(ch) <= rng[1])


def language_of(name: str) -> str:
    suffix = Path(name).stem.rsplit("_", 1)[-1]
    return suffix if suffix in {"en", "si", "ta"} else "en"


def extract(pdf_path: Path) -> dict:
    lang = language_of(pdf_path.name)
    out_file = OUT_DIR / f"{pdf_path.stem}.jsonl"
    try:
        reader = PdfReader(str(pdf_path))
        total_pages = len(reader.pages)
    except Exception as error:
        return {"file": pdf_path.name, "status": f"UNREADABLE: {error}"}

    empty_pages = 0
    all_text = []
    with out_file.open("w", encoding="utf-8") as handle:
        for number, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            text = text.strip()
            if len(text) < 30:
                empty_pages += 1
            else:
                all_text.append(text)
            record = {"doc": pdf_path.stem, "page": number, "lang": lang, "text": text}
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    joined = "".join(all_text)
    chars = len(joined)
    empty_ratio = empty_pages / total_pages if total_pages else 1
    sinhala = count_range(joined, SINHALA)
    tamil = count_range(joined, TAMIL)

    if empty_ratio > 0.5:
        status = "SCANNED? needs OCR"
    elif lang == "si" and sinhala < chars * 0.2:
        status = "GARBLED? old Sinhala font"
    elif lang == "ta" and tamil < chars * 0.2:
        status = "GARBLED? old Tamil font"
    else:
        status = "OK"

    return {
        "file": pdf_path.name,
        "pages": total_pages,
        "chars": chars,
        "empty": empty_pages,
        "status": status,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(RAW_DIR.glob("*.pdf"))
    print(f"Found {len(pdfs)} PDFs\n")
    for pdf in pdfs:
        print(f"Reading {pdf.name} ...", flush=True)
        result = extract(pdf)
        if "pages" in result:
            print(
                f"   pages={result['pages']}  chars={result['chars']}  "
                f"empty_pages={result['empty']}  ->  {result['status']}"
            )
        else:
            print(f"   {result['status']}")


if __name__ == "__main__":
    main()