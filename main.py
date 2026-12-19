"""

"""
import argparse
import gc
import inspect
import json
import os
import statistics
import time
import tracemalloc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import barang_backtracking as BT
import barang_dp as DP
import data_loader as DL
import rute_dnc as DNC
import rute_greedy as GR

UKURAN_RUTE = {"Kecil": 50, "Sedang": 250, "Besar": 1000, "Ekstrim": 5000}
UKURAN_BARANG = {"Kecil": (15, 150), "Sedang": (100, 1000),
                 "Besar": (500, 5000), "Ekstrim": (2000, 20000)}
BATAS_KANTOR_MS = 10_000
BATAS_HP_MS, BATAS_HP_MB, BATAS_HP_REK = 500, 64, 1000


def ukur(fn, ulang=3, batas_ulang_s=1.0, batas_mem_s=2.0):
    """Waktu: perf_counter (median beberapa kali kalau cepat).
    Memori: tracemalloc, dijalankan terpisah karena tracemalloc memperlambat program."""
    gc.collect()
    info = {"depth": 0}
    t = time.perf_counter()
    hasil = fn(info)
    waktu = (time.perf_counter() - t) * 1000
    daftar = [waktu]
    if waktu < batas_ulang_s * 1000:
        for _ in range(ulang - 1):
            t = time.perf_counter()
            fn({"depth": 0})
            daftar.append((time.perf_counter() - t) * 1000)
    gc.collect()
    info2 = {"depth": 0, "batas": batas_mem_s}
    tracemalloc.start()
    fn(info2)
    _, puncak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return dict(waktu_ms=statistics.median(daftar), mem_mb=puncak / 1024 ** 2,
                kedalaman=info["depth"], nilai=hasil[0], status=hasil[2])


def ukur_waktu(fn):
    info = {"depth": 0}
    t = time.perf_counter()
    hasil = fn(info)
    return (time.perf_counter() - t) * 1000, hasil[2]


def layak(r):
    ok = r["status"] == "selesai"
    kantor = ok and r["waktu_ms"] <= BATAS_KANTOR_MS
    hp = (ok and r["waktu_ms"] <= BATAS_HP_MS and r["mem_mb"] <= BATAS_HP_MB
          and r["kedalaman"] <= BATAS_HP_REK)
    return kantor, hp


def fn_rute(g, nama):
    if nama == "Divide and Conquer":
        return lambda info: DNC.dnc_rute(g, info)
    return lambda info: GR.greedy_dijkstra(g, info)


def fn_barang(b, nama, bt_detik):
    if nama == "Dynamic Programming":
        return lambda info: DP.dp_tabel(b, info)
    if nama == "DP 1 baris (hemat memori)":
        return lambda info: DP.dp_satu_baris(b, info)
    return lambda info: BT.backtracking(b, info, bt_detik)


