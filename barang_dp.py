"""Barang - Dynamic Programming (0/1 Knapsack): tabel penuh dan versi 1 baris."""
import numpy as np


def dp_tabel(b, info):
    w, v, W = b["w"], b["v"], b["W"]
    n = len(w)
    dtype = np.int32 if sum(v) < 2 ** 31 - 1 else np.int64
    T = np.zeros((n + 1, W + 1), dtype=dtype)     # tabel (N+1) x (W+1)
    for i in range(1, n + 1):
        wi, vi = w[i - 1], v[i - 1]
        T[i] = T[i - 1]
        if wi <= W:
            T[i, wi:] = np.maximum(T[i - 1, wi:], T[i - 1, : W + 1 - wi] + vi)
    terbaik = int(T[n, W])
    pilih, kap = [], W                            # telusuri balik
    for i in range(n, 0, -1):
        if T[i, kap] != T[i - 1, kap]:
            pilih.append(i - 1)
            kap -= w[i - 1]
    return terbaik + b["dasar_nilai"], pilih, "selesai"


def dp_satu_baris(b, info):
    """Varian hemat memori: hanya 1 baris (O(W))."""
    w, v, W = b["w"], b["v"], b["W"]
    dtype = np.int32 if sum(v) < 2 ** 31 - 1 else np.int64
    dp = np.zeros(W + 1, dtype=dtype)
    for wi, vi in zip(w, v):
        if wi <= W:
            dp[wi:] = np.maximum(dp[wi:], dp[: W + 1 - wi] + vi)
    return int(dp[W]) + b["dasar_nilai"], [], "selesai"
