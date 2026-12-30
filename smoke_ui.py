"""Exercise a first launch with entirely fictional local data."""
import tempfile, threading, json, shutil, os
from pathlib import Path
import app
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)
    for f in Path.cwd().iterdir():
        if f.suffix in (".py",".csv",".html"): shutil.copy(f,path)
    profile=json.loads(Path("profile.example.json").read_text())
    output=Path("docs/onboarding.png").resolve()
    os.chdir(path)
    app.ROOT.mkdir()
    server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
    server.allowed={"127.0.0.1:"+str(server.server_port)}
    threading.Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        t=browser.new_page(viewport={"width":1200,"height":1000})
        t.set_default_timeout(7000)
        t.on("pageerror",lambda e:print(e))
        t.goto("http://"+next(iter(server.allowed)))
        t.wait_for_selector("#setup")
        for key in ("citizenship","study","institution","degree","gpa","scale","year"):
            t.fill(f"[name={key}]",str(profile[key]))
        t.screenshot(path=str(output))
        t.click("#preferences .dark")
        t.wait_for_selector("#setup",state="hidden")
        t.reload(wait_until="networkidle")
        t.click("#edit")
        assert t.input_value("[name=institution]")==profile["institution"]
        browser.close()
    server.shutdown()
    # Run the self-contained sample with network disabled.
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        t=browser.new_page(viewport={"width":1360,"height":870},offline=True)
        t.set_default_timeout(4000)
        t.goto(output.with_name("demo.html").as_uri())
        t.wait_for_selector("article")
        assert t.locator("article").count()==6
        t.screenshot(path=str(output.with_name("dashboard.png")))
        t.get_by_text("Deadlines",exact=True).click()
        t.select_option("#filter","Upcoming")
        assert t.locator("article").count()==10
        t.screenshot(path=str(output.with_name("deadlines.png")))
        t.locator("article button").first.click()
        t.select_option("#stage","Submitted")
        t.click("#save")
        t.get_by_text("Applications",exact=True).click()
        assert "Submitted" in t.locator("#grid").inner_text()
        browser.close()
