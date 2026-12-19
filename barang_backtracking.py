"""Barang - Backtracking dengan pruning kapasitas."""
import sys
import time


class Timeout(Exception):
    """Dilempar bila pencarian melewati batas waktu."""


def backtracking(b, info, batas_detik=10.0, aturan=False):
    """Backtracking 0/1 knapsack. aturan=False: hanya batas berat (sama dengan DP).
    aturan=True : tambah aturan pasangan (forbidden = tidak boleh bersama, mandatory = wajib ikut)."""
    w, v, W = b["w"], b["v"], b["W"]
    man, lar = b.get("man"), b.get("lar")
    n = len(w)
    sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))
    batas = info.get("batas", batas_detik)
    t0 = time.perf_counter()
    cacah = [0]
    terbaik = [0]
    cur, sel = [], [[]]
    dipilih = [False] * n
    blok = [0] * n                      # berapa barang terpilih yang melarang barang ini

    def sah():                          # semua pasangan wajib sudah ikut?
        return all(man[j] < 0 or dipilih[man[j]] for j in cur)

    def cari(i, berat, nilai):
        if i > info.get("depth", 0):
            info["depth"] = i
        cacah[0] += 1
        if not (cacah[0] & 8191) and time.perf_counter() - t0 > batas:
            raise Timeout
        if nilai > terbaik[0] and (not aturan or sah()):
            terbaik[0] = nilai
            sel[0] = cur.copy()
        if i == n:
            return
        boleh = berat + w[i] <= W       # pruning: tidak melebihi W
        if boleh and aturan:
            boleh = blok[i] == 0 and (lar[i] < 0 or not dipilih[lar[i]])
        if boleh:                       # cabang AMBIL
            cur.append(i)
            dipilih[i] = True
            if aturan and lar[i] >= 0:
                blok[lar[i]] += 1
            cari(i + 1, berat + w[i], nilai + v[i])
            if aturan and lar[i] >= 0:
                blok[lar[i]] -= 1
            dipilih[i] = False
            cur.pop()
        cari(i + 1, berat, nilai)       # cabang TIDAK AMBIL

    try:
        cari(0, 0, 0)
        status = "selesai"
    except Timeout:
        status = "timeout"
    return terbaik[0] + b["dasar_nilai"], sel[0], status
