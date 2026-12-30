import tempfile,unittest,threading
from pathlib import Path
from unittest.mock import patch
import app
from scout import inspect

class UI(unittest.TestCase):
    def test_evidence(self):
        self.assertEqual(set(inspect("Applicants must hold a bachelor degree\nApplication fee $75\nFully funded\nMedium of instruction")),{"Admission","Application fee","Funding","English / MOI"})
    def test_exclusion(self):
        r=dict(fields={"decision":"Excluded","admissions":"open","application fee":"EUR 75","MOI":"?"})
        self.assertEqual(app.score(r,dict(moi=True,max_usd=30))[0],0)
    def test_storage(self):
        with tempfile.TemporaryDirectory() as tmp,patch("app.ROOT",Path(tmp)):
            app.track("a","Saved","notes")
            self.assertEqual(app.track()["a"]["note"],"notes")
