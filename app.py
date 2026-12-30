from preferences import save_profile
import json, sqlite3, sys, subprocess, threading, webbrowser, os
from datetime import date,datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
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

class Handler(BaseHTTPRequestHandler):
    def reply(self,body,mime="application/json"):
        b=body.encode()
        self.send_response(200)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.headers.get("Host") not in self.server.allowed: return self.send_error(403)
        if self.path=="/": return self.reply(Path("dashboard.html").read_text(),"text/html")
        if self.path=="/data": return self.reply(json.dumps(payload()))
        if self.path=="/status": return self.reply(json.dumps([LOCK.locked(),progress]))
        self.send_error(404)
    def do_POST(self):
        if self.headers.get("Origin")!="http://"+self.headers.get("Host","") or self.headers.get("Host") not in self.server.allowed: return self.send_error(403)
        if self.path=="/profile":
            if not LOCK.acquire(False): return self.send_error(409)
            try:
                length=int(self.headers.get("Content-Length",0))
                if not 0<length<=16000: return self.send_error(400)
                save_profile(ROOT,json.loads(self.rfile.read(length)))
                subprocess.run([sys.executable,"finder.py","dry-run","--validate"],check=True,timeout=60)
            except ValueError: return self.send_error(400)
            except subprocess.SubprocessError: return self.send_error(500)
            finally: LOCK.release()
        elif self.path=="/refresh":
            if not read("profile.json"): return self.send_error(400)
            if LOCK.acquire(False): threading.Thread(target=scan,daemon=True).start()
        elif self.path=="/track":
            d=json.loads(self.rfile.read(min(16000,int(self.headers["Content-Length"]))))
            track(d["key"],d["stage"],d["note"])
        else: return self.send_error(404)
        self.reply("{}")

if __name__=="__main__":
    os.umask(0o077)
    ROOT.mkdir(mode=0o700,exist_ok=True)
    if (ROOT/"profile.json").exists():
        subprocess.run([sys.executable,"finder.py","dry-run","--validate"],check=True)
    container="--container" in sys.argv
    server=ThreadingHTTPServer(("0.0.0.0" if container else "127.0.0.1",8765 if container else 0),Handler)
    server.address="127.0.0.1:"+str(server.server_port)
    server.allowed={server.address,"localhost:"+str(server.server_port)}
    print("http://"+server.address,flush=True)
    if not container and "--test" not in sys.argv: webbrowser.open("http://"+server.address)
    server.serve_forever()
