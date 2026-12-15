"""Export registry labels with unmeasured features explicitly marked unknown."""
import csv
from app import db
from collections import defaultdict
from app.matching import normalize
from app.checks.programmes import ranks, QR
from app.checks.directory import index

families = "ugc aicte aishe naac nba nirf affiliation domain physical documents redflags".split()
identities = defaultdict(set)
for entry in db.tables["aishe"]:
    for alias in (entry["name"],entry["name"].split(",")[0]):
        identities[normalize(alias),normalize(entry["state"])].add(entry["code"])
with (db.DATA / "labelled_set.csv").open("w", newline="", encoding="utf8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["name","state","label","source","fetched",*families])
    for table, label in [("ugc","genuine"),("warnings","fake")]:
        for row in db.tables[table]:
            outcomes = dict.fromkeys(families,"unknown")
            outcomes["ugc"] = "pass" if label == "genuine" else "fail"
            # Apply the same evidence collection to both classes.
            codes = identities[row["normalized"],normalize(row["state"])]
            if len(codes)==1:
                outcomes["aishe"] = "pass"
                if codes.intersection(ranks):
                    outcomes["nirf"] = "pass"
            writer.writerow([row["name"],row["state"],label,db.SOURCES[table][1],
                             row["fetched"],*outcomes.values()])
    college = index["c-1306"][0]
    outcomes = dict.fromkeys(families,"unknown")
    outcomes.update(aishe="pass",aicte="pass",affiliation="pass")
    writer.writerow([college["name"],college["state"],"genuine",QR,"2026-12-13",*outcomes.values()])
