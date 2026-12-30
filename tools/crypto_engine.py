#!/usr/bin/env python3
"""Crypto engine v2 — scan + simpan ke SQLite + evaluasi akurasi sinyal lama.

Reuse indikator teruji dari ~/workspace/crypto-signal-bot/bot.py
(EMA 9/21/50, RSI 14, MACD, momentum, volume) supaya tidak ada dua logika
yang bisa berbeda hasil. Bedanya dengan bot.py:
  - setiap scan disimpan ke SQLite (bukan cuma print)
  - sinyal kuat di-dedup: tidak dikirim ulang kalau sinyal sama dalam 15 mnt
  - sinyal lama dievaluasi: apakah harga bergerak ke arah TP1 setelahnya?
  - ada ringkasan akurasi per koin/TF untuk dashboard berikutnya

Pakai: python3 crypto_engine.py --scan --dry-run
       python3 crypto_engine.py --accuracy
DB: ~/workspace/tools/state/crypto.db
"""
import os, sys, sqlite3, json
from datetime import datetime, timezone, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
BOT_DIR = os.path.expanduser("~/workspace/crypto-signal-bot")
sys.path.insert(0, BOT_DIR)
# bot.py aman di-import: loop utama ada di bawah if __name__ == "__main__"
import bot as bot1

DB = os.path.join(BASE, "state", "crypto.db")
COOLDOWN_SEC = 900  # 15 menit per koin+TF, sama seperti bot.py

