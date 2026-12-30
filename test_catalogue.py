import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from catalogue import Catalogue,kind,HOUR
from coverage_report import report, related
from finder import IST,datetime,extract
from network import page


class Tests(unittest.TestCase):
    def setUp(self):
        self.c=Catalogue(":memory:")
        self.addCleanup(self.c.db.close)
        self.c.seed()
        self.now=1800000000

    def test_registry(self):
        self.c.seed()
        rows=self.c.due(self.now,200,1)
        self.assertEqual(len(rows),len({row[1] for row in rows}))
        self.assertGreaterEqual(len(rows),44)
        self.assertEqual(len(self.c.due(self.now,3,1)),3)

    def test_retry_and_recovery(self):
        row=self.c.due(self.now,1,1)[0]
        def fail(url): raise TimeoutError()
        self.assertFalse(self.c.process(row,self.now,fail))
        self.assertNotIn(row,self.c.due(self.now+HOUR,500,20))
        self.assertIn(row,self.c.due(self.now+2*HOUR,500,20))
        self.assertTrue(self.c.process(row,self.now+2*HOUR,lambda u:(u,"MSc Computer Science",[])))
        self.assertEqual(self.c.latest()[0][5],"")

    def test_xml(self):
        xml=b'<urlset xmlns="urn:sitemap"><url><loc>https://uni.edu/msc-computer-science</loc></url></urlset>'
        with patch("network.download",return_value=(200,"application/xml",xml)):
            self.assertEqual(page("https://uni.edu/sitemap.xml")[2][0][0],"https://uni.edu/msc-computer-science")

    def test_trust(self):
        row=self.c.due(self.now,1,1)[0]
        self.c.process(row,self.now,lambda u:(u,"page",[("Scholarship","https://evil.example/funding"),("Funding",u+"/funding")]))
        self.assertEqual(self.c.sql("SELECT url FROM @jobs WHERE source=?",row[0]).fetchall(),[(row[0]+"/funding",)])

    def test_languages(self):
        for title in ("Master Informatik","Laurea magistrale in Informatica","Máster en Ingeniería Informática","Mestrado em Ciência da Computação"):
            r,=extract("X","https://example.org",title,"today")
            self.assertEqual(r.degree,"Master")

    def test_scope(self):
        r,=extract("X","https://example.org","Master Informatik","today")
        self.assertFalse(list(related(r,{"x":"Scholarships available"})))
        self.assertTrue(list(related(r,{"x":"Master Informatik scholarship"})))
        self.assertFalse(r.verified)

    def test_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"profile.json").write_bytes(Path("profile.example.json").read_bytes())
            row=self.c.due(self.now,1,1)[0]
            self.c.process(row,self.now,lambda u:(u,"MSc Computer Science <script>",[]))
            summary=report(self.c,root,datetime.fromtimestamp(self.now,IST))
            self.assertIn("0 eligible",summary)
            self.assertNotIn("<script>",(root/"coverage.html").read_text())

    def test_local_quotes(self):
        from catalogue import local_quotes
        with patch("httpx.post") as post:
            post.return_value.json.return_value={"response":'{"quotes":["Full tuition","invented scholarship"]}'}
            self.assertEqual(local_quotes("Full tuition available","local"),["Full tuition"])
            self.assertEqual(post.call_args.args[0],"http://127.0.0.1:11434/api/generate")

    def test_persistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"queue.db"
            c=Catalogue(path)
            c.seed()
            row=c.due(self.now,1,1)[0]
            c.process(row,self.now,lambda u:(u,"Programme",[]))
            c.db.close()
            c=Catalogue(path)
            c.seed()
            self.assertEqual(len(c.latest()),1)
            self.assertNotIn(row,c.due(self.now,500,20))
            c.db.close()
