"""Pemuatan CSV, pembuatan subgraf, dan penyiapan data barang."""
import glob
import os
from collections import deque

import numpy as np
import pandas as pd


def _cari_kolom(df, kandidat, wajib=True):
    kecil = {c.lower().strip(): c for c in df.columns}
    for k in kandidat:
        if k in kecil:
            return kecil[k]
    for k in kandidat:                      # cadangan: cocok sebagian
        for lc, asli in kecil.items():
            if k in lc:
                return asli
    if wajib:
        raise KeyError(f"Kolom {kandidat} tidak ditemukan. Kolom tersedia: {list(df.columns)}")
    return None


def _file(folder, pola):
    hit = sorted(glob.glob(os.path.join(folder, pola)))
    if not hit:
        raise FileNotFoundError(f"File {pola} tidak ada di {folder}")
    return hit[0]


def muat_data(folder):
    nodes = pd.read_csv(_file(folder, "disaster_routing_nodes*.csv"))
    edges = pd.read_csv(_file(folder, "disaster_routing_edges*.csv"))
    items = pd.read_csv(_file(folder, "disaster_allocation_items*.csv"))
    return nodes, edges, items


class Graf:
    """Graf terarah. Semua id disimpan sebagai int Python biasa."""

    def __init__(self, nodes, edges):
        k_id = _cari_kolom(nodes, ["node_id", "id"])
        k_u = _cari_kolom(edges, ["u", "source", "from", "src", "start"])
        k_v = _cari_kolom(edges, ["v", "target", "to", "dst", "end"])
        k_c = _cari_kolom(edges, ["cost", "weight", "biaya", "distance"])
        k_x = _cari_kolom(nodes, ["x", "lon", "longitude", "zone_id"], wajib=False)
        self.kunci_bagi = k_x or k_id
        self.nodes = nodes
        self.k_id = k_id
        self.U = edges[k_u].astype(int).tolist()
        self.V = edges[k_v].astype(int).tolist()
        self.C = edges[k_c].astype(float).tolist()
        self.x = dict(zip(nodes[k_id].astype(int).tolist(),
                          nodes[self.kunci_bagi].astype(float).tolist()))
        self.adj = {}
        for u, v, c in zip(self.U, self.V, self.C):
            self.adj.setdefault(u, []).append(v)
        self.awal = int(nodes[k_id].min()) if 0 not in self.x else 0

    def subset(self, n):
        """n simpul pertama yang terjangkau dari simpul awal (BFS) + edge di dalamnya.
        Tujuan = simpul terakhir yang ditemukan BFS (selalu terjangkau)."""
        urut, S = [self.awal], {self.awal}
        q = deque([self.awal])
        while q and len(urut) < n:
            u = q.popleft()
            for v in self.adj.get(u, ()):
                if v not in S:
                    S.add(v)
                    urut.append(v)
                    q.append(v)
                    if len(urut) >= n:
                        break
        U, V, C = [], [], []
        for u, v, c in zip(self.U, self.V, self.C):
            if u in S and v in S:
                U.append(u); V.append(v); C.append(c)
        return dict(ids=urut, U=U, V=V, C=C, awal=self.awal, tujuan=urut[-1],
                    x={i: self.x.get(i, float(i)) for i in urut})


def siapkan_barang(items, n, W):
    """Ambil n barang pertama (items.head(n)).
    Kendala utama = batas berat W (dipakai DP dan Backtracking, jadi masalahnya sama).
    Kolom mandatory_partner_id / forbidden_partner_id disimpan sebagai aturan tambahan:
    man[i] = indeks barang pasangan yang WAJIB ikut dibawa bila barang i dibawa (-1 = tidak ada),
    lar[i] = indeks barang pasangan yang DILARANG ikut dibawa bersama barang i (-1 = tidak ada).
    Pasangan di luar n barang pertama diabaikan."""
    df = items.head(n)
    k_w = _cari_kolom(df, ["weight_kg", "weight", "berat"])
    k_v = _cari_kolom(df, ["urgency_value", "urgency", "value", "nilai"])
    k_idc = _cari_kolom(df, ["item_id", "id"], wajib=False)
    k_man = _cari_kolom(df, ["mandatory_partner_id", "mandatory"], wajib=False)
    k_for = _cari_kolom(df, ["forbidden_partner_id", "forbidden"], wajib=False)
    bobot = df[k_w].astype(float).to_numpy()
    nilai = df[k_v].astype(float).to_numpy()
    skala = 100
    for d in (0, 1, 2):          # skala supaya bobot desimal jadi bilangan bulat
        if np.allclose(bobot * 10 ** d, np.round(bobot * 10 ** d)):
            skala = 10 ** d
            break
    ids = df[k_idc].astype(int).tolist() if k_idc else list(range(1, len(df) + 1))
    pos = {iid: i for i, iid in enumerate(ids)}

    def partner(kol):
        if not kol:
            return [-1] * len(df)
        return [pos.get(int(p), -1) if int(p) != 0 else -1 for p in df[kol]]

    return dict(w=np.round(bobot * skala).astype(int).tolist(),
                v=np.round(nilai).astype(int).tolist(),
                W=int(W * skala), dasar_nilai=0, skala=skala,
                man=partner(k_man), lar=partner(k_for), n_asli=len(df))
