from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from app import db
from app.checks import ugc, aishe, domain, autonomy, claims
from app import reports
from app.matching import hostname, suggestions, normalize
from app.verdict import decide
from app.checks import directory
from app.assessment import Assessment, assess, read_qr
from app.auth import router as account_routes, session
from fastapi.responses import JSONResponse, FileResponse
from starlette.concurrency import run_in_threadpool

app = FastAPI(title="CampusCheck")
app.include_router(account_routes)
app.include_router(reports.router)

@app.middleware("http")
async def require_account(request: Request, call_next):
    path = request.url.path
    if path in ("/accounts.js", "/style.css", "/campus.png", "/scene.js", "/app.js"):
        return await call_next(request)
    if path.startswith("/api/auth/"):
        if request.method == "POST" and request.headers.get("x-detector") != "account":
            return JSONResponse({"detail":"Use the account form."},status_code=403)
        response = await call_next(request)
        # FastAPI validation details can contain submitted passwords.
        if response.status_code == 422:
            response = JSONResponse({"detail":"Check the username and password requirements."},status_code=422)
    else:
        try:
            user = await run_in_threadpool(session, request)
        except HTTPException as exc:
            return JSONResponse({"detail":exc.detail},status_code=exc.status_code)
        if user["username"]:
            request.state.username = user["username"]
            response = await call_next(request)
        elif path in ("/", "/index.html") and request.method in ("GET","HEAD"):
            response = FileResponse(db.ROOT / "frontend" / "login.html")
        else:
            response = JSONResponse({"detail":"Log in to use the detector."},status_code=401)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Cookie"
    return response

@app.get("/api/coverage")
def coverage():
    data = {key:dict(count=len(rows), fetched=rows[0]["fetched"], source=db.SOURCES[key])
            for key,rows in db.tables.items()}
    for code,label in (("C","Colleges"),("S","Standalone institutes")):
        data[code] = dict(count=directory.counts[code],fetched="2026-12-13",
                          source=[label+" · AISHE 2022–23",directory.links[code]])
    data["autonomy"] = dict(count=len(autonomy.rows),fetched=autonomy.rows[0]["fetched"],source=autonomy.source)
    return data

@app.get("/api/verify")
def verify(q: str = Query(min_length=2,max_length=300)):
    query = q.strip()
    if not any(c.isalpha() for c in query) or any(c in query for c in ("--", ";", "=")) and "://" not in query:
        raise HTTPException(422, "Enter an institution name, AISHE code or public website.")
    if query.upper().startswith("U-"):
        entries = [r for r in db.tables["aishe"] if r["code"]==query.upper()]
        if len(entries)==1:
            entry = entries[0]
            query = entry["name"]
            if entry["host"]:
                candidates = db.lookup("ugc","",entry["host"])
                if len(candidates)==1 and candidates[0]["normalized"] == normalize(entry["name"].split(",")[0]):
                    query = candidates[0]["name"]
    host = hostname(query)
    if len(query)<2 or (not host and ("://" in query or "/" in query or ("." in query and " " not in query))):
        raise HTTPException(422, "Enter an institution name or a valid public website.")
    records = db.lookup("ugc",query,host)
    record = records[0] if len(records)==1 else None
    name = record["name"] if record else query
    warnings = db.lookup("warnings",name) if not host or record else []
    recognition, warning = ugc.check(records,warnings)
    if host and not record:
        warning["evidence"] = "The warning list requires a name. The website has no unique UGC match."
    identity, survey = aishe.check(name,host,record)
    if not records and not survey:
        extra, survey = directory.find(query,host)
        if extra:
            identity = extra
            name = survey["name"]
    verdict, reason = decide(recognition,warning,identity,bool(records))
    choices = []
    college = autonomy.lookup(query,survey) if not records and not warnings else None
    if college:
        recognition = college
        if survey:
            name = autonomy.campuses.get(survey["code"],name)
        if college["status"]=="pass":
            verdict = "Genuine"
            reason = "UGC lists this autonomous college for the current academic year. Verify programme approval separately."
        else:
            reason = "The published period does not confirm current autonomy. Check for a renewal."
        if survey and survey["code"]=="C-16811" and "puttur" not in normalize(query) and not host and query.upper()!="C-16811":
            choices = ["St Philomena’s College, Mysuru"]
    elif not host and not records and not warnings and not survey:
        match = ugc.iipm_match(query)
        if match:
            recognition = ugc.iipm_record(match=="ambiguous")
            reason = recognition["evidence"]
            if match=="ambiguous":
                choices = ugc.IIPM_CHOICES
                reason = "Several institutions use IIPM. Choose one below. " + reason
            else:
                verdict = "Likely Fake"
                name = ugc.IIPM + ", New Delhi"
                reason += " This historical notice is separate from the February 2026 list."
        elif normalize(query) in ("st philomena s college","st philomenas college","saint philomena s college","saint philomenas college"):
            choices = ["St Philomena College, Puttur","St Philomena’s College, Mysuru"]
            reason = "Choose the campus to match its AISHE record."
        else:
            choices = suggestions(query,db.names)
    website = host or (record or {}).get("host") or (survey or {}).get("host","")
    similar = claims.lookalike(host.removeprefix("www.")) if host and not records and not survey else None
    if host and not record and not survey:
        website = ""
        reason = "No registered host match. Try the full institution name."
    return dict(name=name, verdict=verdict, reason=reason, checks=[recognition,warning,identity],
                suggestions=choices,similar_host=similar,
                website=website, year=(survey or {}).get("year"), fetched=db.tables["ugc"][0]["fetched"])

@app.get("/api/domain")
def website(q: str = Query(min_length=2,max_length=300)):
    info = verify(q)
    return domain.check(info["website"],info["year"])

@app.post("/api/assess")
def assessment(data: Assessment, request: Request):
    report = assess(data, verify(data.q))
    if data.save:
        try:
            report["report_id"] = reports.save(request.state.username,report,data)
        except HTTPException as exc:
            if exc.status_code != 503:
                raise
            report["report_id"] = None
    return report

app.post("/api/qr")(read_qr)
app.mount("/",StaticFiles(directory=db.ROOT/"frontend",html=True),name="web")