def loc(fungsi):
    baris = [l for l in inspect.getsource(fungsi).splitlines()
             if l.strip() and not l.strip().startswith(("#", '"""'))]
    return len(baris)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="./data")
    ap.add_argument("--keluar", default="./hasil")
    ap.add_argument("--bt-detik", type=float, default=10.0,
                    help="batas waktu Backtracking sebelum dihentikan")
    ap.add_argument("--tanpa-sweep", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.keluar, exist_ok=True)

    nodes, edges, items = DL.muat_data(a.data)
    graf = DL.Graf(nodes, edges)
    print(f"Node: {len(nodes)}  Edge: {len(edges)}  Barang: {len(items)}")
    print(f"Kolom pembagi wilayah D&C: {graf.kunci_bagi}")

    baris = []
    # ------------------------------------------------ uji 4 ukuran
    for label, n in UKURAN_RUTE.items():
        g = graf.subset(n)
        for nama in ("Divide and Conquer", "Greedy"):
            r = ukur(fn_rute(g, nama))
            r.update(algoritma=nama, ukuran=label, n=len(g["ids"]), edge=len(g["U"]),
                     jenis="rute", tujuan=g["tujuan"])
            r["layak_kantor"], r["layak_hp"] = layak(r)
            baris.append(r)
            print(f"{nama:22s} {label:8s} n={r['n']:5d} {r['waktu_ms']:9.2f} ms "
                  f"{r['mem_mb']:7.2f} MB cost={r['nilai']:.2f}")
    for label, (n, W) in UKURAN_BARANG.items():
        b = DL.siapkan_barang(items, n, W)
        for nama in ("Dynamic Programming", "DP 1 baris (hemat memori)", "Backtracking"):
            r = ukur(fn_barang(b, nama, a.bt_detik))
            r.update(algoritma=nama, ukuran=label, n=n, edge=W, jenis="barang", tujuan="")
            r["layak_kantor"], r["layak_hp"] = layak(r)
            baris.append(r)
            print(f"{nama:26s} {label:8s} n={n:5d} W={W:6d} {r['waktu_ms']:9.2f} ms "
                  f"{r['mem_mb']:8.2f} MB nilai={r['nilai']} [{r['status']}]")
    hasil = pd.DataFrame(baris)
    hasil.to_csv(os.path.join(a.keluar, "hasil_uji.csv"), index=False)

    # ------------------------------------------------ validasi silang
    cek = {}
    for label, n in UKURAN_RUTE.items():
        s = hasil[(hasil.jenis == "rute") & (hasil.ukuran == label)]
        c = s.set_index("algoritma")["nilai"]
        cek[f"rute_{label}_cost_sama"] = bool(abs(c["Divide and Conquer"] - c["Greedy"]) < 1e-6)
    for label in UKURAN_BARANG:
        s = hasil[(hasil.jenis == "barang") & (hasil.ukuran == label)].set_index("algoritma")
        cek[f"barang_{label}_dp_sama"] = bool(
            s.loc["Dynamic Programming", "nilai"] == s.loc["DP 1 baris (hemat memori)", "nilai"])
        cek[f"barang_{label}_bt_optimal"] = bool(
            s.loc["Backtracking", "status"] == "selesai"
            and s.loc["Backtracking", "nilai"] == s.loc["Dynamic Programming", "nilai"])

    # ------------------------------------------------ sweep multi-skala (waktu saja)
    sweep = []
    if not a.tanpa_sweep:
        for n in (50, 100, 250, 500, 1000, 2000, 3500, 5000):
            g = graf.subset(n)
            for nama in ("Divide and Conquer", "Greedy"):
                ms, _ = ukur_waktu(fn_rute(g, nama))
                sweep.append(dict(jenis="rute", algoritma=nama, n=len(g["ids"]),
                                  edge=len(g["U"]), waktu_ms=ms))
        for n in (15, 50, 100, 250, 500, 1000, 1500, 2000):
            b = DL.siapkan_barang(items, n, 10 * n)
            for nama in ("Dynamic Programming", "DP 1 baris (hemat memori)"):
                ms, _ = ukur_waktu(fn_barang(b, nama, a.bt_detik))
                sweep.append(dict(jenis="barang", algoritma=nama, n=n, edge=10 * n, waktu_ms=ms))
        for n in range(10, 60, 4):
            b = DL.siapkan_barang(items, n, 10 * n)
            ms, st = ukur_waktu(fn_barang(b, "Backtracking", a.bt_detik))
            sweep.append(dict(jenis="barang", algoritma="Backtracking", n=n, edge=10 * n,
                              waktu_ms=ms, status=st))
            if st == "timeout":
                break
    sw = pd.DataFrame(sweep)
    sw.to_csv(os.path.join(a.keluar, "sweep.csv"), index=False)

    # aturan tambahan (pasangan wajib/terlarang) pada Backtracking, ukuran Kecil
    bk = DL.siapkan_barang(items, *UKURAN_BARANG["Kecil"])
    n0, _, st0 = BT.backtracking(bk, {"depth": 0}, a.bt_detik)
    n1, _, st1 = BT.backtracking(bk, {"depth": 0}, a.bt_detik, aturan=True)
    aturan_kecil = dict(nilai_tanpa_aturan=int(n0), nilai_dengan_aturan=int(n1), status=st1,
                        pasangan_wajib=sum(1 for x in bk["man"] if x >= 0),
                        pasangan_larang=sum(1 for x in bk["lar"] if x >= 0))
    ringkas = dict(cek=cek, aturan_kecil=aturan_kecil, bt_detik=a.bt_detik,
                   loc={"Divide and Conquer": loc(DNC.dnc_rute), "Greedy": loc(GR.greedy_dijkstra),
                        "Dynamic Programming": loc(DP.dp_tabel),
                        "DP 1 baris (hemat memori)": loc(DP.dp_satu_baris),
                        "Backtracking": loc(BT.backtracking)},
                   kolom_bagi=graf.kunci_bagi)
    if len(sw):
        ringkas.update(buat_grafik(sw, a.keluar))
    with open(os.path.join(a.keluar, "ringkasan.json"), "w") as f:
        json.dump(ringkas, f, indent=2, default=str)
    print("Validasi silang:", cek)
    print("Selesai. Keluaran di", a.keluar)


