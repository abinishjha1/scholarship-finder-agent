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
    server,sock,url=app.local_server()
    thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
    thread.start()
    import time
    for i in range(100):
        if server.started: break
        time.sleep(.05)
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        t=b.new_page(viewport={"width":1360,"height":880})
        t.set_default_timeout(5000)
        errors=[]
        t.on("pageerror",lambda e:errors.append(str(e)))
        t.goto(url)
        t.fill("[name=key]",app.access_key)
        t.click("button.primary")
        click=lambda text:t.get_by_role("button",name=text,exact=True).first.click()
        for key in ("citizenship","study","institution","degree"):
            t.fill(f"[name={key}]",str(profile[key]))
        t.screenshot(path=str(output))
        click("Continue")
        for key in ("year","gpa","scale"):
            t.fill(f"[name={key}]",str(profile[key]))
        click("Continue")
        click("Save profile")
        t.wait_for_selector('[role=dialog]',state='hidden')
        t.reload(wait_until="networkidle")
        assert t.locator("[name=key]").count()==1
        t.fill("[name=key]",app.access_key)
        t.click("button.primary")
        second=b.new_page()
        second.goto(url)
        second.wait_for_selector("[name=key]")
        assert second.evaluate("async()=> (await fetch('/data')).status")==401
        second.close()
        click("My profile")
        assert t.input_value("[name=institution]")==profile["institution"]
        server.should_exit=True
        thread.join(4)
        t.context.set_offline(True)
        t.goto(output.with_name("demo.html").as_uri())
        t.wait_for_selector(".listing")
        t.screenshot(path=str(output.with_name("dashboard.png")),full_page=True)
        click("Discover")
        assert t.locator(".listing").count()==6
        for i in (0,1): t.locator("input[type=checkbox]").nth(i).check()
        click("Compare 2/3")
        assert t.locator("th").count()==3
        click("Close")
        click("Calendar")
        t.screenshot(path=str(output.with_name("deadlines.png")),full_page=True)
        with t.expect_download() as e: click("Export calendar")
        assert e.value.path().read_text().count("BEGIN:VEVENT")==9
        t.locator(".date").first.click()
        t.locator("dialog select,[role=dialog] select").first.select_option("Submitted")
        click("Save progress")
        t.wait_for_selector('[role=dialog]',state='hidden')
        click("Applications")
        assert "Computer Science" in t.locator(".lane").nth(2).inner_text()
        click("Dark mode")
        t.set_viewport_size({"width":390,"height":844})
        click("Menu")
        click("Overview")
        assert t.evaluate("document.documentElement.scrollWidth<=390")
        t.screenshot(path=str(output.with_name("mobile.png")))
        assert not errors, errors
        b.close()
