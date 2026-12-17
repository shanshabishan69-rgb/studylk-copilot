import re

import requests

from find_guides import START, Page
session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (StudyLK student research project)"
first = session.get(START, timeout=60)
page = Page(first.text)
data = {**page.fields, "__EVENTTARGET": page.select, "__EVENTARGUMENT": "", page.select: "GR10"}
result = session.post(first.url, data=data, timeout=60)

print("Status:", result.status_code, "URL:", result.url, "Size:", len(result.text))
print("Hidden fields:", list(page.fields))
print("Links:", [href for href, _ in Page(result.text).links][:40])
for line in result.text.splitlines():
    if "VIEWSTATE" not in line and re.search(r"pdf|onchange|submit|location|window\.|\.aspx|GR10", line, re.I):
        print(line.strip()[:250])