"""Export the reviewed February snapshot without re-dating it."""
import csv
import json
from pathlib import Path

data = Path(__file__).resolve().parents[1] / "data"
with (data / "registries/warnings.csv").open(encoding="utf8") as stream:
    rows = list(csv.DictReader(stream))
if len(rows) != 32:
    raise SystemExit("Review the edition and update documentation before changing the count.")
records = [dict(name=r["name"], state=r["state"], fetch_date=r["fetched"],
                source_url="https://www.ugc.gov.in/universitydetails/Fakeuniversity")
           for r in rows]
(data / "ugc-fake-universities.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
