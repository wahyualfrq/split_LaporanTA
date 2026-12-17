#!/usr/bin/env python3
"""
split_laporan_ta.py - Pecah PDF Laporan TA menjadi 39 file bernomor sesuai
ketentuan UPT Perpustakaan (folder 1_Skripsi).

Pemakaian:
    python split_laporan_ta.py Laporan_TA_Wahyudi_Alfurqon.pdf
    python split_laporan_ta.py Laporan.pdf --dry-run          # hanya cek rentang halaman
    python split_laporan_ta.py Laporan.pdf --no-placeholder   # lewati file "tidak ada" (28-34 dst.)
    python split_laporan_ta.py Laporan.pdf --out Folder_Lain

Kebutuhan: pip install pypdf reportlab
Halaman ditemukan otomatis dari teks judul, bukan nomor halaman tetap,
jadi tetap jalan kalau jumlah halaman bergeser.
"""
import argparse, io, os, re, sys
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

NAMA, NPM = "Wahyudi_Alfurqon", "2327250069"
JUDUL_BAB = {
    "BAB 1": "PENDAHULUAN", "BAB 2": "LANDASAN TEORI", "BAB 3": "METODE PENELITIAN",
    "BAB 4": "HASIL DAN PEMBAHASAN", "BAB 5": "PENUTUP",
    "DAFTAR PUSTAKA": "DAFTAR PUSTAKA", "DAFTAR RIWAYAT HIDUP": "DAFTAR RIWAYAT HIDUP",
}


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def lines_of(text):
    return [norm(l) for l in text.splitlines() if l.strip()]


def find(pages, label, start, probe=6):
    """Halaman pertama (index 0) >= start yang memuat baris persis `label`
    pada beberapa baris awal halaman (judul halaman)."""
    t = norm(label)
    for i in range(start, len(pages)):
        if t in lines_of(pages[i])[:probe]:
            return i
    return None


