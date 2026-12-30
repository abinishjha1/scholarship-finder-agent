"""Local read model for the persistent university catalogue."""
from collections import Counter, defaultdict
from datetime import datetime
from html import escape
import json
import re
from catalogue import Catalogue, FUND, belongs
from discovery import category
from network import page


def link(url,label):
    return f'<a href="{escape(url,quote=True)}">{escape(label)}</a>'


def table(headers,rows):
    return '<table><thead><tr>'+''.join('<th>'+escape(x)+'</th>' for x in headers.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'


def related(record,documents):
    """Find explicit mentions without inferring coverage from a domain."""
    title=" ".join(record.program.casefold().split())
    for url,body in documents.items():
        text=" ".join(body.split())
        match=re.search(re.escape(title),text,re.I)
        if match:
            excerpt=text[max(0,match.start()-160):match.end()+220]
            if re.search(FUND,excerpt,re.I):
                yield url,excerpt


def report(store,root,now):
    from finder import extract, verify, assess, STRONG, OUT, IST, rank
    profile=json.loads((root/"profile.json").read_text())
    institutions={d:(country,name) for d,country,name in store.sql("SELECT domain,country,name FROM @institutions ORDER BY country,name")}
    jobs=defaultdict(list)
    for d,url,k,ok,error,due in store.sql("SELECT domain,url,kind,last_ok,error,due FROM @jobs ORDER BY domain,url"):
        jobs[d].append((url,k,ok,error,due))
    current={}
    history=defaultdict(list)
    documents={}
    records=defaultdict(list)
    for d,k,url,body,checked,error,due in store.latest():
        documents[url]=body
        if not error and due>now.timestamp():
            current[url]=body
        if d in institutions and k not in ("directory","sitemap"):
            stamp=datetime.fromtimestamp(checked,IST).isoformat()
            records[d].extend(extract(institutions[d][0],url,body,stamp))
    from verification import validate,reject,UNKNOWN,MISSING,FAILED
    snapshot=root/"validation-pages.json"
    data=json.loads(snapshot.read_text()) if snapshot.exists() else {}
    if data:
        institutions["maiamaster.org"]=("Spain","University of Girona · MAIA consortium")
        institutions["ulb.be"]=("Belgium","Université libre de Bruxelles")
    rejected=set()
    pending=set()
    checks={}
    listings=[]
    for d,group in list(records.items()):
        records[d]=[]
        for r in group:
            why=reject(r.program,r.url,documents[r.url],r.degree)
            if why:
                if why in ("event or thesis defence","general admission notice","institutional call"):
                    rejected.add((r.program,why,r.url))
                else: pending.add((r.program,why,r.url))
            elif r.url not in data:
                records[d].append(r)
    fresh=data and now.timestamp()-snapshot.stat().st_mtime<12*3600
    if fresh: current.update({u:v["body"] for u,v in data.items() if v.get("body")})
    for d,r in validate(data,now):
        if not fresh:
            for key in ("admissions","current award"): r.evidence[key]="cached, recheck required"
        if profile.get("round")!="Non-EU" and "non-EU" in r.evidence.get("admission round",""):
            r.evidence["admission_deadline"]="Check applicable round"
            r.evidence["admission round"]="Non-EU dates hidden pending confirmation"
            r.evidence.pop("non-EU partial or self-funded referee deadline",None)
            r.admission_deadline="?"
        if profile["study"].casefold()!="india" and r.evidence["MOI"].startswith("India listed"):
            r.evidence["MOI"]="Verify your country of study"
        checks[r.url]=r.evidence
        records[d].append(r)
    from verification import MAIA,ULB
    alerts=[]
    for url,name in [(MAIA,"MAIA"),(ULB,"DEAI")]:
        if data and url not in checks:
            alerts.append(name+" missing from validation. Check programme and admission sources.")
        elif url in checks and not checks[url]["current award"].startswith("confirmed"):
            alerts.append(name+" funding needs review. Check intake, deadline and source availability.")
    reviews=root/"reviews.json"
    for spec in json.loads(reviews.read_text()) if reviews.exists() else []:
        r=verify(spec,current,now.isoformat())
        if r and (r.url in checks or not reject(r.program,r.url,current.get(r.url,""),r.degree)):
            for d in institutions:
                if belongs(r.url,d):
                    records[d]=[x for x in records[d] if x.verified or (x.program,x.degree)!=(r.program,r.degree)]
                    records[d].append(r)
    for url,checked,body in store.sql("SELECT url,checked,body FROM @observations ORDER BY checked DESC"):
        if re.search(FUND,body,re.I):
            dates=re.findall(r"(?:deadline|applications close)[: ]+(20\d\d-\d\d-\d\d)",body,re.I)
            for date in dates:
                if date<now.date().isoformat() and date not in history[url]: history[url].append(date)
    digest=list(alerts)
    rows=[]
    items=[]
    counts=Counter()
    totals=Counter()
    success=Counter()
    for d,(country,name) in institutions.items():
        tasks=jobs[d]
        ok=max((x[2] for x in tasks),default=0)
        if any(r.url in checks for r in records[d]): ok=max(ok,int(snapshot.stat().st_mtime))
        failed=sum(bool(x[3]) for x in tasks)
        totals[country]+=1
        success[country]+=bool(ok)
        recs=rank({"rows":[assess(x,profile,now) for x in records[d]]})["rows"]
        verified=sum(x.status==STRONG for x in recs)
        general=sum(category(x.program,x.degree)=="General CS" for x in recs)
        gaps=[]
        if not ok: gaps.append("Unavailable" if failed else "Unvisited")
        if not any(r.url in checks and checks[r.url]["coverage"] not in (MISSING,FAILED) for r in recs) and not any(x[1]=="funding" and x[2] for x in tasks): gaps.append("Funding page missing")
        if not recs: gaps.append("No degree captured")
        if failed: gaps.append(str(failed)+" failed")
        rows.append([escape(country),escape(name),datetime.fromtimestamp(ok,IST).strftime("%d %b %H:%M") if ok else "—",
                     sum(x[4]<=now.timestamp() for x in tasks),general,len(recs),verified," · ".join(gaps) or "—"])
        for r in recs:
            state="Eligible" if r.status==STRONG else "Excluded" if r.status==OUT else "Potential match" if r.verified and r.funding.startswith("full tuition") else "Funding unverified"
            fields=checks.get(r.url,{key:MISSING for key in ("admissions","current award","coverage","application fee","MOI")})
            if fields["current award"].startswith("confirmed") and r.status not in (STRONG,OUT):
                state="Funding confirmed · eligibility unresolved"
            fields["decision"]=state
            listings.append(dict(name=name,country=country,program=r.program,degree=r.degree,url=r.url,
                                 refs=r.references,fields=fields,reason=r.action,fee=r.fee_usd,
                                 intake=r.intake,verified=r.verified))
            counts[state]+=1
            details=[f"{key.replace('_',' ')} — {value}" for key,value in fields.items()]
            if r.status in (OUT,STRONG): details.append(r.action)
            else: details.append("Check personal eligibility" if r.fee=="0" else "Verify eligibility and application fee against the profile cap")
            digest.append("\n".join([f"{country} · {name} · {r.degree} · {state}",r.program,*details,*r.references]))
            detail="<br>".join([*(escape(x) for x in details),*(link(u,"Source "+str(i+1)) for i,u in enumerate(r.references))])
            items.append([escape(name),category(r.program,r.degree),link(r.url,r.program),state,detail])
    (root/"programme-checks.json").write_text(json.dumps(dict(listings=listings,generated=now.isoformat(),alerts=alerts,checks=checks,rejected=sorted(rejected),unvalidated_mentions=sorted(pending)),indent=2,ensure_ascii=False))
    digest.append("Rejected false positives"+"\n"+"\n".join(f"{a} — {b}" for a,b,_ in sorted(rejected)))
    summary=[(escape(c),totals[c],success[c],f"{100*success[c]/totals[c]:.0f}%") for c in totals]
    failures=[(link(u,u),k,escape(err),datetime.fromtimestamp(due,IST).isoformat()) for group in jobs.values() for u,k,_,err,due in group if err]
    leads=[(link(u,label),link(src,"Directory")) for u,src,label in store.sql("SELECT url,source,label FROM @leads")]
    html="""<!doctype html><meta charset="utf-8"><title>Scholarship Finder · Coverage</title>
<style>body{margin:4%;background:#f4f7fa;color:#133045;font:15px/1.5 system-ui}h1{font-size:34px}
table{border-collapse:collapse;width:100%;background:white;margin-bottom:32px}
td,th{padding:10px;text-align:left;border-bottom:1px solid #dae3e7;overflow-wrap:anywhere}
th{background:#173d4e;color:white}a{color:#00695d}input{padding:12px;min-width:270px}</style>
<h1>University coverage</h1>"""
    html+=f'{now:%d %B %Y · %H:%M} IST · {sum(success.values())} of {len(institutions)} registered universities reached · {counts["Eligible"]} verified matches'
    html+="<p>Reached means at least one successful page, including sitemaps. This measures the registry only. Cached leads and funding mentions require review.</p>"
    html+="".join("<p><strong>"+escape(msg)+"</strong></p>" for msg in alerts)
    html+=table("Country|Registered|Reached|Coverage",summary)
    html+='<input placeholder="Filter by name, country or status" oninput="for(const r of document.querySelectorAll(\'tbody tr\'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">'
    html+="<h2>Programmes</h2>"+table("Institution|Track|Official listing|Status|Reason or next step",sorted(items,key=lambda x:x[3]))
    html+="<h2>Rejected false positives</h2>"+table("Mention|Reason",[(link(u,a),escape(b)) for a,b,u in sorted(rejected)])
    html+="<h2>Institutions</h2>"+table("Country|University|Last success IST|Due pages|General CS|All listings|Eligible|Gaps",rows)
    html+="<h2>Failed pages</h2>"+table("Page|Type|Error|Next attempt IST",failures)
    html+="<h2>Directory leads for review</h2>"+table("Candidate|Source",leads)
    html+="<h2>Past deadlines to monitor</h2>"+table("Source|Historical dates",[(link(u,u),", ".join(ds)) for u,ds in history.items()])
    (root/"coverage.html").write_text(html)
    summary_text=f"{sum(success.values())}/{len(institutions)} universities reached, {len(items)} valid programmes, {len(rejected)} rejected false positives, {counts['Eligible']} eligible, {len(failures)} failed pages"
    (root/"coverage.txt").write_text("\n\n".join([now.isoformat(),summary_text,*digest]))
    return summary_text


def worker(root,budget,cap,remote,model=None):
    from catalogue import import_snapshot, local_quotes
    from finder import IST
    store=Catalogue(root/"catalogue.db",remote)
    try:
        store.seed()
        if not remote: import_snapshot(store,root/"last-pages.json")
        evidence={}
        now=lambda:datetime.now(IST)
        for row in store.due(int(now().timestamp()),budget,cap):
            ok=store.process(row,int(now().timestamp()),page)
            print(row[0],ok,flush=True)
            if ok and model and row[2] in ("programme","funding","admission"):
                body=store.sql("SELECT body FROM @observations WHERE url=? ORDER BY checked DESC LIMIT 1",row[0]).fetchone()[0]
                try:
                    evidence[row[0]]=local_quotes(body,model)
                except Exception as exc:
                    print("Local extraction unavailable",type(exc).__name__)
        if model: (root/"suggestions.json").write_text(json.dumps(evidence,indent=2))
        print(report(store,root,now()))
    finally:
        store.db.close()
