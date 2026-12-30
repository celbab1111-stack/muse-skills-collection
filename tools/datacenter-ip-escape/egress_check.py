#!/usr/bin/env python3
"""Compare direct egress IP vs EGRESS_PROXY egress IP. Fail closed helper."""
import os, sys, urllib.request

def fetch_ip(proxy=None):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request("https://api.ipify.org", headers={"User-Agent": "Mozilla/5.0"})
    with opener.open(req, timeout=20) as r:
        return r.read().decode().strip()

def main():
    proxy = os.environ.get("EGRESS_PROXY") or (sys.argv[1] if len(sys.argv) > 1 else None)
    direct = fetch_ip()
    print(f"direct (VM): {direct}")
    if not proxy:
        print("EGRESS_PROXY not set: traffic leaves via datacenter IP")
        return 1
    via = fetch_ip(proxy)
    print(f"via proxy:   {via}")
    if via == direct:
        print("FAIL: proxy egress == direct IP, tunnel not working")
        return 2
    print("OK: egress differs from VM IP")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