def make_text_page(lines, big=22):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h / 2 + 20 * len(lines)
    for ln in lines:
        c.setFont("Times-Bold", big)
        c.drawCentredString(w / 2, y, ln)
        y -= big * 1.8
    c.showPage(); c.save(); buf.seek(0)
    return PdfReader(buf).pages[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default=f"{NAMA}_{NPM}")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-placeholder", action="store_true")
    a = ap.parse_args()

    rd = PdfReader(a.pdf)
    n = len(rd.pages)
    pages = [(p.extract_text() or "") for p in rd.pages]
    warn = []

    def need(label, start, probe=6):
        r = find(pages, label, start, probe)
        if r is None:
            warn.append(f"Anchor tidak ditemukan: '{label}' (cari mulai hal {start+1})")
        return r

    # --- cari anchor (index 0-based) ---
    abstrak = need("Abstrak", 5, 14)
    abstract = need("Abstract", 5, 14)
    kp = need("KATA PENGANTAR", 5)
    isi = need("DAFTAR ISI", 5)
    tabel = need("DAFTAR TABEL", 5)
    gambar = need("DAFTAR GAMBAR", 5)
    cur = (gambar or 12) + 3  # lewati 2 halaman pernyataan (keaslian, bebas plagiat)
    bab = []
    for k in range(1, 6):
        r = need(f"BAB {k}", cur)
        bab.append(r)
        if r is not None: cur = r + 1
    dp = need("DAFTAR PUSTAKA", cur); cur = (dp or cur) + 1
    lamp = need("LAMPIRAN", cur); cur = (lamp or cur) + 1
    loa = need("Lembar Persetujuan (LoA)", cur); cur = (loa or cur) + 1
    rh = need("Daftar Riwayat Hidup", cur); cur = (rh or cur) + 1
    kons = need("Lembar Konsultasi", cur); cur = (kons or cur) + 1
    kode = need("Kode Program", cur); cur = (kode or cur) + 1
    form = need("Form Hasil Pemeriksaan Tingkat Plagiarisme", cur); cur = (form or cur) + 1
    hasil = need("Laporan Hasil Pengecekan Plagiarisme", cur); cur = (hasil or cur) + 1
    notu = need("Notulen Tugas Akhir", cur)

    if any(v is None for v in [abstrak, abstract, kp, isi, tabel, gambar, dp, lamp, loa, rh, kons, kode, form, hasil, notu, *bab]):
        print("GAGAL - anchor berikut tidak ditemukan:")
        for w in warn: print("  -", w)
        sys.exit(1)

    S = lambda a_, b_: ("pdf", a_, b_)          # rentang halaman, 0-based, b eksklusif
    P = lambda *l: ("pembatas", list(l))        # halaman pembatas buatan
    X = lambda nama: ("kosong", nama)           # tidak ada di laporan ini

    spec = [
        ("01_Halaman_Judul_Luar", S(0, 1)),
        ("02_Halaman_Judul_Dalam", S(1, 2)),
        ("03_Halaman_Persetujuan_Softcover", S(2, 3)),
        ("04_Halaman_Persetujuan_Hardcover", S(2, 3)),
        ("05_Halaman_Pernyataan_Dewan_Penguji", S(3, 4)),
        ("06_Halaman_Pernyataan_Publikasi", S(4, 5)),
        ("07_Abstrak_Indonesia", S(abstrak, abstract)),
        ("08_Abstrak_Inggris", S(abstract, kp)),
        ("09_Kata_Pengantar", S(kp, isi)),
        ("10_Daftar_Isi", S(isi, tabel)),
        ("11_Daftar_Tabel", S(tabel, gambar)),
        ("12_Daftar_Gambar", S(gambar, gambar + 1)),
        ("13_Halaman_Pernyataan_Keaslian", S(gambar + 1, gambar + 2)),
        ("14_Pembatas_Bab_1", P("BAB 1", JUDUL_BAB["BAB 1"])),
        ("15_Bab_1_Pendahuluan", S(bab[0], bab[1])),
        ("16_Pembatas_Bab_2", P("BAB 2", JUDUL_BAB["BAB 2"])),
        ("17_Bab_2_Landasan_Teori", S(bab[1], bab[2])),
        ("18_Pembatas_Bab_3", P("BAB 3", JUDUL_BAB["BAB 3"])),
        ("19_Bab_3_Metode_Penelitian", S(bab[2], bab[3])),
        ("20_Pembatas_Bab_4", P("BAB 4", JUDUL_BAB["BAB 4"])),
        ("21_Bab_4_Hasil_dan_Pembahasan", S(bab[3], bab[4])),
        ("22_Pembatas_Bab_5", P("BAB 5", JUDUL_BAB["BAB 5"])),
        ("23_Bab_5_Penutup", S(bab[4], dp)),
        ("24_Pembatas_Daftar_Pustaka", P("DAFTAR PUSTAKA")),
        ("25_Daftar_Pustaka", S(dp, lamp)),
        ("26_Pembatas_Daftar_Riwayat_Hidup", P("DAFTAR RIWAYAT HIDUP")),
        ("27_Daftar_Riwayat_Hidup", S(rh, kons)),
        ("28_Lampiran_Identitas_Publikasi_dan_LoA", S(lamp, rh)),
        ("29_Lampiran_Kode_Program", S(kode, form)),
        ("30_Lampiran_Hasil_Uji", X("Lampiran Hasil Uji (tidak ada)")),
        ("31_Kontrak_Bimbingan", X("Kontrak Bimbingan (tidak ada)")),
        ("32_Lembar_Konsultasi", S(kons, kode)),
        ("33_Surat_Pengambilan_Data", X("Surat Pengambilan Data (tidak ada)")),
        ("34_Surat_Balasan_Perusahaan", X("Surat Balasan Perusahaan (tidak ada)")),
        ("35_Surat_Pernyataan_Bebas_Plagiat", S(gambar + 2, gambar + 3)),
        ("36_Form_Hasil_Pemeriksaan_Plagiarisme", S(form, hasil)),
        ("37_Laporan_Hasil_Plagiarisme", S(hasil, notu)),
        ("38_Notulen_Sidang_Tugas_Akhir", S(notu, n)),
        ("39_Gabungan_Tugas_Akhir_Final", S(0, n)),
    ]

    print(f"Total halaman PDF: {n}\n")
    print(f"{'No':<4}{'Nama file':<46}{'Halaman PDF'}")
    for name, s in spec:
        if s[0] == "pdf":
            ket = f"{s[1]+1}" if s[2] - s[1] == 1 else f"{s[1]+1}-{s[2]}"
        elif s[0] == "pembatas":
            ket = "(dibuat otomatis)"
        else:
            ket = "(placeholder)" + (" - dilewati" if a.no_placeholder else "")
        print(f"{name[:2]:<4}{name[3:]:<46}{ket}")
    if a.dry_run:
        return

    outdir = os.path.join(a.out, "1_Skripsi")
    os.makedirs(outdir, exist_ok=True)
    done = 0
    for name, s in spec:
        w = PdfWriter()
        if s[0] == "pdf":
            for i in range(s[1], s[2]): w.add_page(rd.pages[i])
        elif s[0] == "pembatas":
            w.add_page(make_text_page(s[1]))
        else:
            if a.no_placeholder: continue
            w.add_page(make_text_page([s[1].replace(" (tidak ada)", ""), "Tidak ada / tidak berlaku", "pada Tugas Akhir Jalur Publikasi"], 16))
        with open(os.path.join(outdir, name + ".pdf"), "wb") as f:
            w.write(f)
        done += 1
    print(f"\nSelesai: {done} file PDF -> {outdir}")
    print("Catatan: versi WORD dibuat terpisah dari file .docx (lihat petunjuk).")


if __name__ == "__main__":
    main()
