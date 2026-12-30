import json,re
from pathlib import Path
from network import page

ULB="https://deai.ulb.be/"
TUM="https://www.tum.de/en/studies/degree-programs/detail/"
AALTO="https://www.aalto.fi/en/"
GHENT="https://studiekiezer.ugent.be/2027/en/afstudeerrichting/EMCOSC/informeerje"
FUND={
"ugent.be":"https://www.ugent.be/en/research/funding/globalsouth/master-mind/overview.htm",
"aalto.fi":AALTO+"admission-services/scholarships-and-tuition-fees",
"tum.de":"https://www.tum.de/en/studies/fees/tuition/scholarships-and-waivers",
"ulb.be":ULB+"home/students/tuition-fees-scholarships/"}
FAQ=ULB+"home/learn-more-deai/faq/"
ADMIT=ULB+"home/students/admission/"
PAGES=[GHENT,AALTO+"study-options/computer-science-master-of-science-technology",
       AALTO+"study-options/data-science-ict-innovation",ULB,FAQ,ADMIT,*FUND.values(),
       *[TUM+x+"-master-of-science-msc" for x in ("informatics","informatics-games-engineering","ai-in-biomedicine","mathematics-in-data-science","software-engineering")]]


def refresh(root,only=None):
    data=json.loads((root/"validation-pages.json").read_text()) if only else {}
    for u in only or PAGES:
        try:
            final,body,links=page(u)
            if final.split('/')[2]!=u.split('/')[2]: raise ValueError()
            data[u]=dict(body=body,final=final)
        except Exception as e:
            data[u]=dict(error=type(e).__name__)
        print(u,data[u].get("error","ok"),flush=True)
    temp=root/"validation-pages.tmp"
    temp.write_text(json.dumps(data))
    temp.replace(root/"validation-pages.json")
MANUAL=ULB+"files/application_manual_deai.pdf"
EXTRA=[MANUAL,AALTO+"admission-services/apply-to-masters-programmes",AALTO+"admission-services/language-requirements-in-masters-admissions","https://masterschool.28digital.eu/admissions/fees","https://www.ugent.be/prospect/en/administration/application/application-degree/apply.htm"]
PAGES.extend(EXTRA)

from datetime import datetime,timezone
from urllib.parse import urlsplit
from discovery import SUB

UNKNOWN="checked but unverified"
MISSING="not checked"
FAILED="source unavailable"


def reject(title,url,body,level):
    if re.search(r"defen[cs]e|thesis|seminar|webinar|/events/|tapahtuma|dissertation|public lecture",title+" "+url,re.I):
        return "event or thesis defence"
    if re.search(r"^iscrizioni|general admissions|admissions notice",title,re.I):
        return "general admission notice"
    if re.search(r"bandi|msca-dn|institutional call|call for proposals",title,re.I):
        return "institutional call"
    if level=="PhD" and not re.search(r"bachelor.{0,60}(?:direct entry|direct admission|without (?:a )?master|may apply directly)",body,re.I):
        return "no explicit direct bachelor entry"
    if re.search(r"\b(?:notice|invitation|conference|symposium|presentation|colloquium|workshop|career fair|vacancy|open day|proposals?)\b",title,re.I):
        return "event or institutional notice"
    if re.search(r"/(?:news|calendar|events?|research|scholarships?)/",url,re.I) and not re.search(r"call for applications.{0,100}(?:master|phd)",body[:350],re.I):
        return "not a degree or admissions page"
    if not re.search(SUB,title,re.I) or not re.search(r"\b(master\w*|m\.?sc|ph\.?d|doctoral|laurea magistrale|máster|mestrado)\b",title,re.I):
        return "missing named degree and level"
    if not any(title.casefold() in line.casefold() for line in body.splitlines()[:5]):
        return "secondary mention, not the page degree"
    if not re.search(r"admission requirements|application period|how to apply|application procedure|apply online|applications? (?:are )?open",body,re.I):
        return "no applicant-facing admission route"
    if not re.search(r"bachelor|eligibility|admission category|apply online|application form|admission on the basis",body,re.I):
        return "no entry conditions or application method"
    return ""


def status(data,url):
    if url not in data: return MISSING
    if not data[url].get("body"): return FAILED
    return UNKNOWN