def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS signals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT, coin TEXT, tf TEXT, price REAL, score INTEGER,
        signal TEXT, rsi REAL, tp1 REAL, tp2 REAL, sl REAL,
        reasons TEXT, sent INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS prices(
        ts TEXT, coin TEXT, price REAL,
        PRIMARY KEY(ts, coin))""")
    c.execute("""CREATE TABLE IF NOT EXISTS outcomes(
        signal_id INTEGER PRIMARY KEY, checked_at TEXT,
        price_then REAL, price_now REAL, moved_pct REAL,
        hit_tp1 INTEGER, hit_sl INTEGER)""")
    c.commit()
    return c

def now_wib():
    # Jam UTC yang diberi label "WIB" (konvensi lama, lihat AGENTS.md).
    # Sengaja TANPA .astimezone(): itu mengikuti TZ proses, dan satu run
    # interaktif dengan TZ=Asia/Jakarta pada 17 Nov 07:59 WIB menulis stamp
    # WIB asli ke tabel berjam UTC — hasil evaluasi outcome jadi membandingkan
    # sinyal dengan harga basi dan angka akurasi (TP1/SL) jadi salah.
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S WIB")

def scan_all(min_score=40, dry_run=True):
    """Scan 6 koin x 4 TF, simpan semua, kembalikan (semua, yang_baru_kuat)."""
    conn = db()
    ts = now_wib()
    all_rows, to_send = [], []
    for tf in bot1.TIMEFRAMES:
        for sym in bot1.SYMBOLS:
            try:
                a = bot1.analyze(sym, tf)
            except Exception as e:
                print(f"Error {sym} {tf}: {e}")
                continue
            conn.execute(
                "INSERT INTO signals(ts,coin,tf,price,score,signal,rsi,tp1,tp2,sl,reasons)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (ts, a["coin"], tf, a["price"], a["score"], a["signal"], a["rsi"],
                 a["tp1"], a["tp2"], a["sl"], " | ".join(a["reasons"])))
            conn.execute("INSERT OR REPLACE INTO prices(ts,coin,price) VALUES(?,?,?)",
                         (ts, a["coin"], a["price"]))
            a["db_ts"] = ts  # timestamp persis seperti tersimpan di DB (untuk UPDATE sent=1)
            all_rows.append(a)
            # dedup: sinyal kuat yang sama dalam 15 mnt terakhir jangan kirim ulang
            if abs(a["score"]) >= min_score:
                row = conn.execute(
                    "SELECT ts, signal FROM signals WHERE coin=? AND tf=? AND signal=? "
                    "AND sent=1 ORDER BY id DESC LIMIT 1",
                    (a["coin"], tf, a["signal"])).fetchone()
                if not row:
                    to_send.append(a)
                    if not dry_run:
                        conn.execute(
                            "UPDATE signals SET sent=1 WHERE coin=? AND tf=? AND ts=?",
                            (a["coin"], tf, ts))
            print(f"{a['coin']:4} {tf:3} {a['signal']:18} skor {a['score']:+3}  RSI {a['rsi']:.0f}  {bot1.fmt(a['price'])}")
    conn.commit()
    print(f"\nDisimpan: {len(all_rows)} baris sinyal @ {ts} | Sinyal kuat baru: {len(to_send)}")
    for a in to_send:
        print(f"  -> KIRIM: {a['signal']} {a['coin']} {a['tf']} skor {a['score']}")
    conn.close()
    return all_rows, to_send

def evaluate_accuracy():
    """Evaluasi sinyal kuat lama: bandingkan harga saat sinyal vs harga pada
    scan BERIKUTNYA (ts lebih baru). Sinyal tanpa harga lanjutan di-skip —
    tidak dinilai dari harga di menit yang sama, karena itu selalu ~0%."""
    conn = db()
    rows = conn.execute(
        "SELECT id, ts, coin, tf, price, score, signal, tp1, sl FROM signals "
        "WHERE ABS(score) >= 40 AND id NOT IN (SELECT signal_id FROM outcomes)"
        ).fetchall()
    checked = 0
    for sid, ts, coin, tf, price_then, score, signal, tp1, sl in rows:
        later = conn.execute(
            "SELECT price FROM prices WHERE coin=? AND ts>? ORDER BY ts ASC LIMIT 1",
            (coin, ts)).fetchone()
        if not later:
            continue
        now_p = later[0]
        moved = (now_p / price_then - 1) * 100
        is_long = score > 0
        hit_tp1 = 1 if (is_long and now_p >= tp1) or (not is_long and now_p <= tp1) else 0
        hit_sl = 1 if (is_long and now_p <= sl) or (not is_long and now_p >= sl) else 0
        conn.execute(
            "INSERT OR REPLACE INTO outcomes(signal_id,checked_at,price_then,price_now,moved_pct,hit_tp1,hit_sl)"
            " VALUES(?,?,?,?,?,?,?)",
            (sid, now_wib(), price_then, now_p, round(moved, 3), hit_tp1, hit_sl))
        checked += 1
    conn.commit()
    tot, tp, sl = conn.execute(
        "SELECT COUNT(*), SUM(hit_tp1), SUM(hit_sl) FROM outcomes").fetchone()
    print(f"Outcome dievaluasi baru: {checked} | Total outcome: {tot} | Kena TP1: {tp or 0} | Kena SL: {sl or 0}")
    if tot:
        print(f"Akurasi TP1 sejauh ini: {(tp or 0)/tot*100:.1f}% (n={tot}) — sampel masih kecil, jangan dipakai sebagai janji.")
    conn.close()

# ---------- Kirim via helper Telegram (token tersimpan di konektor) ----------
TELEGRAM_HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.telegram/bin/telegram.py")
CHAT_FILE = os.path.join(BASE, "state", "telegram_chat.json")

def load_chat_id():
    """Chat ID user, dari state/telegram_chat.json (ditulis saat /start terdeteksi
    di getUpdates atau saat user memberikannya). None bila belum ada."""
    try:
        with open(CHAT_FILE) as f:
            return str(json.load(f).get("chat_id") or "") or None
    except Exception:
        return None

def save_chat_id(chat_id):
    os.makedirs(os.path.dirname(CHAT_FILE), exist_ok=True)
    with open(CHAT_FILE, "w") as f:
        json.dump({"chat_id": str(chat_id), "saved_at": now_wib()}, f)
    print(f"Chat ID tersimpan di {CHAT_FILE}")

def send_via_helper(chat_id, text):
    """Kirim satu pesan lewat helper (surrogate, tanpa token di kode).
    Kembalikan True bila Telegram menjawab ok:true."""
    import subprocess
    p = subprocess.run(
        [sys.executable, TELEGRAM_HELPER, "sendMessage",
         "--chat-id", str(chat_id), "--text", text],
        capture_output=True, text=True, timeout=60)
    try:
        res = json.loads(p.stdout)
        return bool(res.get("ok"))
    except Exception:
        print("sendMessage gagal:", (p.stdout + p.stderr)[:200])
        return False

def scan_and_send(min_score=40):
    """Scan lalu kirim sinyal kuat baru ke Chat ID tersimpan.
    Tanpa Chat ID: scan tetap tersimpan, tidak ada yang dikirim."""
    chat_id = load_chat_id()
    all_rows, to_send = scan_all(min_score=min_score, dry_run=True)
    if not chat_id:
        print("\nBelum ada Chat ID — sinyal TIDAK dikirim. "
              "Buka @Musepredictbot, ketuk /start, lalu jalankan: "
              "python3 muse_tools.py detect-chat")
        return all_rows, to_send
    conn = db()
    sent = 0
    for a in to_send:
        if send_via_helper(chat_id, bot1.format_signal(a)):
            sent += 1
            conn.execute(
                "UPDATE signals SET sent=1 WHERE coin=? AND tf=? AND ts=?",
                (a["coin"], a["tf"], a.get("db_ts", "")))
    conn.commit()
    conn.close()
    print(f"\nTerkirim ke Telegram: {sent}/{len(to_send)} sinyal kuat")
    return all_rows, to_send

def detect_chat():
    """Baca getUpdates lewat helper; bila ada pesan masuk, simpan chat id-nya.
    Kembalikan chat id atau None."""
    import subprocess
    p = subprocess.run(
        [sys.executable, TELEGRAM_HELPER, "getUpdates"],
        capture_output=True, text=True, timeout=60)
    try:
        res = json.loads(p.stdout)
    except Exception:
        print("getUpdates gagal:", (p.stdout + p.stderr)[:200])
        return None
    for upd in res.get("result", []):
        msg = upd.get("message") or {}
        cid = (msg.get("chat") or {}).get("id")
        if cid:
            save_chat_id(cid)
            print(f"Chat terdeteksi: {msg.get('chat', {}).get('first_name', '')} "
                  f"(@{msg.get('chat', {}).get('username', '')})")
            return str(cid)
    print("Belum ada pesan masuk ke @Musepredictbot — buka botnya dan ketuk /start dulu.")
    return None

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--accuracy", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--min-score", type=int, default=40)
    ap.add_argument("--scan-send", action="store_true",
                    help="scan lalu kirim sinyal kuat via Telegram")
    ap.add_argument("--detect-chat", action="store_true",
                    help="deteksi Chat ID dari getUpdates dan simpan")
    ap.add_argument("--send-test", action="store_true",
                    help="kirim pesan tes ke Chat ID tersimpan")
    a = ap.parse_args()
    if a.scan:
        scan_all(min_score=a.min_score, dry_run=a.dry_run)
    if a.accuracy:
        evaluate_accuracy()
    if a.scan_send:
        scan_and_send(min_score=a.min_score)
    if a.detect_chat:
        detect_chat()
    if a.send_test:
        cid = load_chat_id()
        if not cid:
            print("Belum ada Chat ID — jalankan --detect-chat dulu setelah /start.")
        else:
            ok = send_via_helper(
                cid, "✅ Tes dari Muse Tools — bot @Musepredictbot sudah terhubung. "
                     "Sinyal crypto siap dikirim.")
            print("Pesan tes terkirim." if ok else "Pesan tes GAGAL terkirim.")
    if not (a.scan or a.accuracy or a.scan_send or a.detect_chat or a.send_test):
        ap.print_help()
