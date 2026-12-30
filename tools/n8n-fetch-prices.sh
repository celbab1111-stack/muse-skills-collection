#!/usr/bin/env bash
# Ambil harga BTC/ETH untuk workflow n8n "Crypto Price Alert BTC ETH".
# Urutan: CoinGecko langsung -> CoinGecko via relay proxy -> DB lokal crypto.db
# Output: JSON {"bitcoin":{"usd":..,"usd_24h_change":..},"ethereum":{...}}
URL="https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd&include_24hr_change=true"

OUT=$(curl -sf --max-time 20 "$URL" 2>/dev/null)
if [ -z "$OUT" ]; then
  OUT=$(curl -sf --proxy http://127.0.0.1:8888 --max-time 20 "$URL" 2>/dev/null)
fi
if [ -z "$OUT" ]; then
  OUT=$(python3 - <<'PY'
import sqlite3, json
from datetime import datetime, timedelta
c = sqlite3.connect('/home/hatch/workspace/tools/state/crypto.db')
def latest(coin):
    r = c.execute("SELECT price FROM prices WHERE coin=? ORDER BY ts DESC LIMIT 1", (coin,)).fetchone()
    return r[0] if r else None
def day_ago(coin):
    rows = c.execute("SELECT ts, price FROM prices WHERE coin=? ORDER BY ts DESC", (coin,)).fetchall()
    if not rows:
        return None
    last_ts = datetime.strptime(rows[0][0], "%Y-%m-%d %H:%M:%S WIB")
    target = last_ts - timedelta(hours=24)
    for ts, price in rows:
        if datetime.strptime(ts, "%Y-%m-%d %H:%M:%S WIB") <= target:
            return price
    return rows[-1][1]
out = {}
for coin, cid in (("BTC", "bitcoin"), ("ETH", "ethereum")):
    p = latest(coin)
    old = day_ago(coin)
    chg = ((p - old) / old * 100) if p and old else 0.0
    out[cid] = {"usd": p, "usd_24h_change": chg}
print(json.dumps(out))
PY
)
fi
echo "$OUT"
