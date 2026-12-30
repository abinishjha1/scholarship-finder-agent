from preferences import save_profile
import json, sqlite3, sys, subprocess, threading, webbrowser, os
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path("private")
STAGES=["Untracked","Saved","Preparing","Submitted","Interview","Offered","Closed"]
LOCK=threading.Lock()
progress=""

def read(name):
    p=ROOT/name
    return json.loads(p.read_text()) if p.exists() else {}

def timeline(fields,today):
    dates=[]
    for key in ("scholarship_deadline","admission_deadline","referee_deadline"):
        raw=fields.get(key,"")
        try: day=date.fromisoformat(raw[:10])
        except ValueError: continue
        dates.append(dict(day=str(day),label=key.split("_")[0],past=day<today))
    return dates

def score(row,p):
    f=row["fields"]
    points={"Relevant subject":15,"Current full funding":35 if f.get("current award","").startswith("confirmed") else 0,
            "Open admission":10 if f["admissions"].startswith("open") else 0,
            "Fee within cap":15 if f["application fee"]=="no application fee" or row.get("fee") is not None and row["fee"]<=p["max_usd"] else 0,
            "English evidence":10 if p["moi"] and f["MOI"].startswith("English-medium study certificate allowed") else 0,
            "Reviewed eligibility":15 if f["decision"]=="Eligible" else 0}
    return (0 if f["decision"]=="Excluded" else sum(points.values())),points

def track(key=None,stage=None,note=""):
    db=sqlite3.connect(ROOT/"applications.db")
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS tracker(id TEXT PRIMARY KEY,stage TEXT,note TEXT)")
            if key and stage in STAGES:
                db.execute("INSERT OR REPLACE INTO tracker VALUES(?,?,?)",(key,stage,note[:3000]))
            return {k:dict(stage=s,note=n) for k,s,n in db.execute("SELECT * FROM tracker")}
    finally: db.close()

def payload():
    data=read("programme-checks.json")
    p=read("profile.json")
    today=datetime.now(ZoneInfo("Asia/Kolkata")).date()
    rows=data.get("listings",[]) if p else []
    rows=[r for r in rows if p.get("target","Both") in ("Both",r["degree"])]
    preferred={x.casefold() for x in p.get("countries",[])}
    for row in rows:
        row["score"],row["points"]=score(row,p)
        row["dates"]=timeline(row["fields"],today)
        row["key"]=row["url"]+" | "+row["intake"]+" | "+row["program"]
    pages=read("scout.json").get("pages",{})
    return dict(rows=sorted(rows,key=lambda r:(r["country"].casefold() not in preferred,-r["score"])),alerts=data.get("alerts",[]),
                updated=data.get("generated",""),tracking=track(),stages=STAGES,cap=p.get("max_usd",30),profile=p,
                leads=list(pages.values()),progress=progress)

def scan():
    global progress
    try:
        with open(ROOT/"dashboard-run.log","w") as log:
            for label,args in [("Checking funding portals",["scout.py"]),("Exploring university links",["finder.py","coverage","--live","--budget","12"]),("Refreshing deadlines",["finder.py","dry-run","--validate","--live"])]:
                progress=label
                subprocess.run([sys.executable,*args],stdout=log,stderr=log,check=True,timeout=1200)
        progress="Complete"
    except Exception: progress="Failed · see private/dashboard-run.log"
    finally: LOCK.release()

import socket
import hashlib,base64
from access import launch_key,authorized,secure_folder
from fastapi.exceptions import RequestValidationError
import uvicorn
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field
from preferences import Profile

api=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
allowed=set()
access_key=""
html=Path("dashboard.html").read_text(encoding="utf8")
script=html.split("<script>",1)[1].split("</script>",1)[0]
digest=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()

@api.exception_handler(RequestValidationError)
async def invalid_input(request,exc):
    return Response(status_code=422)

@api.middleware("http")
async def local_only(request:Request,call_next):
    host=request.headers.get("host","")
    origin=request.headers.get("origin")
    write=request.method!="GET"
    if (host not in allowed or (write or origin is not None) and origin!="http://"+host
        or request.headers.get("sec-fetch-site") in ("cross-site","same-site")):
        response=Response(status_code=403)
    elif request.url.path!="/" and not authorized(request.headers.get("authorization",""),access_key):
        response=Response(status_code=401)
    elif write and request.headers.get("content-type","").split(";")[0]!="application/json":
        response=Response(status_code=415)
    elif write and (not request.headers.get("content-length","").isdigit() or
                    int(request.headers["content-length"])>65536):
        response=Response(status_code=413)
    else:
        response=await call_next(request)
    response.headers.update({
        "Cache-Control":"no-store",
        "Content-Security-Policy":f"default-src 'none'; connect-src 'self'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; font-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        "X-Content-Type-Options":"nosniff",
        "Referrer-Policy":"no-referrer",
        "Cross-Origin-Resource-Policy":"same-origin",
        "Cross-Origin-Opener-Policy":"same-origin",
        "X-Frame-Options":"DENY",
    })
    return response

@api.get("/",response_class=HTMLResponse)
def dashboard():
    return html

@api.get("/data")
def data():
    return payload()

@api.get("/status")
def status():
    return [LOCK.locked(),progress]

class Application(BaseModel):
    key:str=Field(min_length=1,max_length=4000)
    stage:str
    note:str=Field(max_length=3000)

@api.post("/track")
def update(entry:Application):
    if entry.stage not in STAGES: raise HTTPException(422)
    track(entry.key,entry.stage,entry.note)
    return {}

@api.post("/profile")
def profile(settings:Profile):
    if not LOCK.acquire(False): raise HTTPException(409)
    try:
        save_profile(ROOT,settings.model_dump())
        subprocess.run([sys.executable,"finder.py","dry-run","--validate"],check=True,timeout=60)
    finally: LOCK.release()
    return {}

@api.post("/refresh")
def refresh():
    global progress
    if not read("profile.json"): raise HTTPException(400)
    if not LOCK.acquire(False): raise HTTPException(409)
    progress="Starting"
    threading.Thread(target=scan,daemon=True).start()
    return {}

def local_server(container=False):
    global access_key
    access_key=launch_key(ROOT)
    allowed.clear()
    sock=socket.socket()
    sock.bind(("0.0.0.0",8765) if container else ("127.0.0.1",0))
    port=sock.getsockname()[1]
    allowed.update({f"127.0.0.1:{port}",f"localhost:{port}"})
    server=uvicorn.Server(uvicorn.Config(api,proxy_headers=False,access_log=False))
    return server,sock,f"http://127.0.0.1:{port}"

if __name__=="__main__":
    os.umask(0o077)
    secure_folder(ROOT)
    if (ROOT/"profile.json").exists():
        subprocess.run([sys.executable,"finder.py","dry-run","--validate"],check=True)
    container="--container" in sys.argv
    server,sock,url=local_server(container)
    print(url," · Unlock with private/access.txt",flush=True)
    if not container and "--test" not in sys.argv:
        threading.Timer(0.5,webbrowser.open,args=(url,)).start()
    server.run(sockets=[sock])
