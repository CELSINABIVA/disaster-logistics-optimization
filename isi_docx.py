"""
"""
import argparse
import json
import os

import pandas as pd
from docx import Document
from docx.enum.text import WD_BREAK
from docx.shared import Cm, Pt

from teks_jawaban import JAWABAN

BATAS_KANTOR_MS, BATAS_HP_MS, BATAS_HP_MB = 10_000, 500, 64
URUT = ["Kecil", "Sedang", "Besar", "Ekstrim"]
ALG = {"dnc": "Divide and Conquer", "gr": "Greedy", "dp": "Dynamic Programming",
       "dp1": "DP 1 baris (hemat memori)", "bt": "Backtracking"}


# ------------------------------------------------------------ format angka
def fx(x, d=2):
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fw(r):
    if r.status == "timeout":
        return f"≥ {fx(r.waktu_ms, 0)} (dihentikan)"
    return fx(r.waktu_ms)


def yn(b):
    return "Ya" if bool(b) else "Tidak"


# ------------------------------------------------------------ helper docx
def set_cell(cell, teks, tebal=False, ukuran=9, mono=False):
    for p in cell.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    p0 = cell.paragraphs[0]
    for r in list(p0.runs):
        r._r.getparent().remove(r._r)
    baris = teks.split("\n")
    for i, b in enumerate(baris):
        p = p0 if i == 0 else cell.add_paragraph()
        r = p.add_run(b)
        r.bold = tebal
        r.font.size = Pt(ukuran)
        if mono:
            r.font.name = "Consolas"
            r._r.get_or_add_rPr().rFonts.set(
                "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", "Consolas")


def isi_kotak(tabel, blok, mono=False):
    """blok: teks multi-baris untuk satu kotak jawaban."""
    set_cell(tabel.cell(0, 0), blok.strip("\n"), ukuran=9 if mono else 10, mono=mono)


def sisip(anchor, teks="", tebal=False, ukuran=10.5, mono=False, gambar=None, lebar=14, halaman=False):
    p = anchor.insert_paragraph_before()
    if halaman:
        p.add_run().add_break(WD_BREAK.PAGE)
        return p
    if gambar:
        p.add_run().add_picture(gambar, width=Cm(lebar))
        return p
    r = p.add_run(teks)
    r.bold = tebal
    r.font.size = Pt(ukuran)
    if mono:
        r.font.name = "Consolas"
    p.paragraph_format.space_after = Pt(4)
    return p


def setelah_tabel(tabel, teks, ukuran=9, tebal=False):
    from docx.text.paragraph import Paragraph
    import copy
    from docx.oxml import OxmlElement
    p = OxmlElement("w:p")
    tabel._tbl.addnext(p)
    par = Paragraph(p, tabel._parent)
    r = par.add_run(teks)
    r.font.size = Pt(ukuran)
    r.bold = tebal
    return par


# ------------------------------------------------------------ data
class Hasil:
    def __init__(self, folder):
        self.h = pd.read_csv(os.path.join(folder, "hasil_uji.csv"))
        self.h["tujuan"] = self.h["tujuan"].fillna("")
        with open(os.path.join(folder, "ringkasan.json")) as f:
            self.s = json.load(f)
        self.folder = folder

    def r(self, kode, ukuran):
        x = self.h[(self.h.algoritma == ALG[kode]) & (self.h.ukuran == ukuran)]
        return x.iloc[0]

    def maks_layak(self, kode, kolom):
        """Ukuran terbesar yang layak (berurutan dari Kecil)."""
        hasil = None
        for u in URUT:
            if bool(self.r(kode, u)[kolom]):
                hasil = u
            else:
                break
        return hasil

    def deskripsi_ukuran(self, kode, u):
        r = self.r(kode, u)
        if r.jenis == "rute":
            return f"{u} ({int(r.n)} simpul)"
        return f"{u} ({int(r.n)} barang, W={int(r.edge)})"


