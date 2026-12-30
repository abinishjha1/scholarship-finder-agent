import csv, json, re, sqlite3, os, hashlib, html, argparse
from pathlib import Path
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo
from typing import Literal, Protocol
import httpx
from pydantic import BaseModel, Field
for flag in ("LANGCHAIN_TRACING","LANGCHAIN_TRACING_V2","LANGSMITH_TRACING","LANGSMITH_TRACING_V2"):
    os.environ[flag]="false"
from langgraph.graph import StateGraph, START, END
from network import page, discover

IST=ZoneInfo("Asia/Kolkata")
ROOT=Path("private")
from discovery import SUB, GENERAL, category, title_line
DEG=r"master|m\.?sc|laurea magistrale|máster|mestrado|ph\.?d|doctoral"
STRONG="Strong match"
NEEDS="Needs verification"
OUT="Excluded"


class Record(BaseModel):
    country:str
    program:str
    degree:Literal["Master","PhD"]
    url:str
    checked:str
    intake:str="?"
    award:str="?"
    deadline:str="?"
    scholarship_deadline:str="?"
    admission_deadline:str="?"
    referee_deadline:str="?"
    fee_usd:float|None=None
    timezone:str="?"
    funding:str="?"
    duration:str="?"
    fee:str="?"
    currency:str="?"
    citizenship:str="?"
    entry:str="?"
    direct:str="?"
    gpa:str="?"
    english:str="?"
    evidence:dict[str,str]=Field(default_factory=dict)
    references:list[str]=Field(default_factory=list)
    verified:bool=False
    status:str=NEEDS
    action:str=""
    score:int=0
    ist:str=""

    def key(self):
        parts=[self.country,self.program,self.degree,self.intake,self.award]
        if self.intake=="?" or self.award=="?": parts.append(self.url)
        return " | ".join(" ".join(x.lower().split()) for x in parts)


def extract(country,url,body,checked):
    lines=[" ".join(x.split()) for x in body.splitlines() if x.strip()]
    headings=[i for i,x in enumerate(lines) if len(x)<=200 and re.search(DEG,x,re.I) and re.search(SUB,x,re.I)]
    for i,end in zip(headings,headings[1:]+[len(lines)]):
        line=title_line(lines[i])
        if not line: continue
        # Prefer a formal degree heading over its short page title.
        if re.fullmatch(r"Master['’]s in Computer Science",line,re.I) and any(
            re.match(r"Computer Science, Master of Science",x,re.I) for x in lines):
            continue
        context="\n".join(lines[i:end])[:3500]
        if re.search(r"postdoc|diploma|short course|bachelor.s scholarship",line,re.I): continue

        for degree,pattern in [("Master",r"master|m\.?sc|laurea magistrale|máster|mestrado"),("PhD",r"ph\.?d|doctoral")]:
            if not re.search(pattern,line,re.I): continue
            if degree=="Master" and re.search("phd|doctoral",line,re.I) and re.search("require",line,re.I): continue
            r=Record(country=country,url=url,program=line,degree=degree,checked=checked,
                     evidence={"heading":line,"context":context},references=[url])
            for key,rx in {
                "deadline":r"(?:deadline|applications close)[: ]+([0-9]{4}-\d\d-\d\d(?:T[\d:+Z-]+)?)",
                "intake":r"((?:fall|spring|autumn|winter) 20\d\d)",
                "duration":r"(\d+ (?:years|months))",
                "award":r"^((?:[\w-]+ ){1,5}(?:scholarship|fellowship))$",
                "funding":r"(partial|full tuition(?: \+ stipend)?)",
                "english":r"^([^\n]*(?:IELTS|MOI|English proficiency)[^\n]*)",
                "citizenship":r"^([^\n]*(?:nationalities|citizenship)[^\n]*)",
                "gpa":r"GPA[: ]+(\d+(?:\.\d+)?/\d+)",
                "entry":r"^([^\n]*bachelor[^\n]*)"
            }.items():
                matches=list(re.finditer(rx,context,re.I|re.M))
                if len(matches)==1:
                    setattr(r,key,matches[0][1])
                    r.evidence[key]=matches[0][0]
            fee=re.search(r"application fee[: ]+([A-Z]{3}) (\d+(?:\.\d+)?)",context,re.I)
            if fee: r.currency,r.fee=fee.groups()
            if degree=="PhD" and re.search(r"(?:master['’]?s (?:degree )?(?:is )?required|must hold a master)",context,re.I):
                r.entry="master required"
            yield r


