import json,unittest,tempfile
from pathlib import Path
from preferences import Profile,save_profile

class Profiles(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path("profile.example.json").read_text())

    def test_scale(self):
        with self.assertRaises(ValueError):
            Profile(**dict(self.data,gpa=11))

    def test_invalid(self):
        for change in [dict(max_usd=-1),dict(ielts=11),dict(citizenship=' '),dict(target="Other")]:
            with self.assertRaises(ValueError): Profile(**dict(self.data,**change))

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            p=save_profile(path,dict(self.data,study="Canada",citizenship="Peru",target="PhD"))
            self.assertEqual(p,Profile.model_validate_json((path/"profile.json").read_text()))

    def test_pdf_reader(self):
        from io import BytesIO
        from pypdf import PdfWriter
        from unittest.mock import patch
        from network import page
        pdf=PdfWriter()
        pdf.add_blank_page(width=200,height=200)
        buf=BytesIO()
        pdf.write(buf)
        with patch("network.download",return_value=(200,"application/pdf",buf.getvalue())):
            self.assertEqual(page("https://example.org/test.pdf")[2],[])
