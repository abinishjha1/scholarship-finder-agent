import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from access import launch_key


class AccessTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)/"private"
        self.key=launch_key(self.root)
        config=patch.multiple(app,ROOT=self.root,access_key=self.key,allowed={"testserver"})
        config.start()
        self.addCleanup(config.stop)
        self.client=TestClient(app.api)
        self.addCleanup(self.client.close)
        self.headers={"authorization":"Bearer "+self.key,"origin":"http://testserver"}

    def test_private_routes(self):
        for path in ("/data","/status","/private/access.txt","/private/profile.json"):
            self.assertEqual(self.client.get(path).status_code,401)
        for path in ("/track","/refresh","/profile"):
            self.assertEqual(self.client.post(path,headers={"origin":"http://testserver"},json={}).status_code,401)

    def test_origin(self):
        for field,value in (("host","example.org"),("origin","https://example.org"),("sec-fetch-site","cross-site")):
            self.assertEqual(self.client.get("/data",headers={**self.headers,field:value}).status_code,403)

    def test_private_notes(self):
        entry=dict(key="fixture",stage="Saved",note="fictional private note")
        self.assertEqual(self.client.post("/track",headers=self.headers,json=entry).status_code,200)
        self.assertIn(entry["note"],self.client.get("/data",headers=self.headers).text)
        with TestClient(app.api) as other:
            self.assertEqual(other.get("/data").status_code,401)
            shell=other.get("/")
            self.assertNotIn(self.key,shell.text)
            self.assertNotIn(entry["note"],shell.text)
            self.assertEqual(shell.headers["cache-control"],"no-store")
            self.assertIn("script-src 'sha256-",shell.headers["content-security-policy"])

    def test_rotate(self):
        with patch.object(app,"access_key",launch_key(self.root)):
            self.assertEqual(self.client.get("/data",headers=self.headers).status_code,401)

    def test_bad_request(self):
        r=self.client.post("/profile",headers=self.headers,json={"extra":"sensitive"})
        self.assertEqual(r.status_code,422)
        self.assertNotIn("sensitive",r.text)
        self.assertEqual(self.client.post("/track",headers=self.headers,json={"note":"a"*66000}).status_code,413)

    @unittest.skipUnless(os.name=="posix","POSIX modes")
    def test_permissions(self):
        self.assertEqual(self.root.stat().st_mode&0o777,0o700)
        self.assertEqual((self.root/"access.txt").stat().st_mode&0o777,0o600)
