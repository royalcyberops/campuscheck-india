import re
from rapidfuzz.distance import Levenshtein
from app.db import tables
from urllib.parse import quote_plus
from app.checks.ugc import result
from app.checks.programmes import QR, EOA, AICTE
from app.matching import hostname

patterns = {
    "accelerated degree": r"one sitting|degree (?:in|within) (?:\d+|one|six) (?:days?|months?)|fast.track degree",
    "exam waiver": r"no (?:entrance |admission )?exam",
    "guaranteed degree": r"guaranteed? (?:a )?degree|degree guaranteed",
    "cash payment": r"cash.only|only cash|lump.sum (?:cash|fee)",
    "pressure to pay": r"pay (?:now|today|immediately)|last chance|offer ends today|limited seats",
    "recognition claim to verify": r"100% (?:ugc|aicte)|(?:ugc|aicte) approval guaranteed",
}

def flags(text):
    hits = [name for name,pattern in patterns.items() if re.search(pattern,text,re.I)]
    detail = "Review these phrases in context. " + ", ".join(hits) if hits else "No listed phrase detected." if text.strip() else "Paste an admission offer to check its wording."
    status = "fail" if hits else "pass" if text.strip() else "unknown"
    return result("Admission red flags",status,detail,"Submitted offer · pattern guide","#checklist")

def document(link, approval):
    if not link:
        return result("Document claims","unknown","Scan an EoA QR or enter its link. Check degree records separately through DigiLocker.","DigiLocker","https://www.digilocker.gov.in/")
    if link.strip() == QR and approval["status"] == "pass":
        return result("Document claims","pass","QR matches the cached AICTE response for this institution, course and year. Application 1-46210723587.","EoA letter · college copy",EOA)
    host = hostname(link)
    if host and link.lower().startswith("https://") and any(host==root or host.endswith("."+root) for root in ("aicte.gov.in","aicte-india.org")):
        return result("Document claims","unknown","AICTE hostname. No matching verified QR record for these details.","AICTE",AICTE)
    return result("Document claims","unknown","Could not confirm a direct AICTE HTTPS destination. Verify the original letter.","AICTE",AICTE)

def physical(name):
    return result("Physical presence","unknown","Visit the campus, compare photos and call the office. Manual check only.",
                  "Google Maps","https://www.google.com/maps/search/?api=1&query="+quote_plus(name+" India"))

registered_hosts = {row["host"].removeprefix("www.") for row in tables["ugc"] if row["host"]}

def lookalike(host):
    if not host or host in registered_hosts:
        return None
    for official in registered_hosts:
        if host.startswith(official+"."):
            return official
    matches = [official for official in registered_hosts if len(official)>=10
               and Levenshtein.distance(host,official,score_cutoff=1)==1]
    return matches[0] if len(matches)==1 else None

def website(info, supplied, email, founded, live):
    expected = info["website"].removeprefix("www.")
    host = hostname(supplied) if supplied else info["website"] or hostname(info["name"])
    base = host.removeprefix("www.")
    notes = []
    mismatch = False
    if info.get("similar_host"):
        mismatch = True
        notes.append(f"Possible lookalike. Compare {base} with the UGC-listed host {info['similar_host']}.")
    elif expected and supplied and base != expected:
        if base.endswith("."+expected):
            notes.append(f"{host} is a subdomain of {expected}. Confirm this office separately.")
        else:
            mismatch = True
            notes.append(f"Submitted host {host} differs from the directory host {expected}.")
            if base.startswith(expected+"."):
                notes.append("Possible impersonation. The registered name appears before another domain.")
            elif Levenshtein.distance(base,expected)<=2 or expected.split(".")[0]==base.split(".")[0]:
                notes.append("Possible lookalike. Compare each letter and the domain ending.")
    elif expected and base==expected:
        notes.append(f"Matches the registered host {expected}.")
    if supplied and not base.endswith((".ac.in", ".edu.in")):
        notes.append("Non-academic suffix. Verify this website separately.")
        mismatch = True
    if email and email.rsplit("@",1)[-1].lower() in {
        "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "yahoo.com", "yahoo.in", "icloud.com"
    }:
        notes.append("Free email provider mismatch. Confirm the contact with the institution.")
        mismatch = True
    elif email and base:
        mail = email.rsplit("@",1)[-1].lower()
        matches = mail == base or mail.endswith("."+base)
        mismatch |= not matches
        notes.append("Contact domain matches." if matches else "Contact domain differs from the website.")
    if founded:
        notes.append(f"Claimed founding year {founded}.")
    if host:
        notes.append("Academic suffix." if host.endswith((".edu.in",".ac.in")) else "Other website suffix.")
    notes.extend(c["evidence"] for c in live)
    status = "unknown"
    if mismatch or any(c["status"]=="fail" for c in live):
        status = "fail"
    elif live and all(c["status"]=="pass" for c in live):
        status = "pass"
    return result("Website and domain",status," ".join(notes) or "Website unavailable.",
                  "TLS · RDAP / WHOIS",live[-1]["url"] if live else "https://lookup.icann.org/")
