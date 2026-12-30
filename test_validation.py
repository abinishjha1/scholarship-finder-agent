import unittest
from verification import *


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,17,tzinfo=timezone.utc)

    def test_rejected_mentions(self):
        for title,reason in [
            ("Andrius Penkauskas, MSc: Doctoral defence in Computer Science, Kuopio","event or thesis defence"),
            ("Iscrizioni ai master 2026-2027","general admission notice"),
            ("Sostegno alla partecipazione ai bandi MSCA-DN","institutional call")]:
            self.assertEqual(reject(title,"https://example.org/",title+"\nHow to apply\nEligibility","Master"),reason)

    def test_title_only(self):
        self.assertTrue(reject("MSc Computer Science","https://example.org","MSc Computer Science","Master"))

    def test_degree_pages(self):
        data={GHENT:{"body":"Ghent University: Master of Science in Computer Science Engineering\nAdmission requirements\nBachelor"},
              PAGES[1]:{"body":"Master's in Computer Science | Aalto University\nStudy options\nComputer Science, Master of Science (Technology)\nDegree: Master of Science\nHow to apply\nEligibility"},
              PAGES[10]:{"body":"Informatics - Master of Science (M.Sc.) - TUM\nApplication Period\nAdmission Category"}}
        self.assertEqual([d for d,r in validate(data,self.now)],["ugent.be","aalto.fi","tum.de"])

    def test_direct_entry(self):
        title="PhD Computer Science"
        self.assertTrue(reject(title,"",title+"\nApply online\nMaster or equivalent","PhD"))
        self.assertFalse(reject(title,"",title+"\nApply online\nBachelor graduates may apply directly","PhD"))

    def test_deai(self):
        data={ULB:{"body":"DEAI – Erasmus Mundus joint master: Data Engineering and Artificial Intelligence"},
              ADMIT:{"body":"Application procedure. Application form. 2027-2029 DEAI cohort. Grant application start period October 20th, 2026. Deadline for the grant application period January 11th, 2027 (11:00 UTC)"},
              FAQ:{"body":"Are scholarships available? Scholarships cover tuition fees"},
              FUND["ulb.be"]:{"body":"Full DEAI Scholarship. Full coverage of tuition fees. €1,400 per month for 24 months."}}
        def result(when):
            return validate(data,when)[0][1]
        r=result(self.now)
        self.assertIn("confirmed",r.evidence["current award"])
        self.assertFalse(r.verified)
        self.assertEqual(r.evidence["MOI"],MISSING)
        self.assertEqual(result(datetime(2027,1,12,tzinfo=timezone.utc)).evidence["current award"],UNKNOWN)
        data[ADMIT]["body"]=data[ADMIT]["body"].replace("11th","18th")
        self.assertIn("18 Jan 2027",result(self.now).evidence["admissions"])
        data[FAQ]={"error":"timeout"}
        self.assertEqual(result(self.now).evidence["FAQ"],FAILED)
        self.assertEqual(result(self.now).evidence["current award"],UNKNOWN)
        data[FUND["ulb.be"]]={"body":"University scholarships"}
        self.assertEqual(result(self.now).evidence["coverage"],UNKNOWN)

    def test_maia_current_intake(self):
        data={MAIA:{"body":"Erasmus Mundus Joint Master in Medical Image Analysis"},
              MA_ADMIT:{"body":"How to apply Application form Erasmus+ scholarships Application deadline: 19 February Self-funded students from non-EU countries Application deadline: 30 April Course start: September 2027"},
              MA_FUND:{"body":"2027–2029 Full waiver of tuition fees €1,400 per month 24 months"}}
        (_,r),=validate(data,self.now)
        self.assertEqual((r.scholarship_deadline,r.admission_deadline,r.referee_deadline),("2027-02-19","2027-04-30","?"))
        self.assertTrue(r.evidence["current award"].startswith("confirmed"))
        data[MA_FUND]["body"]=data[MA_FUND]["body"].replace("2027–2029","2025–2027")
        self.assertEqual(discover_maia(data,self.now).evidence["current award"],UNKNOWN)
        del data[MA_FUND]
        self.assertEqual(discover_maia(data,self.now).evidence["current award"],MISSING)

    def test_fee_before_unresolved(self):
        from finder import Record,assess,OUT
        p=json.loads(Path("profile.example.json").read_text())
        for fee in ("75","100"):
            r=Record(country="Finland",url=PAGES[1],degree="Master",program="MSc Computer Science",checked="today",currency="EUR",fee=fee)
            dated_fee(r,{ECB:{"body":"""<Cube time="2026-12-16"><Cube currency="USD" rate="1.07"/></Cube>"""}},self.now)
            self.assertEqual(assess(r,p,self.now).status,OUT)

    def test_separate_referee_deadlines(self):
        data={ULB:{"body":"DEAI joint master: Data Engineering and Artificial Intelligence"},
              ADMIT:{"body":"Application procedure Application form 2027-2029 DEAI cohort Grant application start period October 20th, 2026 Deadline for the grant application period January 18th, 2027 (11:00 UTC) Deadline for uploading reference letters January 25th, 2027 Self-funded and partial grant application start period Deadline for the self-funded and partial grant application period (NON EU Countries) May 15th, 2027 Deadline for uploading reference letters (NON EU Countries) May 20th, 2027"}}
        (_,r),=validate(data,self.now)
        self.assertEqual((r.scholarship_deadline,r.admission_deadline,r.referee_deadline),("2027-01-18T11:00:00+00:00","2027-05-15","2027-01-25"))
        self.assertEqual(r.evidence["non-EU partial or self-funded referee deadline"],"2027-05-20")
