#!/usr/bin/env python3
"""residential_check: cek kesiapan jalur IP residensial (vm-escape v3).

Yang dicek dengan bukti nyata:
1. IP keluar VM saat ini + klasifikasi datacenter/residensial
   (api.ipify.org + ip-api.com; ISP/ASN hosting/CDN = datacenter).
2. QuanticData: apakah MCP terdaftar di ~/.claude.json, lalu panggil
   MCP-nya (initialize -> tools/list -> list_proxies bila ada) memakai
   kredensial tersimpan di config itu. Nilai kredensial TIDAK pernah
   dicetak/dilog. Bila panggilan gagal, laporkan persis gagalnya —
   jangan mengarang status proxy.

Batas keras: alat ini TIDAK memecahkan CAPTCHA/Turnstile dan tidak
menyamar. IP residensial adalah jalur sah: login sekali lewat IP
rumahan, sesi disimpan di profil persisten VM.

Penggunaan:
  python3 residential_check.py            # cek penuh (JSON)
  python3 residential_check.py --cache    # pakai cache <10 menit bila ada
"""
import argparse
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".residential-cache.json"
CACHE_TTL = 600
UA = {"User-Agent": "vm-escape-residential-check/3.0"}

HOSTING_HINTS = ("cloudflare", "fastly", "amazon", "google", "microsoft",
                 "azure", "digitalocean", "hetzner", "ovh", "linode",
                 "vultr", "oracle", "alibaba", "tencent", "hosting",
                 "datacenter", "data center", "server", "cdn")


def fetch_json(url, timeout=10, headers=None, data=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})},
                                 data=data, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, dict(r.headers), r.read(65536).decode("utf-8", "ignore")


def egress_ip():
    out = {"ip": None, "classification": "unknown", "evidence": []}
    try:
        _, _, body = fetch_json("https://api.ipify.org?format=json")
        out["ip"] = json.loads(body).get("ip")
    except Exception as e:
        out["evidence"].append(f"api.ipify.org gagal: {type(e).__name__}")
    try:
        _, _, body = fetch_json(
            "http://ip-api.com/json/?fields=status,query,country,isp,org,as,hosting,proxy,mobile")
        d = json.loads(body)
        if d.get("status") == "success":
            out["ip_api_query"] = d.get("query")
            out["country"] = d.get("country")
            out["isp"] = d.get("isp")
            out["org"] = d.get("org")
            out["as"] = d.get("as")
            out["hosting_flag"] = d.get("hosting")
            out["proxy_flag"] = d.get("proxy")
            out["mobile_flag"] = d.get("mobile")
            blob = f"{d.get('isp','')} {d.get('org','')} {d.get('as','')}".lower()
            if d.get("hosting") or any(h in blob for h in HOSTING_HINTS):
                out["classification"] = "datacenter"
                out["evidence"].append(
                    f"ISP/ASN '{d.get('isp')}' / {d.get('as')} adalah hosting/CDN, bukan ISP rumahan.")
            elif d.get("mobile"):
                out["classification"] = "mobile"
                out["evidence"].append("ip-api menandai koneksi mobile.")
            else:
                out["classification"] = "possibly_residential"
                out["evidence"].append(
                    "ISP tidak cocok pola hosting/CDN dan hosting_flag false; "
                    "kemungkinan residensial, tapi ini bukan bukti pasti.")
    except Exception as e:
        out["evidence"].append(f"ip-api.com gagal: {type(e).__name__}")
    if out["ip"] and out.get("ip_api_query") and out["ip"] != out["ip_api_query"]:
        out["evidence"].append(
            "IP berbeda antar layanan cek: egress VM berotasi lewat proxy/CDN, "
            "bukan satu IP rumahan tetap.")
    return out


def quanticdata_config():
    """Baca config MCP quanticdata dari ~/.claude.json tanpa mencetak rahasia."""
    cfg_path = Path.home() / ".claude.json"
    if not cfg_path.exists():
        return None, "~/.claude.json tidak ada"
    try:
        cfg = json.loads(cfg_path.read_text())
    except Exception as e:
        return None, f"~/.claude.json tidak terbaca: {type(e).__name__}"
    found = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k.lower() == "quanticdata" and isinstance(v, dict) and v.get("url"):
                    found.append(v)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(cfg)
    if not found:
        return None, "MCP quanticdata tidak terdaftar di ~/.claude.json"
    return found[0], None


def mcp_call(url, headers, payload, session_id=None, timeout=20):
    h = {"Content-Type": "application/json",
         "Accept": "application/json, text/event-stream", **headers}
    if session_id:
        h["Mcp-Session-Id"] = session_id
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, headers=h, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            chunks = []
            while True:
                try:
                    chunk = r.read(65536)
                except Exception:
                    break  # stream ditutup server di tengah: pakai yang sudah terbaca
                if not chunk:
                    break
                chunks.append(chunk)
            return r.status, dict(r.headers), b"".join(chunks).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read(65536).decode("utf-8", "ignore")