def validate(data,now):
    from finder import Record
    def text(u): return " ".join(data.get(u,{}).get("body","").split())
    results=[]
    for u in [GHENT,PAGES[1],PAGES[2],ULB,*PAGES[10:15]]:
        body=data.get(u,{}).get("body","")
        if not body: continue
        domain=".".join(urlsplit(u).hostname.split(".")[-2:])
        title=body.splitlines()[0].replace("Ghent University: ","").removesuffix(" - TUM")
        if domain=="aalto.fi":
            if "Degree: Master of Science" not in text(u): continue
            title=body.splitlines()[2]
            if "Master" not in title: title+=", Master of Science (Technology)"
        admission=ADMIT if u==ULB else u
        funding=EXTRA[3] if u==PAGES[2] else FUND[domain]
        context=body+"\n"+text(admission)
        if u==PAGES[2] and "Data Science - ICT Innovation" in body[:120]:
            context=title+"\n"+context
        if reject(title,u,context,"Master"): continue
        country={"ugent.be":"Belgium","aalto.fi":"Finland","tum.de":"Germany","ulb.be":"Belgium"}[domain]
        refs=list(dict.fromkeys([u,admission,funding]))
        fields={"admissions":status(data,admission),"current award":status(data,funding),
                "coverage":status(data,funding),"application fee":UNKNOWN,"MOI":UNKNOWN}
        if domain=="tum.de":
            periods=re.search(r"Application Period (.*?) Admission Category",text(u))
            if periods: fields["admissions"]=UNKNOWN+" · "+periods[1][:150]
        if u==GHENT:
            refs.append(EXTRA[4])
            fields["application fee"]="no application fee" if "no application fee" in text(EXTRA[4]) else status(data,EXTRA[4])
        if domain=="aalto.fi":
            m=re.search(r"Application period: (\d+ \w+ \d{4}) – (\d+ \w+ \d{4})",text(u))
            if m:
                start,end=[datetime.strptime(x,"%d %b %Y").date() for x in m.groups()]
                fields["admission_deadline"]=end.isoformat()
                day=now.astimezone(__import__("zoneinfo").ZoneInfo("Europe/Helsinki")).date()
                fields["admissions"]=("open" if start<day<end else "closed" if day>end else "upcoming" if day<start else UNKNOWN)+" · "+m[0]
            if u==PAGES[1]:
                refs.extend(EXTRA[1:3])
                fields["application fee"]="EUR 100 unless exempt" if "€100 application fee" in text(EXTRA[1]) else status(data,EXTRA[1])
                fields["MOI"]="India listed, residence and at least half the degree in English required, institution eligibility unverified" if all(x in text(EXTRA[2]) for x in ("India,","one half of the degree","require residence")) else status(data,EXTRA[2])
            else:
                fields["application fee"]="EUR 75" if "application fee of 75 EUR" in text(funding) else status(data,funding)
        if u==ULB:
            refs.extend([FAQ,MANUAL])
            a,f,q=text(ADMIT),text(funding),text(FAQ)
            fields["MOI"]="English-medium study certificate allowed by manual, confirm current B2 requirements" if "studies in English" in text(MANUAL) and "certificate) from your university" in text(MANUAL) else status(data,MANUAL)
            fields["FAQ"]=status(data,FAQ)
            if "Are scholarships available?" in q and "cover tuition fees" in q:
                fields["FAQ"]="scholarships include tuition"
            fields["coverage"]=UNKNOWN if f else status(data,funding)
            if all(x in f for x in ("Full DEAI Scholarship","Full coverage of tuition fees","€1,400","24 months")):
                fields["coverage"]="Full tuition + EUR 1,400/month up to 24 months"
                if "Partial DEAI Scholarship" in f and "Full coverage of all DEAI participation costs" in f:
                    fields["coverage"]+=". Partial route covers tuition only"
            match=re.search(r"Deadline for the grant application period (\w+ \d{1,2})(?:st|nd|rd|th)?, (2027) \((\d{2}:\d{2}) UTC\)",a)
            if match and "2027-2029 DEAI cohort" in a and "Grant application start period October 20th, 2026" in a:
                from zoneinfo import ZoneInfo
                deadline=datetime.strptime(" ".join(match.groups()),"%B %d %Y %H:%M").replace(tzinfo=timezone.utc)
                utc=now.astimezone(timezone.utc)
                state="open" if datetime(2026,10,21,tzinfo=timezone.utc)<=utc<deadline else "closed" if utc>=deadline else UNKNOWN
                fields["admissions"]=state+deadline.strftime(" · full grant deadline %d %b %Y %H:%M UTC / ")+deadline.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%H:%M IST")
                if state=="open" and fields["coverage"].startswith("Full tuition") and fields["FAQ"]=="scholarships include tuition":
                    fields["current award"]="confirmed · 2027–29 full grant competition"
        r=Record(country=country,program=title,degree="Master",url=u,checked=now.isoformat(),references=refs,evidence=fields)
        fields=r.evidence
        r.admission_deadline=fields.get("admission_deadline","?")
        if u==ULB and "2027-2029 DEAI cohort" in a:
            grant,_,other=a.partition("Self-funded and partial grant application start period")
            r.referee_deadline=date_after("Deadline for uploading reference letters",grant)
            r.admission_deadline=date_after(r"Deadline for the self-funded and partial grant application period \(NON EU Countries\)",other)
            fields["admission round"]="non-EU self-funded or partial grant"
            fields["referee round"]="full grant"
            fields["non-EU partial or self-funded referee deadline"]=date_after(r"Deadline for uploading reference letters(?: \(NON EU Countries\))?",other.partition("(EU Countries)")[0])
            if match and "Grant application start period October 20th, 2026" in a:
                r.scholarship_deadline=deadline.isoformat()
        if u==GHENT and fields["application fee"]=="no application fee":
            r.fee="0"
            r.currency="USD"
        if fields["application fee"].startswith("EUR "):
            r.fee=fields["application fee"].split()[1]
            r.currency="EUR"
        if fields["current award"].startswith("confirmed"):
            r.intake="2027–29"
            r.award="Full DEAI Scholarship"
            r.funding="full tuition + stipend"
            r.duration="up to 24 months"
            r.deadline=deadline.isoformat()
            r.timezone="UTC"
        dated_fee(r,data,now)
        add_dates(r)
        results.append((domain,r))
    maia=discover_maia(data,now)
    if maia: results.append(("maiamaster.org",maia))
    return results

