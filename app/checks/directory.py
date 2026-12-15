import csv
from collections import defaultdict
from app import db
from app.matching import normalize, hostname
from app.checks.ugc import result

links = {"C": "https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/College%20Institution%20AISHE%20Code.pdf", "S": "https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/Standalone%20Institution%20AISHE%20Code.pdf"}
index = defaultdict(list)
counts = {"C":0, "S":0}
with (db.DATA / "registries/institutes.csv").open(encoding="utf8") as stream:
    for row in csv.DictReader(stream):
        counts[row["code"][0]] += 1
        row["host"] = hostname(row["website"])
        name = normalize(row["name"])
        db.names.setdefault(name,row["name"])
        index[name].append(row)
        index[row["code"].casefold()].append(row)
        if row["host"]:
            index[row["host"].removeprefix("www.")].append(row)
        if row["code"] in ("C-1306","C-1402"):
            index[normalize(row["name"].split(",")[0])].append(row)

# Keep short names tied to verified AISHE codes. A possessive without a city
# can refer to the distinct Bannimantap college in Mysuru.
def add_alias(code, alias):
    item = index[code.casefold()][0]
    key = normalize(alias)
    if item not in index[key]:
        index[key].append(item)
    db.names.setdefault(key,alias)

for prefix in ("St", "Saint"):
    add_alias("C-16811",f"{prefix} Philomena College")
    for suffix in ("Philomena","Philomena's","Philomenas"):
        for location in ("Puttur","Autonomous Puttur","Puttur Autonomous","Darbe Puttur"):
            add_alias("C-16811",f"{prefix} {suffix} College {location}")
        for location in ("Mysore","Mysuru","Bannimantap"):
            add_alias("C-17453",f"{prefix} {suffix} College {location}")

add_alias("C-30114","IIPM School of Management")
add_alias("S-18006","IIPM School of Engineering and Technology")

def find(query, host):
    key = host.removeprefix("www.") if host else normalize(query)
    matches = index.get(query.casefold()) or index.get(key,[])
    if len(matches)!=1:
        return None,None
    item = matches[0]
    detail = " · ".join(item[k] for k in ("code","name","type","district","state","parent") if item[k])
    url = links[item["code"][0]] + "#page=" + item["page"]
    return result("AISHE identity","pass",detail,"AISHE survey · 2022–23",url),item
