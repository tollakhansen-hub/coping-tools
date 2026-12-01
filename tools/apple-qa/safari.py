import json, time, sys, urllib.request, urllib.error
from pathlib import Path

result_dir=Path(sys.argv[1])
def call(method, path, payload=None):
    body=json.dumps(payload).encode() if payload is not None else None
    request=urllib.request.Request("http://127.0.0.1:4444"+path, body, {"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(request,timeout=30) as r:
        return json.load(r)["value"]

session=call("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"safari"}}})
base="/session/"+session["sessionId"]
rows=[session["capabilities"]]
try:
    for prefix in ("","es/"):
        for route in ("body-wont-settle/","mind-wont-stop/","practical-support/","share/"):
            path=prefix+route
            call("POST",base+"/url",{"url":"http://127.0.0.1:8765/"+path})
            row=call("POST",base+"/execute/sync",{"script":"""
                window.recordResourceAction = () => {};
                let called = false;
                window.print = () => { called = true; };
                const button = document.querySelector('[data-guide-print], #care-print');
                if (button) button.click();
                return {title:document.title, language:document.documentElement.lang,
                        print:button ? called : null, printable:!!document.querySelector('link[href*="print.css"]'),
                        save:!!document.querySelector('[data-guide-save], .care-save-pdf')};
            ""","args":[]})
            rows.append({"path":path,**row})
            assert row["language"]==("es" if prefix else "en")
            assert row["print"] is True if route!="share/" else row["printable"]
finally:
    (result_dir/"safari.json").write_text(json.dumps(rows,indent=2))
    call("DELETE",base)
