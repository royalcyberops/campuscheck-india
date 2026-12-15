"""Extract college and standalone AISHE rows using the published table boundaries."""
import csv
from datetime import date
from pathlib import Path
import sys
import re
import pymupdf

def extract(path, college):
    for page in pymupdf.open(path):
        words = page.get_text("words")
        lines = sorted({round(item["rect"].y0) for item in page.get_drawings()
                        if round(item["rect"].x0)==300 and item["rect"].width>80})
        for top, bottom in zip(lines, lines[1:]):
            def cell(left, right):
                return " ".join(w[4] for w in words if left <= w[0] < right
                                and top <= (w[1]+w[3])/2 < bottom)
            label = cell(390,492) if college else cell(300,390)
            match = re.search(r"(.+?)\s*\(Id:\s*([CS])-\s*(\d+)\)",label)
            if not match:
                continue
            website = cell(660,730) if college else cell(460,530)
            if "@" in website:
                website = ""
            yield [match[1],cell(19,120),cell(120,210),
                   cell(492,590) if college else cell(210,300),
                   match[2]+"-"+match[3],website.replace(" ",""),
                   cell(830,900) if college else cell(600,670),page.number+1,
                   cell(300,390) if college else "",date.today()]

if __name__ == "__main__":
    target = Path("data/registries/institutes.csv")
    temp = target.with_suffix(".tmp")
    with temp.open("w",encoding="utf8",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow("name state district type code website year page parent fetched".split())
        writer.writerows(extract(sys.argv[1], True))
        writer.writerows(extract(sys.argv[2], False))
    temp.replace(target)
