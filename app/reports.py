"""Account-scoped snapshots and a restricted research review queue."""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from itertools import islice

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from app import auth
from app.db import DATA

router = APIRouter(prefix="/api")

def keys(prefix, limit=20):
    if os.getenv("VERCEL"):
        from vercel.blob import sync as blob
        entries = blob.query_blobs(prefix=prefix,page_size=min(100,limit))
        return [item.pathname for item in islice(entries,limit)]
    with closing(sqlite3.connect(auth.database)) as db:
        rows = db.execute("SELECT key FROM records WHERE key LIKE ? ORDER BY key LIMIT ?",
                          (prefix+"%",limit))
        return [row[0] for row in rows]

def folder(username):
    return auth.path("history",username.lower())+"/"

def save(username,report,data):
    # Reverse timestamps make a prefix listing return recent reports first.
    identifier = f"{10**13-int(time.time()*1000):013d}-{secrets.token_hex(8)}"
    snapshot = dict(report,programme=data.programme,intake=data.year,
                    saved=datetime.now(timezone.utc).isoformat())
    auth.record(folder(username)+identifier+".json","create",snapshot)
    return identifier

def read_report(username,identifier):
    import re
    if not re.fullmatch(r"[0-9]{13}-[0-9a-f]{16}",identifier):
        raise HTTPException(404,"Unknown report.")
    key = folder(username)+identifier+".json"
    report = auth.record(key)
    if not report:
        raise HTTPException(404,"Unknown report.")
    return key,report

@router.get("/history")
def history(request: Request):
    from concurrent.futures import ThreadPoolExecutor
    username = request.state.username
    paths = keys(folder(username),10)
    with ThreadPoolExecutor(max_workers=4) as pool:
        items = pool.map(auth.record,paths)
        return [dict(id=key.split("/")[-1][:-5],name=item["name"],verdict=item["verdict"],
                     saved=item["saved"],programme=item["programme"],intake=item["intake"])
                for key,item in zip(paths,items) if item]

@router.delete("/history/{identifier}")
def remove(request: Request,identifier: str):
    key,_ = read_report(request.state.username,identifier)
    auth.record(key,"delete")
    return {"removed":True}

@router.get("/history/{identifier}/pdf")
def download(request: Request,identifier: str):
    from app.pdf import render
    _,item = read_report(request.state.username,identifier)
    return Response(render(item),media_type="application/pdf",
                    headers={"Content-Disposition":f'attachment; filename="verification-{identifier}.pdf"'})

def is_admin(username):
    return username.lower() == os.getenv("DETECTOR_ADMIN","").lower()

@router.get("/profile")
def profile(request: Request):
    return {"admin":is_admin(request.state.username)}

def research(request):
    if not is_admin(request.state.username):
        raise HTTPException(403,"Administrator access required.")
    study = json.loads((DATA/"evaluation.json").read_text(encoding="utf8"))
    cases = {}
    for entry in study.pop("audit"):
        key = auth.path("reviews",f"{entry['name']}|{entry['state']}|{entry['row']}|{entry['source']}")
        case = cases.setdefault(key,dict(name=f"{entry['name']} · {entry['state']} · row {entry['row']}",source=entry["source"],
                                        id=key.split("/")[-1][:-5],models=[]))
        case["models"].append(entry["model"])
    return study,cases

@router.get("/admin")
def dashboard(request: Request):
    study,cases = research(request)
    reviewed = set(keys("reviews/",10000))
    study["pending"] = [case for key,case in cases.items() if key not in reviewed]
    study["cases"] = len(cases)
    study["accounts"] = len(keys("accounts/",10000))
    study["reports"] = len(keys("history/",10000))
    return study

class Review(BaseModel):
    note: str = Field(min_length=5,max_length=400)

@router.post("/admin/review/{identifier}")
def review(request: Request,identifier: str,data: Review):
    _,cases = research(request)
    key = "reviews/"+identifier+".json"
    if key not in cases or len(data.note.strip())<5:
        raise HTTPException(422,"Select a case and enter a review note.")
    auth.record(key,"create",dict(note=data.note.strip(),reviewer=request.state.username,
                                  reviewed=datetime.now(timezone.utc).isoformat()))
    return {"saved":True}
