"""Private Vercel Blob records in production, local SQLite during development."""
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr

from app.db import DATA

router = APIRouter(prefix="/api/auth")
database = DATA / "accounts.sqlite"
cookie = "detector_session"
lifetime = 24 * 60 * 60

class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,32}$")
    password: SecretStr = Field(min_length=12, max_length=128)


def record(key, action="read", value=None):
    if os.getenv("VERCEL"):
        from vercel.blob import sync as blob
        from vercel.blob.errors import BlobError, BlobNotFoundError
        try:
            if action == "delete":
                blob.delete_blob(key)
            elif action == "create":
                blob.put_blob(key, json.dumps(value).encode(), access="private",
                              allow_overwrite=False, add_random_suffix=False)
            else:
                return json.loads(blob.get_blob(key, access="private").body)
        except BlobNotFoundError:
            return None
        except BlobError:
            if action == "create" and record(key):
                raise HTTPException(409, "Choose another username.")
            raise HTTPException(503, "Account storage is unavailable. Try again shortly.")
        return None

    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS records (key TEXT PRIMARY KEY, value TEXT)")
        if action == "delete":
            db.execute("DELETE FROM records WHERE key=?", (key,))
        elif action == "create":
            try:
                db.execute("INSERT INTO records VALUES (?,?)", (key,json.dumps(value)))
            except sqlite3.IntegrityError:
                raise HTTPException(409, "Choose another username.")
        else:
            row = db.execute("SELECT value FROM records WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None


def path(group, identifier):
    return group + "/" + hashlib.sha256(identifier.encode()).hexdigest() + ".json"


def password_hash(password, salt):
    return hashlib.scrypt(password.get_secret_value().encode(), salt=bytes.fromhex(salt),
                          n=2**15, r=8, p=3, maxmem=64*1024*1024).hex()


def sign_in(username, request, response):
    token = secrets.token_urlsafe(32)
    record(path("sessions",token), "create", {"username":username,"expires":time.time()+lifetime})
    response.set_cookie(cookie, token, max_age=lifetime, httponly=True,
                        secure=bool(os.getenv("VERCEL")) or request.url.scheme=="https", samesite="lax")
    return {"username": username}


@router.post("/signup",status_code=201)
def signup(data: Credentials, request: Request, response: Response):
    salt = secrets.token_hex(16)
    account = {"username":data.username, "salt":salt, "digest":password_hash(data.password,salt)}
    record(path("accounts",data.username.lower()),"create",account)
    return sign_in(data.username,request,response)


@router.post("/login")
def login(data: Credentials, request: Request, response: Response):
    account = record(path("accounts",data.username.lower()))
    salt = account["salt"] if account else secrets.token_hex(16)
    digest = password_hash(data.password,salt)
    if not account or not secrets.compare_digest(account["digest"],digest):
        raise HTTPException(401,"Incorrect username or password.")
    return sign_in(account["username"],request,response)


@router.get("/session")
def session(request: Request):
    token = request.cookies.get(cookie)
    if token:
        key = path("sessions",token)
        entry = record(key)
        if entry and entry["expires"] > time.time():
            return {"username":entry["username"]}
        if entry:
            record(key,"delete")
    return {"username":None}


@router.post("/logout")
def logout(request: Request,response: Response):
    token = request.cookies.get(cookie)
    if token:
        record(path("sessions",token),"delete")
    response.delete_cookie(cookie)
    return {"username":None}
