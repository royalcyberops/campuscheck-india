from datetime import datetime, timezone
from app.db import SOURCES
from app.matching import normalize

IIPM = "Indian Institute of Planning and Management"
IIPM_NOTICE = "https://www.ugc.gov.in/pdfnews/5479582_IIPM-AMPC-English.pdf"
IIPM_CHOICES = [IIPM+", New Delhi","IIPM School of Management, Rourkela",
                "Indian Institute for Production Management","IIPM School of Engineering and Technology"]

def iipm_match(query):
    key = normalize(query).replace("i i p m","iipm")
    if key == "iipm":
        return "ambiguous"
    for name in ("iipm",normalize(IIPM),normalize(IIPM)+" iipm","indian institute of planning management"):
        if key in (name,name+" delhi",name+" new delhi",name+" new delhi iipm"):
            return "delhi"
    return None

def iipm_record(ambiguous):
    return result("UGC recognition notice","unknown" if ambiguous else "fail",
                  "The 31 May 2019 UGC notice says the Indian Institute of Planning and Management, "
                  "133/4 Qutub Enclave, New Delhi, lacked recognition and authority to award degrees.",
                  "UGC notice · IIPM New Delhi · 2019",IIPM_NOTICE)

def result(title, status, evidence, source, url):
    return dict(title=title, status=status, evidence=evidence, source=source,
                url=url, checked_at=datetime.now(timezone.utc).isoformat())

def check(records, warnings):
    status = "unknown"
    detail = "No exact entry in the UGC directory."
    if len(records) == 1:
        row = records[0]
        status = "pass"
        detail = f"{row['name']} · {row['state']} · {row['type']} · {row['status']}"
    elif records:
        detail = "Multiple entries share this identity. Try a registered website."
    recognition = result("UGC recognition", status, detail, *SOURCES["ugc"])
    detail = "No exact match in the February list. Absence alone cannot confirm recognition."
    if warnings:
        detail = " • ".join(r["state"] + " — " + r["entry"] for r in warnings)
    warning = result("UGC warning list", "fail" if warnings else "unknown", detail, *SOURCES["warnings"])
    if not records and not warnings:
        warning["evidence"] = "No matching name in the cached warning list."
    return [recognition, warning]
