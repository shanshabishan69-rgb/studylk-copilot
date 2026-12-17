import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin

import requests
START = "https://nie.lk/seletguide"
SOURCES = Path("data/sources.txt")
BUTTON = "ctl00$MainContent$Button1"


class Page(HTMLParser):
    def __init__(self, html: str):
        super().__init__()
        self.fields, self.options, self.links = {}, [], []
        self.select = self.option = self.href = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("type") == "hidden" and a.get("name"):
            self.fields[a["name"]] = a.get("value") or ""
        elif tag == "select":
            self.select = a.get("name")
        elif tag == "option":
            self.option = [a.get("value") or "", ""]
            self.options.append(self.option)
        elif tag == "a":
            self.href = [a.get("href") or "", ""]
            self.links.append(self.href)

    def handle_endtag(self, tag):
        if tag == "option":
            self.option = None
        elif tag == "a":
            self.href = None

    def handle_data(self, data):
        for target in (self.option, self.href):
            if target:
                target[1] += data.strip()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40]


def main() -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (StudyLK student research project)"
    first = session.get(START, timeout=60)
    page = Page(first.text)
    known = unquote(SOURCES.read_text(encoding="utf-8")).lower()
    found = {}
    sample = None
    for value, label in page.options:
        grade = re.search(r"Grade\s*(\d+)", label)
        if not grade:
            continue
        data = {**page.fields, page.select: value, BUTTON: "Find Teachers' Guide"}
        result = session.post(first.url, data=data, timeout=60)
        count = 0
        for href, text in Page(result.text).links:
            if ".pdf" not in href.lower():
                continue
            url = urljoin(result.url, href).replace(" ", "%20")
            file = unquote(url).rsplit("/", 1)[-1]
            if file.lower() in known:
                continue
            name = f"nie_grade{grade[1]}_{slug(text)}_{slug(file[:-4])}_en"
            found[url] = re.sub("_+", "_", name)
            count += 1
        print(f"Grade {grade[1]}: {count} new guides")
        if grade[1] == "10":
            sample = result
        time.sleep(3)

    if not found:
        if sample is not None:
            print("Status:", sample.status_code, "URL:", sample.url, "Size:", len(sample.text))
            print("Links:", [href for href, _ in Page(sample.text).links][:30])
        return
    with SOURCES.open("a", encoding="utf-8") as handle:
        handle.write("\n" + "".join(f"{name} | {url}\n" for url, name in found.items()))
    print(f"Added {len(found)} links to {SOURCES}")


if __name__ == "__main__":
    main()

