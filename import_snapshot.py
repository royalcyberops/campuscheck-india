"""Extract public UGC HTML/JSON and AISHE university PDF into dated CSV snapshots."""
import csv
import json
import re
import sys
from pathlib import Path
from datetime import date
import pymupdf
from bs4 import BeautifulSoup

folder = Path(__file__).parent / "data/registries"
folder.mkdir(exist_ok=True, parents=True)
fake_file, ugc_file, aishe_file = map(Path, sys.argv[1:])

def save(name, fields, rows):
    with (folder / (name + ".csv")).open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields.split() + ["fetched"])
        for row in rows:
            writer.writerow([*row, date.today()])
    print(name, len(rows))

html = BeautifulSoup(fake_file.read_bytes(), "html.parser", from_encoding="utf8")
warnings = []
for row in html.select("#tbl tr")[1:]:
    number, state, entry = [cell.get_text(" ", strip=True) for cell in row.select("td")]
    warnings.append([entry.split(",")[0].strip(), state, " ".join(entry.split())])
assert len(warnings) == 32
save("warnings", "name state entry", warnings)

universities = json.loads(ugc_file.read_text(encoding="utf-8-sig"))["List"]
save("ugc", "name state status website type", [
    [(row[k] or "").strip() for k in ("uni_name", "state", "status", "url", "uni_type")]
    for row in universities
])

directory = []
for page in pymupdf.open(aishe_file):
    # Cell borders separate multiline names from adjacent records.
    borders = sorted({round(line["rect"].y0) for line in page.get_drawings()
                      if round(line["rect"].x0) == 300 and line["rect"].width > 80})
    words = page.get_text("words")
    for top, bottom in zip(borders, borders[1:]):
        def cell(left, right):
            return " ".join(w[4] for w in words if left <= w[0] < right
                            and top <= (w[1]+w[3])/2 < bottom)
        match = re.search(r"(.+?)\s*\(Id:\s*U-\s*(\d+)\)", cell(300,390))
        if match:
            directory.append([match[1],cell(19,120),cell(120,210),cell(210,300),
                              "U-"+match[2],cell(460,530).replace(" ",""),cell(530,601),page.number+1])
save("aishe", "name state district type code website year page", directory)