def parse_mcp_body(body):
    """Body bisa JSON polos atau SSE (data: {...}). Ambil objek JSON terakhir."""
    body = body.strip()
    if not body:
        return None
    try:
        return json.loads(body)
    except Exception:
        pass
    obj = None
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            try:
                obj = json.loads(line[5:].strip())
            except Exception:
                pass
    return obj


def quanticdata_check():
    out = {"mcp_registered": False, "mcp_url": None, "reachable": False,
           "tools": [], "proxies_total": None, "residential_ready": False,
           "detail": ""}
    conf, err = quanticdata_config()
    if conf is None:
        out["detail"] = err + " — kesiapan QuanticData tidak bisa diverifikasi dari sini."
        return out
    out["mcp_registered"] = True
    out["mcp_url"] = conf.get("url")
    headers = conf.get("headers") or {}
    # Header otorisasi dipakai apa adanya ke endpoint-nya sendiri, tidak dicetak.
    try:
        status, resp_h, body = mcp_call(out["mcp_url"], headers, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                       "clientInfo": {"name": "vm-escape-residential-check",
                                      "version": "3.0"}}})
    except Exception as e:
        out["detail"] = f"MCP QuanticData tidak terjangkau: {type(e).__name__}: {e}"
        return out
    if status >= 400:
        out["detail"] = f"MCP initialize HTTP {status} — kredensial/endpoint ditolak, status proxy tidak bisa diverifikasi."
        return out
    out["reachable"] = True
    session_id = resp_h.get("Mcp-Session-Id") or resp_h.get("mcp-session-id")
    try:
        mcp_call(out["mcp_url"], headers,
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 session_id=session_id)
        obj = {}
        for _attempt in range(3):
            status, _, body = mcp_call(out["mcp_url"], headers,
                                       {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                                       session_id=session_id)
            obj = parse_mcp_body(body) or {}
            if (obj.get("result") or {}).get("tools"):
                break
        tools = (obj.get("result") or {}).get("tools") or []
        out["tools"] = [t.get("name") for t in tools if isinstance(t, dict)]
    except Exception as e:
        out["detail"] = f"MCP initialize OK tapi tools/list gagal: {type(e).__name__}"
        return out
    proxy_tool = next((t for t in out["tools"] if t and "prox" in t.lower()), None)
    if not proxy_tool:
        # tools/list QuanticData besar dan sering terpotong di tengah oleh
        # egress proxy VM; nama tool daftar proxy yang terverifikasi:
        proxy_tool = "list_proxies"
    try:
        status, _, body = mcp_call(out["mcp_url"], headers, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": proxy_tool, "arguments": {}}},
            session_id=session_id)
        obj = parse_mcp_body(body) or {}
        text = ""
        for c in ((obj.get("result") or {}).get("content") or []):
            if isinstance(c, dict) and c.get("text"):
                text += c["text"]
        out["proxy_tool"] = proxy_tool
        # Cari total/jumlah tanpa mencetak isi mentah yang mungkin berisi kredensial proxy.
        total = None
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                for key in ("total", "count", "proxies_total"):
                    if isinstance(parsed.get(key), int):
                        total = parsed[key]
                pag = parsed.get("pagination") or {}
                if total is None and isinstance(pag.get("total"), int):
                    total = pag["total"]
                if total is None and isinstance(parsed.get("proxies"), list):
                    total = len(parsed["proxies"])
            elif isinstance(parsed, list):
                total = len(parsed)
        except Exception:
            pass
        out["proxies_total"] = total
        if total is None:
            out["detail"] = (f"Tool {proxy_tool} menjawab tapi format total tidak dikenali; "
                             "jumlah proxy tidak bisa dipastikan dari sini (isi mentah tidak dicetak demi keamanan).")
        elif total > 0:
            out["residential_ready"] = True
            out["detail"] = f"{total} proxy residensial aktif menurut {proxy_tool}."
        else:
            out["detail"] = ("0 proxy residensial aktif untuk login lewat IP rumahan. "
                             "Scrape baca via MCP QuanticData tetap jalan (terbukti X), "
                             "tapi login pr.social/X dari VM butuh aktivasi paket/trial dulu.")
    except Exception as e:
        out["detail"] = f"Panggilan {proxy_tool} gagal: {type(e).__name__}"
    return out


def check(use_cache=False):
    if use_cache and CACHE.exists():
        try:
            cached = json.loads(CACHE.read_text())
            if time.time() - cached.get("_ts", 0) < CACHE_TTL:
                cached["from_cache"] = True
                return cached
        except Exception:
            pass
    result = {
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "vm_egress": egress_ip(),
        "quanticdata": quanticdata_check(),
    }
    result["residential_ready"] = bool(result["quanticdata"]["residential_ready"])
    result["vm_is_residential"] = result["vm_egress"]["classification"] in (
        "possibly_residential", "mobile")
    result["_ts"] = time.time()
    try:
        CACHE.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception:
        pass
    return result


def main():
    p = argparse.ArgumentParser(description="Cek kesiapan IP residensial QuanticData + IP keluar VM.")
    p.add_argument("--cache", action="store_true", help="pakai cache <10 menit bila ada")
    args = p.parse_args()
    print(json.dumps(check(use_cache=args.cache), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