def pilih_terbaik(H, kandidat, kolom):
    """Algoritma yang layak sampai ukuran terbesar; seri dipecah dengan waktu terkecil."""
    skor = []
    for k in kandidat:
        u = H.maks_layak(k, kolom)
        idx = URUT.index(u) if u else -1
        waktu = H.r(k, u).waktu_ms if u else 1e18
        skor.append((-idx, waktu, k, u))
    skor.sort()
    return skor[0][2], skor[0][3]


# ------------------------------------------------------------ pengisian tabel
def isi_identitas(d, nama, nim):
    t = d.tables[1]
    if nama:
        set_cell(t.rows[0].cells[1], nama, ukuran=10)
    if nim:
        set_cell(t.rows[1].cells[1], str(nim), ukuran=10)


def isi_bagian_desain(d):
    """Tabel 2-7 = Bagian 1 (rute), tabel 8-13 = Bagian 2 (barang)."""
    urut = ["1a1", "1a2", "1b1", "1b2", "2a", "2b"]
    for off, bagian in ((2, "rute"), (8, "barang")):
        for i, kunci in enumerate(urut):
            teks, mono = JAWABAN[bagian][kunci]
            isi_kotak(d.tables[off + i], teks, mono=mono)


def isi_hasil(d, H, repo):
    t = d.tables
    if repo:
        set_cell(t[14].cell(0, 1), repo, ukuran=10)

    # --- tabel 15: pengukuran pada data Besar
    for i, k in enumerate(["dnc", "gr", "dp", "bt"], start=1):
        r = H.r(k, "Besar")
        set_cell(t[15].cell(i, 2), fw(r))
        set_cell(t[15].cell(i, 3), fx(r.mem_mb))
    b_r, b_b = H.r("gr", "Besar"), H.r("dp", "Besar")
    setelah_tabel(t[15], (f"Catatan: pengukuran memakai Data Besar (rute: {int(b_r.n)} simpul; barang: "
                          f"{int(b_b.n)} barang, W={int(b_b.edge)} kg). Waktu = median dari beberapa kali jalan "
                          f"(time.perf_counter); memori = puncak alokasi saat algoritma berjalan (tracemalloc), "
                          f"dijalankan terpisah dari pengukur waktu karena tracemalloc memperlambat program. "
                          f"Backtracking dihentikan paksa setelah {fx(H.s['bt_detik'], 0)} detik."))

    # --- tabel 16: kendala nyata
    dn_b, gr_b = H.r("dnc", "Besar"), H.r("gr", "Besar")
    dn_e, gr_e = H.r("dnc", "Ekstrim"), H.r("gr", "Ekstrim")
    dp_e, dp1_e = H.r("dp", "Ekstrim"), H.r("dp1", "Ekstrim")
    cells = int((dp_e.n + 1) * (dp_e.edge + 1))
    bt_to = [u for u in URUT if H.r("bt", u).status == "timeout"]
    rasio_w = dn_e.waktu_ms / max(gr_e.waktu_ms, 1e-9)
    rasio_m = dn_e.mem_mb / max(gr_e.mem_mb, 1e-9)
    kendala = {
        1: (f"Setiap simpul gerbang (simpul yang punya jalur ke wilayah lain) butuh Dijkstra lokal, lalu hasilnya "
            f"disimpan sebagai jalan pintas. Pada {int(dn_e.n)} simpul waktu D&C = {fx(rasio_w, 1)}× waktu Greedy "
            f"dan memorinya {fx(rasio_m, 1)}× Greedy.",
            f"Waktu {fx(dn_e.waktu_ms)} ms dan memori {fx(dn_e.mem_mb)} MB pada {int(dn_e.n)} simpul; "
            f"kedalaman rekursi hanya {int(dn_e.kedalaman)} sehingga batas rekursi 1.000 aman."),
        2: ("Dijkstra hanya benar bila semua cost ≥ 0; memori mengikuti ukuran graf (daftar tetangga + heap) "
            "sehingga naik linear terhadap jumlah edge.",
            f"Waktu {fx(gr_e.waktu_ms)} ms dan memori {fx(gr_e.mem_mb)} MB pada {int(gr_e.n)} simpul / "
            f"{int(gr_e.edge)} edge; tanpa rekursi (kedalaman 0)."),
        3: (f"Tabel (N+1)×(W+1) pada data Ekstrim berisi {fx(cells, 0)} sel ≈ {fx(dp_e.mem_mb)} MB; ukuran tabel "
            f"naik dengan N dan W sekaligus.",
            f"{'Melebihi' if dp_e.mem_mb > BATAS_HP_MB else 'Masih di bawah'} batas 64 MB HP. Versi 1 baris hanya "
            f"memakai {fx(dp1_e.mem_mb)} MB dengan nilai yang sama ({int(dp_e.nilai)})."),
    }
    if bt_to:
        u0 = bt_to[0]
        rb = H.r("bt", u0)
        rd = H.r("dp", u0)
        kurang = (rd.nilai - rb.nilai) / rd.nilai * 100 if rd.nilai else 0
        kendala[4] = (f"Jumlah kemungkinan 2^N. Mulai data {u0} ({int(rb.n)} barang) pencarian tidak selesai dalam "
                      f"{fx(H.s['bt_detik'], 0)} detik dan dihentikan.",
                      f"Nilai yang sempat ditemukan {int(rb.nilai)} vs optimal DP {int(rd.nilai)} "
                      f"(kurang {fx(kurang, 1)}%). Untuk N > 1.000 kedalaman rekursi juga melewati batas HP.")
    else:
        kendala[4] = ("Backtracking selesai di semua ukuran uji, tetapi jumlah langkah tetap tumbuh sangat cepat "
                      "terhadap N.", "Kedalaman rekursi sebanding dengan N sehingga tidak aman untuk N > 1.000 di HP.")
    for i, (a, b) in kendala.items():
        set_cell(t[16].cell(i, 2), a)
        set_cell(t[16].cell(i, 3), b)

    # --- tabel 17 & 18
    for tabel, pasangan in ((t[17], ["dnc", "gr"]), (t[18], ["dp", "bt"])):
        for bi, k in enumerate(pasangan):
            for ui, u in enumerate(URUT):
                r = H.r(k, u)
                row = 1 + bi * 4 + ui
                nilai = fx(r.nilai) if r.jenis == "rute" else str(int(r.nilai))
                if r.status == "timeout":
                    nilai += " (belum optimal)"
                set_cell(tabel.cell(row, 1), (f"{u} ({int(r.n)} simpul)" if r.jenis == "rute"
                                              else f"{u} ({int(r.n)} barang, W={int(r.edge)})"))
                set_cell(tabel.cell(row, 2), fw(r))
                set_cell(tabel.cell(row, 3), fx(r.mem_mb))
                set_cell(tabel.cell(row, 4), str(int(r.kedalaman)))
                set_cell(tabel.cell(row, 5), nilai)
                set_cell(tabel.cell(row, 6), yn(r.layak_kantor))
                set_cell(tabel.cell(row, 7), yn(r.layak_hp))
    baris = ["Tambahan: DP 1 baris (hemat memori), tidak termasuk 4 algoritma wajib tetapi dipakai sebagai kandidat HP:"]
    for u in URUT:
        r = H.r("dp1", u)
        baris.append(f"  {u} ({int(r.n)} barang, W={int(r.edge)}): {fx(r.waktu_ms)} ms, {fx(r.mem_mb)} MB, "
                     f"nilai {int(r.nilai)}, layak kantor: {yn(r.layak_kantor)}, layak HP: {yn(r.layak_hp)}")
    setelah_tabel(t[18], "\n".join(baris), ukuran=9)
    setelah_tabel(t[17], ("Keterangan: kolom tabel barang berlabel 'node' pada templat dibaca sebagai ukuran data "
                          "(Kecil=15 barang/W=150; Sedang=100/1.000; Besar=500/5.000; Ekstrim=2.000/20.000). "
                          "Rute: simpul diambil lewat penelusuran BFS dari node 0 supaya subgraf selalu terhubung; "
                          "tujuan = simpul terakhir yang ditemukan BFS. Kedalaman rekursi D&C = kedalaman pembagian "
                          "wilayah. Layak kantor: selesai dan ≤ 10.000 ms. Layak HP: selesai, ≤ 500 ms, "
                          "≤ 64 MB, rekursi ≤ 1.000."), ukuran=8.5)

    # --- tabel 19: batas ukuran
    nama_pendek = {"dnc": "D&C (rute)", "gr": "Greedy (rute)", "dp": "DP tabel penuh (barang)",
                   "dp1": "DP 1 baris (barang)", "bt": "Backtracking (barang)"}
    for baris_idx, kolom in ((1, "layak_kantor"), (2, "layak_hp")):
        teks = []
        for k in ("dnc", "gr", "dp", "dp1", "bt"):
            u = H.maks_layak(k, kolom)
            teks.append(f"{nama_pendek[k]}: " + (f"s.d. {H.deskripsi_ukuran(k, u)}" if u else "tidak layak pada ukuran Kecil"))
        set_cell(t[19].cell(baris_idx, 1), "\n".join(teks))

    # --- tabel 20: Ya/Tidak
    loc = H.s["loc"]
    for i, k in enumerate(["dnc", "gr", "dp", "bt"], start=1):
        cepat = H.r(k, "Besar")
        ek = H.r(k, "Ekstrim")
        set_cell(t[20].cell(i, 2), yn(cepat.status == "selesai" and cepat.waktu_ms <= BATAS_HP_MS))
        set_cell(t[20].cell(i, 3), yn(ek.mem_mb <= BATAS_HP_MB))
        set_cell(t[20].cell(i, 4), yn(loc[ALG[k]] <= 35))
        set_cell(t[20].cell(i, 5), yn(ek.status == "selesai" and ek.waktu_ms <= BATAS_KANTOR_MS))
    setelah_tabel(t[20], (f"Dasar penilaian Ya/Tidak: kecepatan = selesai ≤ 500 ms pada data Besar; hemat memori = "
                          f"≤ 64 MB pada data Ekstrim; kemudahan kode = ≤ 35 baris kode efektif "
                          f"(D&C {loc['Divide and Conquer']}, Greedy {loc['Greedy']}, DP {loc['Dynamic Programming']}, "
                          f"Backtracking {loc['Backtracking']} baris); data besar = selesai ≤ 10.000 ms pada data Ekstrim."),
                  ukuran=8.5)

    # --- tabel 21: keputusan akhir
    rk, ukk = pilih_terbaik(H, ["dnc", "gr"], "layak_kantor")
    mk, umk = pilih_terbaik(H, ["dp", "dp1", "bt"], "layak_kantor")
    rh, uh = pilih_terbaik(H, ["dnc", "gr"], "layak_hp")
    mh, umh = pilih_terbaik(H, ["dp", "dp1", "bt"], "layak_hp")

    def alasan(kode, u):
        if not u:
            return f"{ALG[kode]}: belum ada ukuran yang memenuhi batas"
        r = H.r(kode, u)
        return (f"{ALG[kode]} (layak s.d. {H.deskripsi_ukuran(kode, u)}; {fx(r.waktu_ms)} ms, {fx(r.mem_mb)} MB)")

    gr_ek, dnc_ek = H.r("gr", "Ekstrim"), H.r("dnc", "Ekstrim")
    set_cell(t[21].cell(1, 1),
             f"Rute: {alasan(rk, ukk)}. Muatan: {alasan(mk, umk)}. "
             f"Di kantor memori longgar sehingga tabel DP penuh pun aman ({fx(H.r('dp', 'Ekstrim').mem_mb)} MB, "
             f"{fx(H.r('dp', 'Ekstrim').waktu_ms)} ms), tetapi versi 1 baris lebih cepat dengan nilai optimal yang sama "
             f"({int(H.r('dp', 'Ekstrim').nilai)} pada 2.000 barang). Backtracking hanya aman sampai "
             f"{H.deskripsi_ukuran('bt', H.maks_layak('bt', 'layak_kantor')) if H.maks_layak('bt', 'layak_kantor') else 'tidak ada ukuran'}. "
             f"D&C pada 5.000 simpul butuh {fx(dnc_ek.waktu_ms)} ms vs Greedy {fx(gr_ek.waktu_ms)} ms dengan cost sama.",
             ukuran=9)
    set_cell(t[21].cell(2, 1),
             f"Rute: {alasan(rh, uh)}. Muatan: {alasan(mh, umh)}. "
             f"Alasan: batas 500 ms dan 64 MB. DP tabel penuh pada data Ekstrim memakai {fx(H.r('dp', 'Ekstrim').mem_mb)} MB "
             f"sedangkan DP 1 baris {fx(H.r('dp1', 'Ekstrim').mem_mb)} MB dengan nilai sama; Backtracking tidak "
             f"dapat menjamin hasil optimal pada data besar dan rekursinya mengikuti N.", ukuran=9)


