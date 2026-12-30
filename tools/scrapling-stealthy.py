"""StealthyFetcher via relay proxy VM - pola yang terbukti jalan 8 Des 2026.
Masalah lama: StealthySession tanpa proxy gagal ERR_TUNNEL_CONNECTION_FAILED.
Solusi: relay lokal ~/workspace/tools/vm_browser_proxy.py harus jalan di
127.0.0.1:8888, lalu pakai proxy="http://127.0.0.1:8888" +
additional_args={"ignore_https_errors": True}.
Terverifikasi 8 Des 19:54 WIB: quotes.toscrape.com/js/ status 200, 10 quote.
"""
from scrapling.fetchers import StealthySession

PROXY = "http://127.0.0.1:8888"

def fetch_stealthy(url, **kwargs):
    with StealthySession(headless=True, proxy=PROXY,
                         additional_args={"ignore_https_errors": True}) as session:
        return session.fetch(url, **kwargs)

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://quotes.toscrape.com/js/"
    page = fetch_stealthy(url)
    print("status:", page.status)
    print("quotes:", len(page.css('.quote .text::text').getall()))
