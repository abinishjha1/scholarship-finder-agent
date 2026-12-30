import socket, ipaddress, time, re, os
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin
import httpx
from bs4 import BeautifulSoup

AGENT = "ScholarshipFinder"
robots = {}
last = {}


def target(url):
    u = httpx.URL(url)
    if u.scheme != "https" or not u.host or u.userinfo or u.port not in (None,443):
        raise ValueError("Public HTTPS required")
    addresses = [ipaddress.ip_address(a[4][0]) for a in socket.getaddrinfo(u.host,443,type=socket.SOCK_STREAM)]
    if not addresses or any(not a.is_global or a.is_multicast or a.is_reserved for a in addresses):
        raise ValueError("Unsafe destination")
    return u, str(addresses[0])


def download(url, policy=False):
    u, ip = target(url)
    host = u.raw_host.decode()
    delay = 2
    if not policy:
        if host not in robots:
            robots[host] = None
            status, _, data = download("https://"+host+"/robots.txt",True)
            parser = RobotFileParser()
            if status not in (200,404) or (status==200 and b'<html' in data.lower()):
                raise ValueError("robots unavailable")
            parser.parse(data.decode(errors="replace").splitlines() if status==200 else [])
            robots[host] = parser
        p = robots[host]
        if not p or not p.can_fetch(AGENT,str(u)):
            raise ValueError("robots restricted")
        rate = p.request_rate(AGENT)
        delay = max(delay,p.crawl_delay(AGENT) or 0,rate.seconds/rate.requests if rate else 0)
        if delay>30:
            raise ValueError("crawl interval too long")
    for attempt in range(2):
        time.sleep(max(0,last.get(host,0)+delay-time.monotonic()))
        last[host]=time.monotonic()
        try:
            with httpx.Client(trust_env=False) as client, client.stream("GET",u.copy_with(host=ip),headers={"Host":host,"User-Agent":AGENT,"Accept-Encoding":"identity"},
                              extensions={"sni_hostname":host},timeout=8) as r:
                if r.status_code==429:
                    robots[host]=None
                if r.is_redirect:
                    return r.status_code,r.headers["location"],b""
                if not (policy and r.status_code==404):
                    r.raise_for_status()
                buf=bytearray()
                for chunk in r.iter_raw():
                    buf.extend(chunk)
                    if len(buf)>6000000 or time.monotonic()-last[host]>25:
                        raise ValueError("download limit")
                return r.status_code,r.headers.get("content-type",""),bytes(buf)
        except httpx.TimeoutException:
            if attempt: raise


def page(url,js=False):
    for _ in range(4):
        status,kind,data=download(url)
        if status==200: break
        if not 300<=status<400: raise ValueError("unexpected status")
        url=urljoin(url,kind)
    else: raise ValueError("redirect limit")
    if data.startswith(b"%PDF"):
        from io import BytesIO
        from pypdf import PdfReader
        doc=PdfReader(BytesIO(data))
        if doc.is_encrypted or len(doc.pages)>100: raise ValueError("Unsupported PDF")
        return url,"\n".join(p.extract_text() or "" for p in doc.pages),[]
    if "xml" in kind or data.lstrip().startswith((b"<?xml",b"<urlset",b"<sitemapindex")):
        import xml.etree.ElementTree as ET
        if b"<!DOCTYPE" in data.upper(): raise ValueError("DTD refused")
        root=ET.fromstring(data)
        if url=="https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml":
            return url,data.decode(),[]
        if root.tag.split("}")[-1] not in ("urlset","sitemapindex"): raise ValueError("not a sitemap")
        urls=[e.text.strip() for e in root.iter() if e.tag.split("}")[-1]=="loc" and e.text]
        return url,"Sitemap",[(v,v) for v in urls[:50000]]
    if "html" not in kind: raise ValueError("unsupported format")
    if js:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            tab=browser.new_page(service_workers="block",offline=True)
            tab.route("**/*",lambda r:r.abort())
            tab.set_content(data.decode(errors="replace"),timeout=10000)
            data=tab.content()
            browser.close()
    soup=BeautifulSoup(data,"html.parser")
    if soup.select_one('input[type=password]') or re.search("captcha|access denied|just a moment",soup.get_text(" ").replace("This site is protected by reCAPTCHA",""),re.I):
        raise ValueError("blocked")
    links=[(a.get_text(" ",strip=True),urljoin(url,a["href"]).split("#")[0]) for a in soup.select("a[href]")]
    for node in soup.select("nav,footer,header"): node.decompose()
    return url,soup.get_text("\n",strip=True),links


from discovery import queries

def discover(countries,used=None):
    key=os.getenv("BRAVE_API_KEY")
    leads=[]
    if not key: return leads,"Reduced discovery (no Brave key)"
    for country,q in list(queries())[:10]:
        if used is not None: used.append(q)
        try:
            r=httpx.get("https://api.search.brave.com/res/v1/web/search",params={"q":q},headers={"X-Subscription-Token":key},timeout=8)
            if r.status_code==429: return leads,"Reduced discovery (quota)"
            r.raise_for_status()
            for item in r.json()["web"]["results"][:5]:
                if item["url"].startswith("https://"): leads.append((country,item["url"]))
            time.sleep(1)
        except Exception: return leads,"Reduced discovery (API unavailable)"
    return leads,"Brave searches "+str(len(list(queries())))