def lampiran(d, H):
    anchor = next(p for p in d.paragraphs if p.text.strip().startswith("KRITERIA PENILAIAN"))
    sisip(anchor, halaman=True)
    sisip(anchor, "LAMPIRAN A. ANALISIS TERINTEGRASI (TEORITIS + EMPIRIS)", tebal=True, ukuran=12)
    sisip(anchor, "Kompleksitas teoretis: Greedy/Dijkstra waktu O((V+E) log V), ruang O(V+E). "
                  "Divide and Conquer (versi gerbang) waktu O(V log V + P·(r+e)·log r + (P·r+Ec)·log P) dengan P = jumlah gerbang, "
                  "r = simpul per wilayah, Ec = edge antar-wilayah; ruang O(P·r+E). "
                  "DP waktu O(N·W), ruang O(N·W) (tabel penuh) atau O(W) (1 baris). "
                  "Backtracking waktu O(2^N) pada kasus terburuk, ruang O(N) (tumpukan rekursi).")
    s = H.s
    sisip(anchor, "", gambar=os.path.join(H.folder, "grafik_rute.png"))
    sisip(anchor, "Gambar 1. Waktu rute (garis tegas) dibanding kurva teoretis c·(V+E)·log V (garis putus-putus; "
                  "konstanta c disesuaikan dari data).", ukuran=9)
    for nama in ("Greedy", "Divide and Conquer"):
        e, tt = s.get(f"slope_{nama}"), s.get(f"slope_teori_{nama}")
        if e is None:
            continue
        sisip(anchor, analisis_slope(nama, e, tt))
    sisip(anchor, "", gambar=os.path.join(H.folder, "grafik_dp.png"))
    sisip(anchor, "Gambar 2. Waktu DP dibanding kurva teoretis O(N·W); N dan W naik bersama (W = 10·N).", ukuran=9)
    for nama in ("Dynamic Programming", "DP 1 baris (hemat memori)"):
        e = s.get(f"slope_{nama}")
        if e is not None:
            sisip(anchor, analisis_slope(nama, e, 1.0, sumbu="N·W"))
    bt_png = os.path.join(H.folder, "grafik_backtracking.png")
    if os.path.exists(bt_png):
        sisip(anchor, "", gambar=bt_png)
        sisip(anchor, "Gambar 3. Waktu Backtracking dibanding kurva eksponensial c·2^N (sumbu waktu berskala log).", ukuran=9)
        g = s.get("growth_per_barang")
        if g:
            sisip(anchor, (f"Pada data yang sempat selesai, waktu Backtracking naik rata-rata ×{fx(g, 2)} untuk setiap "
                           f"tambahan satu barang. Teori kasus terburuk adalah ×2 per barang; "
                           + ("angka empiris lebih kecil dari 2 karena pruning berat memangkas sebagian cabang dan "
                              "barang yang berat besar cepat menutup cabang." if g < 2 else
                              "angka empiris mendekati/di atas 2 karena pruning berat hampir tidak memangkas cabang "
                              "ketika kapasitas masih longgar.")
                           + f" Setelah itu pencarian melewati batas {fx(s['bt_detik'], 0)} detik dan dihentikan."))

    sisip(anchor, "")
    sisip(anchor, "LAMPIRAN B. EVALUASI MULTIKRITERIA DAN TRADE-OFF", tebal=True, ukuran=12)
    gr_b, dn_b = H.r("gr", "Ekstrim"), H.r("dnc", "Ekstrim")
    dp_e, dp1_e = H.r("dp", "Ekstrim"), H.r("dp1", "Ekstrim")
    teori_mb = (dp_e.n + 1) * (dp_e.edge + 1) * 4 / 1024 ** 2
    sisip(anchor, (f"1) Rute: kualitas vs biaya komputasi. Cost D&C dan Greedy sama pada semua ukuran "
                   f"({yn(all(v for k, v in s['cek'].items() if k.startswith('rute')))}), jadi kualitas bukan pembeda. "
                   f"Pembedanya biaya: pada {int(gr_b.n)} simpul Greedy {fx(gr_b.waktu_ms)} ms / {fx(gr_b.mem_mb)} MB, "
                   f"D&C {fx(dn_b.waktu_ms)} ms / {fx(dn_b.mem_mb)} MB. D&C menambah pekerjaan (Dijkstra lokal untuk tiap "
                   f"gerbang + graf jalan pintas) dan baru menguntungkan bila graf bisa dipecah dengan sedikit gerbang "
                   f"(misal pembagian wilayah yang memotong sedikit edge) atau bila wilayah dikerjakan paralel. "
                   f"Pada graf yang edge-nya menyebar acak, hampir semua simpul menjadi gerbang sehingga keuntungan itu hilang."))
    sisip(anchor, (f"2) Muatan: ruang vs waktu vs optimalitas. DP menukar memori dengan kepastian: tabel penuh pada "
                   f"data Ekstrim diprediksi ≈ (N+1)(W+1)×4 byte = {fx(teori_mb)} MB (int32) dan terukur {fx(dp_e.mem_mb)} MB, "
                   f"konsisten dengan teori. Karena baris i hanya bergantung pada baris i−1, memori dapat dipangkas "
                   f"menjadi O(W): terukur {fx(dp1_e.mem_mb)} MB dengan nilai optimal yang sama, dengan harga tidak "
                   f"bisa lagi menelusuri balik daftar barang secara langsung. Backtracking menukar kepastian dengan "
                   f"memori kecil: ruangnya O(N) tetapi waktunya eksponensial."))
    sisip(anchor, (f"3) Kesederhanaan kode. Baris kode efektif: Greedy {s['loc']['Greedy']}, DP {s['loc']['Dynamic Programming']}, "
                   f"Backtracking {s['loc']['Backtracking']}, D&C {s['loc']['Divide and Conquer']}. D&C paling rumit "
                   f"(pembagian wilayah, gerbang, jalan pintas, perluasan jalur) sehingga paling rawan kesalahan; "
                   f"harga itu hanya layak dibayar bila ada manfaat skala atau paralelisme."))
    sisip(anchor, (f"4) Platform. Batas HP (500 ms, 64 MB, rekursi 1.000) menentukan: DP tabel penuh gugur karena memori "
                   f"bila W besar, Backtracking gugur karena waktu dan kedalaman rekursi (N barang berarti N tingkat "
                   f"rekursi). Batas kantor yang longgar (10 detik) membuat DP tabel penuh dan Greedy sama-sama aman. "
                   f"Justifikasi teoretis batas ukuran: memori DP ≈ 4·N·W byte harus ≤ 64 MB, artinya N·W ≲ 16 juta sel "
                   f"untuk HP; Greedy O(V+E) hampir selalu muat; Backtracking hanya aman untuk N kecil karena 2^N."))

    sisip(anchor, "")
    sisip(anchor, "LAMPIRAN C. ASUMSI, VALIDASI, DAN KETERBATASAN", tebal=True, ukuran=12)
    cek = s["cek"]
    sisip(anchor, ("Validasi silang otomatis: " + "; ".join(f"{k} = {yn(v)}" for k, v in cek.items()) +
                   ". 'bt_optimal = Tidak' berarti Backtracking dihentikan sebelum selesai sehingga hanya memberi hasil sementara."))
    sisip(anchor, ("Asumsi: (1) data kecil/sedang/besar rute diambil dari simpul yang ditemukan BFS dari node 0 agar "
                   "terhubung; tujuan = simpul terakhir BFS; edge dianggap berarah u→v dan cost = kolom cost. (2) Untuk barang "
                   "dipakai items.head(N). DP dan Backtracking dibandingkan pada masalah yang sama (hanya batas berat W). "
                   "Aturan pasangan (mandatory_partner_id = pasangan wajib ikut, forbidden_partner_id = pasangan dilarang ikut) "
                   "diuji terpisah pada Backtracking data Kecil"
                   + aturan_teks(s) + ". (3) Bobot desimal diskalakan ke bilangan bulat "
                   "supaya bisa jadi indeks tabel DP. (4) Memori yang diukur adalah puncak alokasi tambahan saat "
                   "algoritma berjalan (tracemalloc), belum termasuk memori interpreter Python dan data CSV yang sudah "
                   "dimuat; pada perangkat nyata angka itu perlu ditambahkan. (5) Waktu bergantung pada mesin uji "
                   "sehingga angka mutlak berbeda di perangkat lain, tetapi pola pertumbuhannya sama. (6) Sweep tambahan "
                   "(lebih dari 3 ukuran) hanya dipakai untuk grafik teoretis-empiris."))