def kemiringan(x, y):
    x, y = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    return float(np.polyfit(x, y, 1)[0])


def buat_grafik(sw, keluar):
    out = {}
    warna = {"Divide and Conquer": "tab:red", "Greedy": "tab:blue",
             "Dynamic Programming": "tab:green", "DP 1 baris (hemat memori)": "tab:olive",
             "Backtracking": "tab:purple"}

    # --- rute: waktu vs (V+E) log V
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for nama in ("Divide and Conquer", "Greedy"):
        s = sw[(sw.jenis == "rute") & (sw.algoritma == nama)]
        ax.loglog(s.n, s.waktu_ms.clip(lower=0.01), "o-", color=warna[nama], label=f"{nama} (empiris)")
        teori = (s.n + s.edge) * np.log2(s.n)
        c = float(np.exp(np.mean(np.log(s.waktu_ms.clip(lower=0.01) / teori))))
        ax.loglog(s.n, c * teori, "--", color=warna[nama], alpha=.6, label=f"{nama} (teori c·(V+E)·log V)")
        out[f"slope_{nama}"] = kemiringan(s.n, s.waktu_ms.clip(lower=0.01))
        out[f"slope_teori_{nama}"] = kemiringan(s.n, c * teori)
    ax.set_xlabel("Jumlah simpul V"); ax.set_ylabel("Waktu (ms)")
    ax.set_title("Rute: waktu empiris vs kurva teoretis"); ax.grid(True, which="both", alpha=.3)
    ax.legend(fontsize=7); fig.tight_layout()
    fig.savefig(os.path.join(keluar, "grafik_rute.png"), dpi=150); plt.close(fig)

    # --- DP: waktu vs N*W
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for nama in ("Dynamic Programming", "DP 1 baris (hemat memori)"):
        s = sw[(sw.jenis == "barang") & (sw.algoritma == nama)]
        ns = s.n * s.edge
        y = s.waktu_ms.clip(lower=0.01)
        ax.loglog(ns, y, "o-", color=warna[nama], label=f"{nama} (empiris)")
        c = float(np.exp(np.mean(np.log(y / ns))))
        ax.loglog(ns, c * ns, "--", color=warna[nama], alpha=.6, label=f"{nama} (teori c·N·W)")
        out[f"slope_{nama}"] = kemiringan(ns, y)
        out[f"slope_teori_{nama}"] = 1.0
    ax.set_xlabel("N × W (jumlah sel tabel)"); ax.set_ylabel("Waktu (ms)")
    ax.set_title("DP: waktu empiris vs kurva teoretis O(N·W)"); ax.grid(True, which="both", alpha=.3)
    ax.legend(fontsize=7); fig.tight_layout()
    fig.savefig(os.path.join(keluar, "grafik_dp.png"), dpi=150); plt.close(fig)

    # --- Backtracking: waktu vs n (skala semilog), kurva 2^n
    s = sw[(sw.jenis == "barang") & (sw.algoritma == "Backtracking")]
    if len(s) >= 2:
        fig, ax = plt.subplots(figsize=(6.4, 4.2))
        y = s.waktu_ms.clip(lower=0.01)
        ax.semilogy(s.n, y, "o-", color=warna["Backtracking"], label="Backtracking (empiris)")
        selesai = s[s.get("status", "selesai") == "selesai"] if "status" in s else s
        if len(selesai) >= 2:
            c = float(np.exp(np.mean(np.log(selesai.waktu_ms.clip(lower=0.01) / 2.0 ** selesai.n))))
            ax.semilogy(s.n, c * 2.0 ** s.n, "--", color="gray", label="teori c·2^N (disesuaikan)")
            out["growth_per_barang"] = float(np.exp(np.polyfit(selesai.n, np.log(selesai.waktu_ms.clip(lower=0.01)), 1)[0]))
        ax.axhline(A_BATAS_MS(), color="k", ls=":", lw=1, label="batas waktu uji")
        ax.set_xlabel("Jumlah barang N"); ax.set_ylabel("Waktu (ms, skala log)")
        ax.set_title("Backtracking: pertumbuhan eksponensial"); ax.grid(True, alpha=.3)
        ax.legend(fontsize=7); fig.tight_layout()
        fig.savefig(os.path.join(keluar, "grafik_backtracking.png"), dpi=150); plt.close(fig)
    return out


def A_BATAS_MS():
    return BATAS_KANTOR_MS


if __name__ == "__main__":
    main()
