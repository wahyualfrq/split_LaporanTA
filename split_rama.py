#!/usr/bin/env python3
"""
split_rama.py - Pecah PDF Laporan TA final menjadi 8 file untuk folder RAMA:
1 Halaman judul luar, 2 Abstrak Indonesia, 3-7 Bab 1-5, 8 Daftar pustaka.

Pemakaian:
    python split_rama.py Laporan_TA_Wahyudi_Alfurqon.pdf
    python split_rama.py Laporan_TA_Wahyudi_Alfurqon.pdf --dry-run
    python split_rama.py Laporan.pdf --out Wahyudi_Alfurqon_2327250069/5_RAMA

Kebutuhan: pip install pypdf
"""
import argparse, os, re, sys
from pypdf import PdfReader, PdfWriter


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def find(pages, label, start, probe=6):
    t = norm(label)
    for i in range(start, len(pages)):
        lines = [norm(l) for l in pages[i].splitlines() if l.strip()]
        if t in lines[:probe]:
            return i
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default="Wahyudi_Alfurqon_2327250069/5_RAMA")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rd = PdfReader(a.pdf)
    n = len(rd.pages)
    pages = [(p.extract_text() or "") for p in rd.pages]

    abstrak = find(pages, "Abstrak", 2, 14)
    abstract = find(pages, "Abstract", 2, 14)
    # Bab dicari setelah daftar gambar agar tidak tertukar dengan Daftar Isi
    gambar = find(pages, "DAFTAR GAMBAR", 2)
    cur = (gambar if gambar is not None else 12) + 3
    bab = []
    for k in range(1, 6):
        r = find(pages, f"BAB {k}", cur)
        bab.append(r)
        if r is not None:
            cur = r + 1
    dp = find(pages, "DAFTAR PUSTAKA", cur)
    lamp = find(pages, "LAMPIRAN", (dp or cur) + 1)

    miss = [k for k, v in {"Abstrak": abstrak, "Abstract": abstract, "BAB 1": bab[0],
            "BAB 2": bab[1], "BAB 3": bab[2], "BAB 4": bab[3], "BAB 5": bab[4],
            "DAFTAR PUSTAKA": dp, "LAMPIRAN": lamp}.items() if v is None]
    if miss:
        print("GAGAL - judul tidak ditemukan:", ", ".join(miss))
        print("Pastikan ini PDF laporan TA final (ada BAB 1-5), bukan proposal.")
        sys.exit(1)

    spec = [
        ("01_Halaman_Judul_Luar", 0, 1),
        ("02_Abstrak_Indonesia", abstrak, abstract),
        ("03_Bab_1", bab[0], bab[1]),
        ("04_Bab_2", bab[1], bab[2]),
        ("05_Bab_3", bab[2], bab[3]),
        ("06_Bab_4", bab[3], bab[4]),
        ("07_Bab_5", bab[4], dp),
        ("08_Daftar_Pustaka", dp, lamp),
    ]
    print(f"Total halaman: {n}\n{'File':<26}Halaman PDF")
    for name, s, e in spec:
        print(f"{name:<26}{s+1}" + (f"-{e}" if e - s > 1 else ""))
    if a.dry_run:
        return
    os.makedirs(a.out, exist_ok=True)
    for name, s, e in spec:
        w = PdfWriter()
        for i in range(s, e):
            w.add_page(rd.pages[i])
        with open(os.path.join(a.out, name + ".pdf"), "wb") as f:
            w.write(f)
    print(f"\nSelesai: {len(spec)} file -> {a.out}")


if __name__ == "__main__":
    main()