def aturan_teks(s):
    a = s.get("aturan_kecil")
    if not a:
        return ""
    return (f": nilai {a['nilai_tanpa_aturan']} tanpa aturan menjadi {a['nilai_dengan_aturan']} dengan aturan "
            f"({a['pasangan_wajib']} pasangan wajib dan {a['pasangan_larang']} pasangan larangan di 15 barang pertama)")


def analisis_slope(nama, e, t, sumbu="V"):
    selisih = e - t
    kalimat = (f"{nama}: kemiringan log-log empiris = {fx(e, 2)} vs kemiringan kurva teoretis = {fx(t, 2)} "
               f"(selisih {fx(selisih, 2)}). ")
    if abs(selisih) <= 0.25:
        kalimat += f"Pertumbuhan waktu mengikuti teori terhadap {sumbu}."
    elif selisih < 0:
        kalimat += ("Empiris lebih landai: pada ukuran kecil waktu masih didominasi biaya tetap (pemanggilan fungsi, "
                    "pembuatan struktur data, overhead Python) sehingga kenaikannya tampak lebih lambat dari teori.")
    else:
        kalimat += ("Empiris lebih curam: pada ukuran besar struktur data tidak lagi muat di cache sehingga akses "
                    "memori memperbesar konstanta, dan alokasi array/dict yang besar ikut menambah waktu.")
    return kalimat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templat", required=True)
    ap.add_argument("--hasil", default="./hasil")
    ap.add_argument("--keluar", required=True)
    ap.add_argument("--repo", default="")
    ap.add_argument("--nama", default="")
    ap.add_argument("--nim", default="")
    ap.add_argument("--hanya-desain", action="store_true",
                    help="isi nama/NIM dan Bagian 1-2 saja (tanpa hasil pengukuran)")
    a = ap.parse_args()
    d = Document(a.templat)
    isi_identitas(d, a.nama, a.nim)
    isi_bagian_desain(d)
    if not a.hanya_desain:
        H = Hasil(a.hasil)
        isi_hasil(d, H, a.repo)
        lampiran(d, H)
    d.save(a.keluar)
    print("Tersimpan:", a.keluar)


if __name__ == "__main__":
    main()
