"""Rute - Divide and Conquer (pembagian wilayah + gerbang + jalan pintas)."""
import heapq

INF = float("inf")


def dnc_rute(g, info, ukuran_daun=32):
    ids, awal, tujuan = g["ids"], g["awal"], g["tujuan"]
    urut = sorted(ids, key=lambda n: g["x"][n])
    wilayah, cacah = {}, [0]

    def bagi(lo, hi, dalam):                      # DIVIDE (rekursif)
        info["depth"] = max(info.get("depth", 0), dalam)
        if hi - lo <= ukuran_daun:
            rid = cacah[0]
            cacah[0] += 1
            for i in range(lo, hi):
                wilayah[urut[i]] = rid
            return
        mid = (lo + hi) // 2
        bagi(lo, mid, dalam + 1)
        bagi(mid, hi, dalam + 1)

    bagi(0, len(urut), 1)

    dalam_w, silang = {}, {}
    gerbang = {awal, tujuan}
    for u, v, c in zip(g["U"], g["V"], g["C"]):
        if wilayah[u] == wilayah[v]:
            dalam_w.setdefault(u, []).append((v, c))
        else:
            silang.setdefault(u, []).append((v, c))
            gerbang.add(u)
            gerbang.add(v)

    pintas, par_lokal = {}, {}                    # CONQUER: jarak di dalam wilayah
    for p in gerbang:
        dist, par, selesai, pq = {p: 0.0}, {}, set(), [(0.0, p)]
        while pq:
            d, u = heapq.heappop(pq)
            if u in selesai:
                continue
            selesai.add(u)
            for v, c in dalam_w.get(u, ()):
                nd = d + c
                if nd < dist.get(v, INF):
                    dist[v] = nd
                    par[v] = u
                    heapq.heappush(pq, (nd, v))
        pintas[p] = [(q, d) for q, d in dist.items() if q != p and q in gerbang]
        par_lokal[p] = par

    dist, via, selesai, pq = {awal: 0.0}, {}, set(), [(0.0, awal)]   # COMBINE
    while pq:
        d, u = heapq.heappop(pq)
        if u in selesai:
            continue
        selesai.add(u)
        if u == tujuan:
            break
        for q, c in pintas.get(u, ()):
            if d + c < dist.get(q, INF):
                dist[q] = d + c
                via[q] = (u, "p")
                heapq.heappush(pq, (d + c, q))
        for q, c in silang.get(u, ()):
            if d + c < dist.get(q, INF):
                dist[q] = d + c
                via[q] = (u, "s")
                heapq.heappush(pq, (d + c, q))
    if tujuan not in dist:
        return INF, [], "tidak terjangkau"

    rute, n = [tujuan], tujuan                    # perluas jalan pintas jadi jalur asli
    while n != awal:
        p, jenis = via[n]
        if jenis == "p":
            seg, m = [], n
            while m != p:
                m = par_lokal[p][m]
                seg.append(m)
            rute.extend(seg)
        else:
            rute.append(p)
        n = p
    return dist[tujuan], rute[::-1], "selesai"
