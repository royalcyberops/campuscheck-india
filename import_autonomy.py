"""Convert the public UGC autonomous colleges table to a dated snapshot."""
import csv
import sys
from datetime import date
from pathlib import Path
from bs4 import BeautifulSoup

page = BeautifulSoup(Path(sys.argv[1]).read_bytes(),"html.parser")
rows = []
for tr in page.select("table tr"):
    cells = [" ".join(td.stripped_strings) for td in tr.select("td")]
    if len(cells)==6 and cells[0].isdigit():
        rows.append(cells[1:] + [date.today()])
if len(rows)<1000:
    raise ValueError("Check the downloaded register and table format.")
target = Path("data/registries/autonomy.csv")
with target.with_suffix(".tmp").open("w",encoding="utf8",newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow("state name first valid parent fetched".split())
    writer.writerows(rows)
target.with_suffix(".tmp").replace(target)
print(len(rows))
