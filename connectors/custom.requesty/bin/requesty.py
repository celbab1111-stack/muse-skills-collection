#!/usr/bin/env python3
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")
def ask(prompt, model="google/gemma-4-31b-it"):
    body=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":64}).encode()
    req=urllib.request.Request("https://router.requesty.ai/v1/chat/completions",data=body,headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"},method="POST")
    add_surrogate_to_request(req,"custom.requesty",allowed_hosts=["router.requesty.ai"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=60) as r:
            d=read_json_response(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8','replace')[:500]}"); return 1
    except Exception as e:
        print(f"ERROR {type(e).__name__}: {e}"); return 1
    try:
        print(d["choices"][0]["message"]["content"].strip())
    except Exception:
        print(json.dumps(d)[:1000])
    return 0
if __name__=="__main__":
    if len(sys.argv)>=3 and sys.argv[1]=="ask":
        raise SystemExit(ask(" ".join(sys.argv[2:])))
    print("usage: requesty.py ask \"prompt\""); raise SystemExit(2)