def verify(spec,pages,checked):
    r=Record(**spec["facts"],checked=checked)
    r.verified=False
    r.evidence={}
    r.references=[]
    required={"program","degree","award","intake","deadline","funding","duration","fee","currency","entry","citizenship","gpa","english"}
    if r.degree=="PhD": required.add("direct")
    if r.timezone!="?": required.add("timezone")
    for field,(url,quote) in spec["quotes"].items():
        if quote.strip() and " ".join(quote.split()) in " ".join(pages.get(url,"").split()):
            r.evidence[field]=quote
            r.references.append(url)
        else:
            return None
    r.references=sorted(set(r.references))
    scope=" ".join(r.evidence.get("scope","").casefold().split())
    linked=all(" ".join(x.casefold().split()) in scope for x in (r.program,r.award,r.intake))
    r.verified=linked and required<=spec["quotes"].keys() and r.url in r.references
    return r


def assess(r,p,now):
    blocks=[]
    reject=[]
    if not re.search(SUB,r.program,re.I): reject.append("unrelated")
    if not r.verified: blocks.append("No verified programme-specific award for this intake")
    if r.entry=="master required": reject.append("master required")
    elif r.entry!=p["degree"]+" accepted from "+p["study"]: blocks.append("degree recognition")
    if r.degree=="PhD" and r.direct!="bachelor without master eligible for admission and funding":
        blocks.append("direct admission and funding")
    if r.citizenship not in ("all nationalities",p["citizenship"]): blocks.append("citizenship")
    if r.english=="IELTS mandatory" and not p["ielts"]: reject.append("IELTS required")
    elif not (p["moi"] and r.english=="MOI accepted from "+p["study"]): blocks.append("English/MOI")
    m=re.fullmatch(r"(\d+(?:\.\d+)?)/(\d+)",r.gpa)
    if m and int(m[2])==p["scale"]:
        if float(m[1])>p["gpa"]: reject.append("GPA below minimum")
    else: blocks.append("GPA conversion or minimum")
    if r.funding.lower()=="partial" and not p["show_partial"]: reject.append("partial")
    if r.funding not in ("full tuition","full tuition + stipend"): blocks.append("full tuition")
    if r.fee_usd is not None and r.fee_usd>p["max_usd"]:
        reject.append(f"Application fee USD {r.fee_usd:.2f} exceeds USD {p['max_usd']} cap unless exempt")
    elif r.fee_usd is not None: pass
    elif r.currency!="USD" or not re.fullmatch(r"\d+(?:\.\d+)?",r.fee): blocks.append("fee or USD conversion")
    elif float(r.fee)>p["max_usd"]: reject.append("fee above cap")
    if "?" in (r.duration,r.award,r.intake): blocks.append("intake, award or duration")
    try:
        if len(r.deadline)==10:
            day=date.fromisoformat(r.deadline)
            if day<now.date()-timedelta(days=1): reject.append("expired")
            elif day<=now.date()+timedelta(days=1): blocks.append("confirm cutoff")
        else:
            dt=datetime.fromisoformat(r.deadline)
            if not dt.tzinfo and r.timezone=="UTC": dt=dt.replace(tzinfo=ZoneInfo("UTC"))
            if not dt.tzinfo: raise ValueError()
            r.ist=dt.astimezone(IST).isoformat()
            if dt<=now: reject.append("expired")
    except ValueError: blocks.append("deadline/timezone")
    r.status=OUT if reject else NEEDS if blocks else STRONG
    r.action=", ".join(reject or blocks) or "Review documents and apply manually"
    r.score=4*bool(re.search("computer science",r.program,re.I))+2*("stipend" in r.funding)+(r.fee=="0")+bool(r.ist)
    return r


class History(Protocol):
    def compare(self,rows:list[Record])->dict: ...


