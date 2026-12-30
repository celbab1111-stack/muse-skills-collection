#!/usr/bin/env python3
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")
def call(method, path, body=None):
    data=json.dumps(body).encode() if body else None
    req=urllib.request.Request("https://api.openai.com"+path,data=data,headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0"},method=method)
    add_surrogate_to_request(req,"custom.openai",allowed_hosts=["api.openai.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=60) as r:
            return read_json_response(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8','replace')[:500]}"); raise SystemExit(1)
if __name__=="__main__":
    if len(sys.argv)>=2 and sys.argv[1]=="models":
        d=call("GET","/v1/models")
        ids=sorted(m.get("id","") for m in d.get("data",[]))
        print(len(ids))
        for i in ids: print(i)
    elif len(sys.argv)>=3 and sys.argv[1]=="ask":
        model=sys.argv[2]; prompt=" ".join(sys.argv[3:])
        d=call("POST","/v1/responses",{"model":model,"input":prompt,"max_output_tokens":512})
        print(d.get("output_text") or json.dumps(d)[:1000])
    else:
        print('usage: openai.py models | ask <model> "prompt"'); raise SystemExit(2)
