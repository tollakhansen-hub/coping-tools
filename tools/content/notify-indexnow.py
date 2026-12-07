import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

host = "coping.tools"
key = "74c2077994b05fdb34689b868ffa790fc"
key_url = f"https://{host}/{key}.txt"
headers = {"User-Agent": f"{host} IndexNow release notifier/1.0 (+https://{host}/)"}
before = os.environ.get("BEFORE_SHA", "")
after = os.environ["GITHUB_SHA"]
if not before or set(before) == {"0"}:
    print("No previous push SHA; skipping IndexNow.")
    sys.exit(0)
try:
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "--no-renames", before, after],
        text=True,
    ).splitlines()
except subprocess.CalledProcessError:
    print("::warning::Unable to determine changed URLs for IndexNow.")
    sys.exit(0)
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
canonical = {x.text for x in ET.parse("sitemap.xml").findall("s:url/s:loc", ns)}
urls = sorted({f"https://{host}/" + p[:-len("index.html")]
               for p in changed if p.endswith("index.html")} & canonical)
if not urls:
    print("No changed canonical HTML pages.")
    sys.exit(0)
stage = "key verification"
try:
    verification = urllib.request.Request(key_url, headers=headers)
    with urllib.request.urlopen(verification, timeout=20) as response:
        if response.read().decode().strip() != key:
            raise ValueError("Published IndexNow verification file does not match")
    stage = "submission"
    request = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps({"host": host, "key": key, "keyLocation": key_url,
                         "urlList": urls}).encode(),
        headers={**headers, "Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        pending = " (key validation pending)" if response.status == 202 else ""
        print(f"IndexNow HTTP {response.status}: submitted {len(urls)} URLs{pending}")
except (OSError, ValueError) as error:
    print(f"::warning::IndexNow {stage} failed: {error}")