MAIA="https://maiamaster.org/"
MA_ADMIT=MAIA+"admission/"
MA_FUND=MA_ADMIT+"fees-grants/"
ECB="https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
PAGES.extend([MAIA,MA_ADMIT,MA_FUND,ECB])


def dated_fee(r,data,now):
    if r.currency!="EUR": return
    from xml.etree import ElementTree
    from decimal import Decimal
    body=data.get(ECB,{}).get("body","")
    if not body or "<!DOCTYPE" in body.upper(): return
    try:
        root=ElementTree.fromstring(body)
        for node in root.iter():
            if "time" not in node.attrib: continue
            stamp=node.attrib["time"]
            age=(now.date()-datetime.fromisoformat(stamp).date()).days
            for child in node:
                if child.get("currency")=="USD" and 0<=age<=7:
                    rate=Decimal(child.get("rate"))
                    if not rate.is_finite() or rate<=0: return
                    r.fee_usd=float(rate*Decimal(r.fee))
                    r.evidence["conversion"]=f"USD {r.fee_usd:.2f} at ECB {rate} on {stamp}"
                    r.references.append(ECB)
                    return
    except (ElementTree.ParseError,ValueError,ArithmeticError,TypeError):
        return


def date_after(label,text):
    hit=re.search(label+r" ([A-Za-z]+) (\d{1,2})(?:st|nd|rd|th)?, (20\d\d)",text,re.I)
    if hit:
        try: return datetime.strptime(" ".join(hit.groups()),"%B %d %Y").date().isoformat()
        except ValueError: pass
    return "?"


def add_dates(r):
    for key in ("scholarship_deadline","admission_deadline","referee_deadline"):
        value=getattr(r,key)
        r.evidence[key]=value if value!="?" else UNKNOWN


def discover_maia(data,now):
    from finder import Record
    home,admission,fund=[" ".join(data.get(url,{}).get("body","").split()) for url in (MAIA,MA_ADMIT,MA_FUND)]
    title="Erasmus Mundus Joint Master in Medical Image Analysis"
    if title.casefold() not in home.casefold() or reject(title,MAIA,home+"\n"+admission,"Master"): return
    fields={"admissions":status(data,MA_ADMIT),"current award":status(data,MA_FUND),
            "coverage":status(data,MA_FUND),"application fee":UNKNOWN,"MOI":UNKNOWN}
    r=Record(country="Spain",program=title,degree="Master",url=MAIA,checked=now.isoformat(),
             references=[MAIA,MA_ADMIT,MA_FUND],evidence=fields)
    fields=r.evidence
    intake=re.search(r"Course start:? September (20\d\d)",admission,re.I)
    if intake:
        year=int(intake[1])
        r.intake=f"{year}–{year+2}"
        for key,label in [("scholarship_deadline",r"Erasmus\+ scholarships"),("admission_deadline","Self-funded students from non-EU countries")]:
            hit=re.search(label+r".{0,80}?Application deadline:? (\d{1,2} [A-Za-z]+)(?: (20\d\d))?",admission,re.I)
            if hit and (not hit[2] or int(hit[2])==year):
                try: setattr(r,key,datetime.strptime(f"{hit[1]} {year}","%d %B %Y").date().isoformat())
                except ValueError: pass
        fields["admission round"]="non-EU self-funded"
        fields["date basis"]="September course start year, no cutoff time stated"
        if re.search(fr"{year}\s*[–-]\s*{year+2}",fund) and all(x in fund for x in ("Full waiver of tuition fees","€1,400","24 months")):
            fields["coverage"]="Full tuition + EUR 1,400/month up to 24 months"
            r.award="Erasmus Mundus Joint Master scholarship"
            r.funding="full tuition + stipend"
            if r.scholarship_deadline>now.date().isoformat() and r.scholarship_deadline!="?":
                fields["current award"]="confirmed · "+r.intake+" competition"
                if "APPLICATIONS NOW OPEN" in home.upper():
                    fields["admissions"]="open · scholarship round"
    if "Two referees" in admission:
        fields["references"]="Two referees required, separate cutoff unverified"
    add_dates(r)
    return r
