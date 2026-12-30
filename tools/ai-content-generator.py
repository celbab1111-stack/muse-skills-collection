#!/usr/bin/env python3
"""Alat Konten AI (Ch 443 handbook, versi Indonesia, offline).
Pakai: python3 ai-content-generator.py "jualan dimsum" --niche makanan
Hasil: 5 judul, 1 caption, hashtag. Tanpa API, tanpa biaya.
Untuk hasil AI sungguhan, sambungkan ke Gemini CLI yang sudah terpasang.
"""
import argparse, random

JUDUL_TEMPLATE = [
    "Rahasia {kw} yang Jarang Orang Tahu, No. 3 Bikin Kaget!",
    "Coba {kw} Ini Sekali, Dijamin Ketagihan!",
    "{kw} Viral! Kenapa Semua Orang Lagi Ngomongin Ini?",
    "Jangan Beli {kw} Sebelum Nonton Video Ini!",
    "3 Kesalahan Fatal Saat Pilih {kw}, Kamu Pasti Pernah No. 2",
    "{kw} Mulai Rp{hrg} Ribu Aja, Worth It Banget!",
    "Tutorial {kw} untuk Pemula, 5 Menit Langsung Bisa!",
]

CAPTION_TEMPLATE = """{kw} ini beneran beda! 🔥

✅ {poin1}
✅ {poin2}
✅ {poin3}

Komen "MAU" kalau kamu penasaran, save video ini biar nggak hilang!
Follow biar nggak ketinggalan tips berikutnya. 🙏

#{tag1} #{tag2} #fyp #viral #indonesia"""

def main():
    p = argparse.ArgumentParser()
    p.add_argument("keyword", help="kata kunci, contoh: jualan dimsum")
    p.add_argument("--niche", default="umum", help="makanan / fashion / jasa / umum")
    p.add_argument("--harga", default="15", help="harga mulai ribuan, contoh: 15")
    args = p.parse_args()
    kw = args.keyword.strip()
    random.seed(kw)
    print(f"\n=== 5 JUDUL untuk: {kw} ===\n")
    for i, t in enumerate(random.sample(JUDUL_TEMPLATE, 5), 1):
        print(f"{i}. {t.format(kw=kw, hrg=args.harga)}")
    tag = kw.replace(" ", "").lower()
    print("\n=== CAPTION ===\n")
    print(CAPTION_TEMPLATE.format(
        kw=kw, poin1="Bahan pilihan, kualitas terjaga",
        poin2="Harga bersahabat, cocok buat semua",
        poin3="Pesan gampang, fast respon",
        tag1=tag, tag2=args.niche))
    print("\n=== HASHTAG ===\n#%s #%s #fyp #viral #tiktokindonesia #umkmindonesia" % (tag, args.niche))
    print("\nTips handbook Ch 443: fokus 1 niche, posting tiap hari, ukur judul mana yang paling banyak di-klik/simpan.\n")

if __name__ == "__main__":
    main()
