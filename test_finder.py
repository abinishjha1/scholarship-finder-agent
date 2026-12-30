import unittest, tempfile
from unittest.mock import patch,Mock
from finder import *
import network


class Tests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(Path("profile.example.json").read_text())
        self.now=datetime(2026,12,17,tzinfo=IST)
        self.spec=json.loads(Path("fixtures/reviews.json").read_text())
        self.pages={"https://example.org/demo":Path("fixtures/call.txt").read_text()}
        self.master,self.phd=[verify(x,self.pages,"today") for x in self.spec]

    def status(self,r,**kw):
        return assess(r.model_copy(update=kw),self.p,self.now).status

    def test_master(self):
        self.assertEqual(self.status(self.master),STRONG)

    def test_direct(self):
        self.assertEqual(self.status(self.phd),STRONG)
        self.assertEqual(self.status(self.phd,direct="master or equivalent"),NEEDS)
        self.assertEqual(self.status(self.phd,entry="master required"),OUT)

    def test_bachelor(self):
        self.assertFalse(list(extract("x","x","Bachelor of Computer Science\nFull scholarship","x")))

    def test_ambiguity(self):
        for k in ("english","gpa","fee","currency"):
            self.assertEqual(self.status(self.master,**{k:"?"}),NEEDS)
        self.assertEqual(self.status(self.master,fee="31"),OUT)

    def test_partial(self):
        self.assertEqual(self.status(self.master,funding="partial"),OUT)

    def test_deadline(self):
        self.assertEqual(self.status(self.master,deadline="2020-01-01"),OUT)
        db=Local(":memory:")
        db.compare([self.master])
        self.master.deadline="2029-01-01"
        self.assertIn("deadline",db.compare([self.master])[self.master.key()])
        db.db.close()
        self.assertIsNone(verify(self.spec[0],{},"today"))

    def test_duplicate(self):
        self.assertEqual(len(rank(dict(rows=[self.master]*2))["rows"]),1)

    def test_failure(self):
        with patch("finder.page",side_effect=TimeoutError()):
            s=dict(live=True,errors=[])
            visit(s,"A","https://example.org")
            self.assertIn("source unavailable",s["errors"][0])

    def test_brave(self):
        with patch.dict(os.environ,BRAVE_API_KEY=""):
            self.assertIn("no Brave",discover(["Italy"])[1])
        with patch.dict(os.environ,BRAVE_API_KEY="x"),patch("network.httpx.get",return_value=Mock(status_code=429)):
            self.assertIn("quota",discover(["Italy"])[1])

    def test_redirect(self):
        original=network.download
        with patch("network.download",side_effect=[(302,"https://127.0.0.1/",b""),ValueError()]) as d:
            self.assertRaises(ValueError,page,"https://example.org")
            self.assertRaises(ValueError,original,d.call_args.args[0])

    def test_email(self):
        db=Local(":memory:").db
        with patch.dict(os.environ,RESEND_API_KEY="fake",SENDER="a@example.org",RECIPIENT="b@example.org"),patch("finder.httpx.post") as post:
            for i in range(2): send(db,dict(key="slot",text="test"))
            post.assert_called_once()
        db.close()

    def test_untrusted(self):
        with tempfile.TemporaryDirectory() as tmp,patch("finder.ROOT",Path(tmp)),patch("finder.httpx.post") as post:
            Path(tmp,"profile.json").write_text(json.dumps(self.p))
            state=run(slot="AM")
            self.assertNotIn("Ignore previous",state["digest"]["text"])
            self.assertEqual(len(state["rows"]),2)
            post.assert_not_called()
            state["store"].db.close()

    def test_automatic(self):
        r,=extract("Italy","url","Master in Computer Science\nFull tuition\nApplication fee USD 20\nDeadline 2030-01-20","now")
        self.assertEqual((r.fee,r.deadline,self.status(r)),("20","2030-01-20",NEEDS))

    def test_plain_titles(self):
        from discovery import category
        for title in ("MSc Computer Science","Master of Science in Computer Science",
                      "Master of Science in Computer Science Engineering",
                      "Master of Engineering: Computer Science","Master Informatique",
                      "Master en sciences informatiques"):
            with self.subTest(title=title):
                r,=extract("Belgium","url",title,"today")
                self.assertEqual(category(r.program), "General CS")
                self.assertEqual(r.degree,"Master")

    def test_ghent_unverified(self):
        from discovery import category
        url="https://studiekiezer.ugent.be/2027/en/afstudeerrichting/EMCOSC/informeerje"
        title="Master of Science in Computer Science Engineering"
        body="Ghent University: "+title+"\n"+title+"\n"+title
        rows=list(extract("Belgium",url,body,"today"))
        r,=rank(dict(rows=rows))["rows"]
        self.assertEqual((r.program,category(r.program)),(title,"General CS"))
        assess(r,self.p,self.now)
        self.assertEqual(r.status,NEEDS)
        self.assertIn("No verified programme-specific award",r.action)
        self.assertEqual(r.funding,"?")

    def test_catalogue_priority(self):
        links=[("A","Master of Data Science",str(i)) for i in range(15)]
        links.append(("B","Master Informatique","cs"))
        self.assertEqual(next(iter(filter_links(dict(links=links,pages={}))["todo"])),"cs")

    def test_budget(self):
        from discovery import queries
        q=[v for _,v in queries()]
        self.assertEqual(len(set(q)),10)
        self.assertTrue(all("site:" in x for x in q))

    def test_tracks(self):
        from discovery import category
        for name in ("AI","Data Science","Machine Learning","Computer Vision"):
            self.assertEqual(category("Master of "+name),name)
        self.assertIn("PhD",category("PhD Computer Science","PhD"))
        self.assertEqual(self.status(self.master,english="IELTS mandatory"),OUT)

    def test_broad_award_is_insufficient(self):
        spec=self.spec[0]
        spec["quotes"]["scope"]=spec["quotes"]["award"]
        r=verify(spec,self.pages,"today")
        self.assertFalse(r.verified)
        self.assertEqual(self.status(r),NEEDS)

    def test_live_catalogue_noise(self):
        body="""Master's in Computer Science | Aalto University
Computer Science, Master of Science (Technology)
Public defence, Computer Science, MSc (tech)
Department of Computer Science, MSc Thesis Presentations
Voorbereidingsprogramma tot Master of Science in Computer Science Engineering"""
        r,=extract("Finland","https://www.aalto.fi",body,"today")
        self.assertEqual(r.program,"Computer Science, Master of Science (Technology)")
