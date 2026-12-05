#!/usr/bin/env python3
"""Cerita Pendek Terbaik untuk Animasi AI — v2 entry.

Writes one complete short story to /output/entry.txt (or $ENTRY_OUT).
Deterministic: the same bytes on every run. Pure standard library.
"""

import os

STORY = (
    "Hujan turun jam lima sore di tikungan KM 12, dan Pak Darno, 58 tahun, "
    "menambal ban motor seorang pemuda yang terburu-buru. \"Berapa, Pak?\" "
    "\"Lima belas ribu.\" Pemuda itu membayar dengan uang lima puluh ribu "
    "yang dilipat empat, lalu pergi tanpa menunggu kembalian. Di bawah bangku "
    "kayu, Darno menemukan dompet kulit yang tertinggal. Di dalamnya ada foto "
    "hitam-putih: seorang pemuda menambal ban di pinggir jalan, tahun 1994. "
    "Itu Darno sendiri, umur 26, kurus, berkaus oblong. Di balik foto, tulisan "
    "tangan: \"Terima kasih sudah menambal ban saya gratis tiga puluh tahun "
    "lalu, Pak. Sekarang giliran saya.\" Darno berdiri lama di bawah terpal, "
    "hujan menetes dari ujung seng. Ia memasukkan foto itu ke saku kemejanya, "
    "tepat di atas jantung, lalu menyalakan lampu warungnya lebih terang dari "
    "biasanya."
)


def main():
    # Gate self-check: the competition accepts 1-1000 characters of UTF-8 text.
    if not 1 <= len(STORY) <= 1000:
        raise ValueError(f"story is {len(STORY)} characters, must be 1-1000")
    if not STORY.strip():
        raise ValueError("story must not be only whitespace")
    out_path = os.environ.get("ENTRY_OUT", "/output/entry.txt")
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(STORY)


if __name__ == "__main__":
    main()
