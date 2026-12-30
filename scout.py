import csv,json,re
from pathlib import Path
from datetime import datetime
from catalogue import host,kind
from network import page
from discovery import SUB
from zoneinfo import ZoneInfo

root=Path("private")
patterns={
 "Bachelor entry evidence":r"bachelor.{0,100}(?:ph\.?d|doctoral|directly)|(?:ph\.?d|doctoral).{0,100}bachelor|master.{0,30}not required",
 "Admission":r"admission requirements|eligibility|applicants must|bachelor|undergraduate degree",
 "English / MOI":r"medium of instruction|language of instruction|english proficiency|taught in english|english language|IELTS",
 "Application fee":r"application fee|fee to apply|fee waiver",
 "Funding":r"full funding|fully funded|full tuition|tuition waiver|stipend|scholarships? (?:cover|include|are available)|financial support",
 "Dates":r"application deadline|deadline for|applications (?:will )?open|apply by",
}


def inspect(body):
    lines=[x.strip() for x in body.splitlines() if x.strip()]
    result={}
    for key,pattern in patterns.items():
        for i,line in enumerate(lines):
            if re.search(pattern,line,re.I):
                result[key]=" ".join(lines[i:i+2])[:380]
                break
    return result


def scan(reader=page,limit=24):
    with open("portals.csv") as stream: seeds=list(csv.DictReader(stream))
    queue={x["url"]:x for x in seeds}
    saved=root/"scout.json"
    prior=json.loads(saved.read_text()) if saved.exists() else {}
    found={}
    for i in range(limit):
        if i==len(seeds):
            backlog={u:{"name":row["name"],"kind":row["kind"],"country":row["country"],"url":u}
                     for u,row in prior.get("pending",{}).items() if u not in found and u not in prior.get("pages",{})}
            queue={**backlog,**queue}
            for u,row in prior.get("pending",{}).items():
                if u not in found: queue.setdefault(u,row)
        if not queue: break
        url=next(iter(queue))
        meta=queue.pop(url)
        if url in found: continue
        print(url,flush=True)
        try:
            final,body,links=reader(url)
            if host(final)!=host(url) or not body.strip(): raise ValueError()
            evidence=inspect(body)
            title=next((x for x in body.splitlines() if 4<len(x)<160),meta["name"])
            found[url]={**meta,"title":title,"facts":evidence}
            candidates=[]
            for label,v in links:
                if host(v)!=host(final) or v in found or v in queue or len(v)>400: continue
                if re.search(r"catalogue_(?!en)[a-z]{2}$",v): continue
                role=kind(label,v)
                if role not in ("programme","funding","admission"): continue
                if re.search(r"events?|news|postdoc|undergrad|\.pdf|login|donate",v,re.I): continue
                priority=0 if re.search(SUB+"|phd|doctoral|scholarship|application fee",label,re.I) else 1
                candidates.append((priority,v))
            for _,v in sorted(set(candidates),key=lambda pair:(pair[1] in prior.get("pages",{}),pair))[:5]:
                queue[v]={**meta,"url":v,"via":url}
        except Exception as e:
            found[url]={**meta,"error":type(e).__name__}
    merged=prior.get("pages",{})
    for u,row in found.items():
        row["checked"]=datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()
        merged[u]=row
    pending=dict(list(queue.items())[:300])
    for u,row in sorted(merged.items(),key=lambda pair:pair[1]["checked"]):
        if u not in pending and len(pending)<350: pending[u]=row
    tmp=saved.with_suffix(".tmp")
    tmp.write_text(json.dumps({"pages":merged,"pending":pending},ensure_ascii=False))
    tmp.replace(saved)


if __name__=="__main__":
    from access import secure_folder
    secure_folder(root)
    scan()
