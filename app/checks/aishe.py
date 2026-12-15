from app.db import SOURCES, lookup
from app.matching import normalize
from app.checks.ugc import result

def check(name, host, record):
    entries = lookup("aishe", name, host)
    if record:
        # Location suffixes vary across directories. Require a common website and state.
        if not entries and record["host"]:
            entries = [r for r in lookup("aishe", "", record["host"])
                       if normalize(r["name"].split(",")[0]) == record["normalized"]]
        entries = [r for r in entries if normalize(r["state"]) == normalize(record["state"])
                   and normalize(r["name"].split(",")[0]) in
                   (record["normalized"], normalize(record["name"].split(",")[0]))]
    source, url = SOURCES["aishe"]
    if len(entries) != 1:
        return result("AISHE identity", "unknown", "No unique matching university in the 2022–23 survey.",source,url), None
    row = entries[0]
    detail = " · ".join(row[k] for k in ("code","name","type","district","state"))
    return result("AISHE identity", "pass", detail, source, url+"#page="+row["page"]), row
