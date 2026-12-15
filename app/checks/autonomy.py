import csv
import re
from collections import defaultdict
from datetime import date
from app.db import DATA, names
from app.matching import normalize
from app.checks.ugc import result

source = ("UGC autonomous colleges","https://www.ugc.gov.in/colleges/Autonomous_Colleges_list")
with (DATA/"registries/autonomy.csv").open(encoding="utf8") as stream:
    rows = list(csv.DictReader(stream))

by_name = defaultdict(list)
for row in rows:
    key = normalize(row["name"])
    by_name[key].append(row)
    names.setdefault(key,row["name"])

# These AISHE entries include the campus address in the college name.
campuses = {"C-16811":"St Philomena College, Puttur",
            "C-17453":"St. Philomena’s College, P.B. No. 30, Bannimantap, Mysore-570 015"}

def lookup(query,survey):
    college = campuses.get((survey or {}).get("code"))
    key = normalize(college or (survey or {}).get("name") or query)
    matches = by_name.get(key,[])
    if len(matches)!=1:
        return None
    row = matches[0]
    if survey and normalize(row["state"])!=normalize(survey["state"]):
        return None
    years = re.fullmatch(r"(\d{4})-\d{4} to (\d{4})-\d{4}",row["valid"])
    today = date.today()
    intake = today.year - int(today.month<7)
    active = years and int(years[1]) <= intake <= int(years[2])
    detail = " · ".join(row[field] for field in ("name","state","parent","valid"))
    detail += " · Retrieved "+row["fetched"]
    if not active:
        detail += ". Current autonomous status requires confirmation."
    return result("UGC autonomous college","pass" if active else "unknown",detail,*source)
