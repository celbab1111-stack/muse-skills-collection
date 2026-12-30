#!/usr/bin/env python3
"""Cek proxy HP via tunnel Tailscale. Exit 0 bila port proxy menjawab."""
import os, subprocess, sys
tunnel = os.environ.get("HTTPS_PROXY","").rsplit(":",1)[0] + ":3130"
r = subprocess.run(["curl","-sS","-m","10","-x",tunnel,"-o","/dev/null",
                    "-w","%{http_code}","http://100.74.181.42:8889/"],
                   capture_output=True, text=True)
code = r.stdout.strip()
print(f"phone proxy check: http={code or 'none'} err={r.stderr.strip()[:120]}")
sys.exit(0 if code and code != "000" else 1)