class Local:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
        create table if not exists records(id text,data text);
        create table if not exists sends(id text primary key,status text);
        """)
    def compare(self,rows):
        changes={}
        with self.db:
            for r in rows:
                old=self.db.execute("select data from records where id=? order by rowid desc limit 1",(r.key(),)).fetchone()
                data=r.model_dump()
                prev=json.loads(old[0]) if old else {}
                diff=[k for k in data if k != "checked" and data[k]!=prev.get(k)]
                changes[r.key()]="New" if not old else "Changed "+", ".join(diff) if diff else ""
                self.db.execute("insert into records values(?,?)",(r.key(),r.model_dump_json()))
        return changes


def send(db,body):
    key,sender,to=[os.environ[k] for k in ("RESEND_API_KEY","SENDER","RECIPIENT")]
    if not key or not all(re.fullmatch(r"[^\s,;<>@]+@[^\s,;<>@]+",x) for x in (sender,to)): raise ValueError("Check email configuration")
    with db:
        if not db.execute("insert or ignore into sends values(?,?)",(body["key"],"reserved")).rowcount: return "Already reserved"
    httpx.post("https://api.resend.com/emails",headers={"Authorization":"Bearer "+key,"Idempotency-Key":body["key"]},
        json={"from":sender,"to":[to],"subject":"TEST Scholarship Finder Agent","text":body["text"]},timeout=12,trust_env=False).raise_for_status()
    with db: db.execute("update sends set status='accepted' where id=?",(body["key"],))
    return "Accepted"


def load(s):
    s["p"]=json.loads((ROOT/"profile.json").read_text())
    s["sources"]=list(csv.DictReader(Path("sources.csv").read_text().splitlines())) if s["live"] else [{"country":"Demo","url":"https://example.org/demo"}]
    s["pages"],s["countries"],s["errors"],s["links"]={},{},[],[]
    return s


def visit(s,c,u,js=False):
    try:
        final,text,links=page(u,js) if s["live"] else (u,Path("fixtures/call.txt").read_text(),[])
        if not text.strip(): raise ValueError("empty")
        s["pages"][final]=text
        s["countries"][final]=c
        s["links"].extend((c,label,v) for label,v in links if v.startswith("https://"+httpx.URL(final).host+"/"))
    except Exception as e:
        s["errors"].append(f"{c} source unavailable {u} ({type(e).__name__})")


def monitor(s):
    for item in {x["url"]:x for x in s["sources"]}.values(): visit(s,item["country"],item["url"],item.get("js")=="yes")
    s["queries"]=[]
    s["leads"],s["note"]=discover(s["p"]["countries"],s["queries"]) if s["search"] and s["live"] else ([],"Discovery disabled")
    trusted={httpx.URL(x["url"]).host for x in s["sources"]}
    for c,url in s["leads"]:
        if httpx.URL(url).host in trusted:
            s["links"].append((c,url.replace("-"," "),url))
    return s


def filter_links(s):
    s["todo"]={}
    s["audit"]=[]
    for c,label,u in sorted(s["links"],key=lambda x:(
            not bool(re.search(GENERAL,x[1],re.I)),not bool(re.search(SUB,x[1],re.I)))):
        if re.search(GENERAL,label,re.I):
            s["audit"].append([label,u])
        if re.search(SUB+"|scholarship|fellowship",label,re.I) and not re.search("postdoc|undergraduate|bachelor|diploma",label,re.I) and u not in s["pages"]:
            s["todo"][u]=c
    return s


def fetch(s):
    selected=list(s["todo"].items())[:10]
    for u,c in selected: visit(s,c,u)
    if s["live"]:
        (ROOT/"last-pages.json").write_text(json.dumps({k:s[k] for k in ("pages","countries","errors","note","queries","leads","sources")}))
        (ROOT/"audit.json").write_text(json.dumps(dict(queries=s["queries"],general_links=s["audit"],followed=selected,
            titles={u:[x for x in t.splitlines() if re.search(GENERAL,x,re.I) and re.search(DEG,x,re.I)] for u,t in s["pages"].items()}),indent=2))
    return s


def parse(s):
    s["rows"]=[r for u,t in s["pages"].items() for r in extract(s["countries"][u],u,t,s["now"].isoformat())]
    return s


def check(s):
    path=Path("private/reviews.json" if s["live"] else "fixtures/reviews.json")
    for spec in json.loads(path.read_text()) if path.exists() else []:
        r=verify(spec,s["pages"],s["now"].isoformat())
        if r:
            s["rows"]=[x for x in s["rows"] if x.verified or (x.url,x.program,x.degree)!=(r.url,r.program,r.degree)]
            s["rows"].append(r)
        else: s["errors"].append("Evidence missing or changed for "+spec["facts"]["program"]+" — recheck")
    if s["live"]:
        from verification import reject
        s["rows"]=[r for r in s["rows"] if not reject(r.program,r.url,s["pages"].get(r.url,""),r.degree)]
    return s


def rules(s):
    s["rows"]=[assess(r,s["p"],s["now"]) for r in s["rows"]]
    return s


def rank(s):
    unique={}
    for r in sorted(s["rows"],key=lambda x:(x.verified,x.checked)):
        key=r.key()
        if not r.verified and r.award=="?" and r.intake=="?":
            key=(r.country,httpx.URL(r.url).host,r.degree,r.program.casefold())
        if key in unique and not r.verified:
            r.references=sorted(set(r.references+unique[key].references))
        unique[key]=r
    s["rows"]=sorted(unique.values(),key=lambda r:(r.country,r.degree,category(r.program,r.degree),r.status!=STRONG,r.status==OUT,"MOI accepted" not in r.english,-r.score))
    return s


def compare(s):
    history:History=s["store"]
    s["changes"]=history.compare(s["rows"])
    return s


def render(s):
    now=s["now"]
    slot=s["slot"] or ("PM" if s["p"]["slots"][1]<=now.strftime("%H:%M") else "AM")
    rows=s["rows"]
    lines=["Scholarship Finder Agent • "+("LIVE" if s["live"] else "FICTIONAL SAMPLE")+" • "+str(now.date())+" "+slot,s["note"],*s["queries"],f"{len(s['pages'])} distinct pages checked"]
    general=[r for r in rows if category(r.program,r.degree)=="General CS"]
    lines.append(f"General CS masters · {len(general)} listings · {sum(r.status==STRONG for r in general)} verified matches")
    for key,change in s["changes"].items():
        if change.startswith("Changed") and any(r.key()==key and r.status==OUT for r in rows):
            lines.append(key+" now excluded — "+change)
    if not s["pages"]: lines.append("Scan failed")
    elif not s["errors"] and not any(s["changes"].values()): lines.append("No changes in observed records")
    countries=set(s["countries"].values())|{i["country"] for i in s["sources"]}
    if s["live"]: countries.update(s["p"]["countries"])
    for c in sorted(countries):
        group=[r for r in rows if r.country==c]
        count=sum(r.status==STRONG for r in group)
        state=f"{count} verified" if count else "checked, no verified match" if c in s["countries"].values() else "source unavailable" if any(i["country"]==c for i in s["sources"]) else "country not yet checked"
        lines.append("\n"+c+" — "+state)
        for degree in ("Master","PhD"):
            for r in group:
                if r.degree!=degree: continue
                change=s["changes"][r.key()]
                near=now.date().isoformat()<= (r.ist or r.deadline)[:10] <=(now.date()+timedelta(days=14)).isoformat()
                lines.append(category(r.program,r.degree)+" / "+("Funding unverified" if r.status==NEEDS else r.status))
                lines.extend([f"{change} {'Due soon' if near else ''} {degree} · {r.status} · {r.program} ({r.intake})",
                    f"Subject fit {re.search(SUB,r.program,re.I)[0]} | {r.award} {r.funding} {r.duration} | Fee {r.fee} {r.currency} | Deadline {r.deadline} {r.timezone} "+("IST "+r.ist if r.ist else ""),
                    r.action,*r.references])
    lines.extend(s["errors"])
    lines.extend("Checked "+u for u in s["pages"])
    lines.extend("Unverified lead "+c+" "+u for c,u in s["leads"])
    body="\n".join(lines)
    base=ROOT/("live" if s["live"] else "demo")
    base.with_suffix(".txt").write_text(body)
    base.with_suffix(".html").write_text('<meta charset="utf-8"><style>pre{white-space:pre-wrap;font:16px/1.6 system-ui;margin:5%;color:#164045}</style><pre>'+"\n".join('<a href="'+html.escape(x)+'">'+html.escape(x)+'</a>' if x.startswith("https://") else html.escape(x) for x in lines)+"</pre>")
    digest=hashlib.sha256(f"{os.getenv('RECIPIENT','').lower()}|{now.date()}|{slot}".encode()).hexdigest()
    s["digest"]={"key":digest,"text":body}
    return s


def run(live=False,search=False,slot=None):
    store=Local(ROOT/("live.db" if live else "demo.db"))
    graph=StateGraph(dict)
    prev=START
    for fn in (load,monitor,filter_links,fetch,parse,check,rules,rank,compare,render):
        graph.add_node(fn.__name__,fn)
        graph.add_edge(prev,fn.__name__)
        prev=fn.__name__
    graph.add_edge(prev,END)
    return graph.compile().invoke(dict(live=live,search=search,slot=slot,now=datetime.now(IST),store=store))


if __name__=="__main__":
    from access import secure_folder
    secure_folder(ROOT)
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["preview","dry-run","send-test","coverage"])
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--search",action="store_true")
    parser.add_argument("--slot",choices=["AM","PM"])
    parser.add_argument("--budget",type=int,default=25)
    parser.add_argument("--per-host",type=int,default=3)
    parser.add_argument("--supabase",action="store_true")
    parser.add_argument("--ollama",metavar="LOCAL_MODEL")
    parser.add_argument("--validate",action="store_true")
    args=parser.parse_args()
    if args.validate:
        if args.command!="dry-run": parser.error("Use dry-run --validate")
        from verification import refresh
        from coverage_report import worker
        if args.live: refresh(ROOT)
        worker(ROOT,0,3,False)
        raise SystemExit
    if args.command=="coverage":
        from coverage_report import worker
        if not 0<=args.budget<=500 or not 1<=args.per_host<=20: parser.error("Invalid crawl limits")
        worker(ROOT,args.budget if args.live else 0,args.per_host,args.supabase,args.ollama)
        raise SystemExit
    if args.supabase or args.ollama: parser.error("--supabase applies to coverage only")
    if args.command=="send-test" and (args.live or args.slot): parser.error("Test sends use current fixture slot only")
    state=run(args.live,args.search,args.slot)
    print(state["digest"]["text"])
    if args.command=="send-test": print(send(state["store"].db,state["digest"]))
