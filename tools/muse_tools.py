#!/usr/bin/env python3
"""Muse Tools — satu pintu masuk otomasi di Secure VM.

Perintah:
  python3 muse_tools.py status     # ringkasan: bounty + sinyal terakhir + health singkat
  python3 muse_tools.py scan       # scan crypto 6 koin x 4 TF, simpan ke SQLite (dry-run, tanpa kirim Telegram)
  python3 muse_tools.py accuracy   # evaluasi sinyal kuat lama vs harga terakhir
  python3 muse_tools.py watch      # hitung mundur deadline bounty + status file
  python3 muse_tools.py health     # cek Binance, Telegram, disk, file penting

Tidak ada perintah di sini yang submit, bayar, atau kirim pesan ke pihak luar
tanpa persetujuanmu. Scan selalu dry-run sampai kamu memilih aktivasi Telegram.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    import argparse
    ap = argparse.ArgumentParser(prog="muse_tools")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("scan")
    sub.add_parser("accuracy")
    sub.add_parser("watch")
    sub.add_parser("health")
    sub.add_parser("detect-chat")
    sub.add_parser("send-test")
    sub.add_parser("scan-send")
    a = ap.parse_args()

    if a.cmd == "status":
        import bounty_watcher, crypto_engine, sqlite3
        bounty_watcher.main()
        print("\n== Sinyal terakhir di DB ==")
        db = crypto_engine.DB
        if os.path.exists(db):
            c = sqlite3.connect(db)
            rows = c.execute(
                "SELECT ts, coin, tf, signal, score FROM signals ORDER BY id DESC LIMIT 8").fetchall()
            for r in rows:
                print(f"   {r[0]}  {r[1]:4} {r[2]:3} {r[3]:18} skor {r[4]:+3}")
            n = c.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
            print(f"   Total sinyal tersimpan: {n}")
            c.close()
        else:
            print("   Belum ada scan tersimpan — jalankan: python3 muse_tools.py scan")
    elif a.cmd == "scan":
        import crypto_engine
        crypto_engine.scan_all(dry_run=True)
        crypto_engine.evaluate_accuracy()
    elif a.cmd == "accuracy":
        import crypto_engine
        crypto_engine.evaluate_accuracy()
    elif a.cmd == "watch":
        import bounty_watcher
        bounty_watcher.main()
    elif a.cmd == "health":
        import health
        health.main()
    elif a.cmd == "detect-chat":
        import crypto_engine
        crypto_engine.detect_chat()
    elif a.cmd == "send-test":
        import crypto_engine
        cid = crypto_engine.load_chat_id()
        if not cid:
            print("Belum ada Chat ID — buka @Musepredictbot, ketuk /start, lalu: python3 muse_tools.py detect-chat")
        else:
            ok = crypto_engine.send_via_helper(
                cid, "✅ Tes dari Muse Tools — bot @Musepredictbot sudah terhubung. Sinyal crypto siap dikirim.")
            print("Pesan tes terkirim." if ok else "Pesan tes GAGAL terkirim.")
    elif a.cmd == "scan-send":
        import crypto_engine
        crypto_engine.scan_and_send()

if __name__ == "__main__":
    main()
