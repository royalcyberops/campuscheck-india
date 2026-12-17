from datetime import date
from fastapi import File, HTTPException
from pydantic import BaseModel, Field
from app.checks import programmes, claims, domain
from app.matching import hostname

class Assessment(BaseModel):
    q: str = Field(min_length=2,max_length=300)
    programme: str = Field(default="",max_length=160)
    year: int = Field(default=2026,ge=1900,le=2100)
    website: str = Field(default="",max_length=300)
    email: str = Field(default="",max_length=254)
    founded: int | None = Field(default=None,ge=1800,le=date.today().year)
    offer: str = Field(default="",max_length=8000)
    qr: str = Field(default="",max_length=1500)
    live: bool = True
    save: bool = False

def read_qr(file: bytes = File(...)):
    import cv2
    import numpy as np
    if not file or len(file)>5_000_000:
        raise HTTPException(422,"Use a QR image smaller than 5 MB.")
    try:
        image = cv2.imdecode(np.frombuffer(file,np.uint8),cv2.IMREAD_GRAYSCALE)
        if image is not None:
            text = cv2.QRCodeDetector().detectAndDecode(image)[0]
            if text:
                return {"qr":text}
    except cv2.error:
        pass
    raise HTTPException(422,"No QR found. Crop the code or paste the decoded link.")

def assess(data, info):
    recognized, warning, identity = info["checks"]
    if data.website and not hostname(data.website):
        raise HTTPException(422,"Enter a valid website.")
    host = hostname(data.website) or info["website"]
    code = identity["evidence"].split(" · ")[0] if identity["status"]=="pass" else ""
    ambiguous = bool(not code and info.get("suggestions"))
    approval, grade, nba, rank, affiliation = programmes.check(code,data.programme,data.year,ambiguous=ambiguous)
    registry = warning if warning["status"]=="fail" else recognized
    registry = dict(registry,title="UGC recognition and warnings",sources=[recognized,warning])
    if warning["status"]!="fail":
        registry["evidence"] += " "+warning["evidence"]
    # Compare unlisted claims locally. Do not make outbound checks against lookalikes.
    trusted = host.removeprefix("www.") == info["website"].removeprefix("www.")
    live = domain.check(host,info["year"]) if host and data.live and trusted else []
    website = claims.website(info,data.website,data.email,data.founded,live)
    website["sources"] = live
    document = claims.document(data.qr,approval)
    flags = claims.flags(data.offer)
    checks = [registry,approval,identity,grade,nba,rank,affiliation,website,
              claims.physical(info["name"]),document,flags]
    verdict, reason = info["verdict"],info["reason"]
    if approval["status"] == affiliation["status"] == "pass" and warning["status"]!="fail":
        verdict,reason = "Genuine","The selected course and year match AICTE approval and the VTU order."
    # All website subchecks count once. A QR confirming the same EoA is not independent.
    failures = [c["title"] for c in (website,flags) if c["status"]=="fail"]
    if verdict!="Likely Fake" and failures:
        if len(failures)==2:
            verdict,reason = "Likely Fake","Both website and admission checks flagged this offer. Confirm the offer directly with the institution."
        else:
            verdict,reason = "Unverified",failures[0]+" needs review. A single warning cannot establish fraud."
    supporting = (grade,nba,rank,website,document,flags)
    score = sum({"pass":1,"unknown":0,"fail":-1}[c["status"]] for c in supporting)
    info.update(verdict=verdict,reason=reason,checks=checks,score=score,
                totals={key:sum(c["status"]==key for c in checks) for key in ("pass","fail","unknown")})
    return info
