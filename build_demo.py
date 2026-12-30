"""Build the offline sample from fictional records only."""
import json
from pathlib import Path
from datetime import date
import app


def build():
    demo=dict(profile={"citizenship":"Example"},cap=30,alerts=[],tracking={},rows=[],
              updated="2027-01-08T10:00",leads=[],stages=app.STAGES)
    courses=[
        ("MSc Computer Science","Westbridge Institute","Finland","Preparing"),
        ("MSc Computer Vision","Seabrook University","Spain","Saved"),
        ("MSc Machine Learning","Northpine University","Germany","Untracked"),
        ("MSc Data Science","Eastfield Institute","Belgium","Untracked"),
        ("MSc Software Engineering","Westbridge Institute","Finland","Untracked"),
        ("MSc Artificial Intelligence","Seabrook University","Spain","Untracked")]
    for i,(program,name,country,stage) in enumerate(courses):
        key=str(i)
        if stage!="Untracked": demo["tracking"][key]=dict(stage=stage,note="Ask my referee about availability." if i==0 else "")
        decision=["Funding confirmed · eligibility unresolved"]*2+["Funding unverified"]*3+["Excluded"]
        fields={"decision":decision[i],"admissions":"open","current award":"confirmed · sample" if i<2 else "unverified",
            "application fee":"no application fee" if i==0 else "USD 65" if i==5 else "unverified",
            "MOI":"English-medium study certificate allowed" if i==0 else "Check language requirements",
            "admission_deadline":f"2027-03-{10+i:02}"}
        if i<2: fields.update(scholarship_deadline=f"2027-0{i+1}-24",referee_deadline=f"2027-0{i+1}-28",coverage="Full tuition and living stipend")
        row=dict(key=key,program=program,name=name,country=country,fields=fields,refs=[],reason="Over the USD 30 fee cap",dates=app.timeline(fields,date(2027,1,8)))
        row["score"],row["points"]=app.score(row,dict(max_usd=30,moi=True))
        demo["rows"].append(row)
    demo["leads"]=[dict(kind="PhD",name="Eastfield Institute",country="Belgium",title="Computer Science doctoral funding",checked="2027-01-08",url="",facts={"Funding":"Departmental support available","Admission":"Bachelor entry requires verification"})]
    html=Path("dashboard.html").read_text()
    a=html.index("post=(url,data)")
    b=html.index("let D,",a)
    html=html[:a]+"sample="+json.dumps(demo)+""",
post=async(url,data)=>{if(url==='/track')sample.tracking[data.key]=data;return {ok:true}},
get=async u=>u==='/status'?[false,'Fictional demo · changes reset on reload']:sample
"""+html[b:]
    html=html.replace('<button id=edit>', '<button hidden id=edit>').replace('<button class=dark id=refresh>', '<button hidden class=dark id=refresh>')
    Path("docs/demo.html").write_text(html)


if __name__=="__main__": build()
