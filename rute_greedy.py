"""Rute - Greedy (algoritma Dijkstra)."""
import heapq

INF = float("inf")


def greedy_dijkstra(g, info):
    adj = {}
    for u, v, c in zip(g["U"], g["V"], g["C"]):
        adj.setdefault(u, []).append((v, c))
    awal, tujuan = g["awal"], g["tujuan"]
    dist, par, selesai = {awal: 0.0}, {}, set()
    pq = [(0.0, awal)]
    while pq:
        d, u = heapq.heappop(pq)
        if u in selesai:
            continue
        selesai.add(u)
        if u == tujuan:
            break
        for v, c in adj.get(u, ()):
            nd = d + c
            if nd < dist.get(v, INF):
                dist[v] = nd
                par[v] = u
                heapq.heappush(pq, (nd, v))
    if tujuan not in dist:
        return INF, [], "tidak terjangkau"
    rute, n = [tujuan], tujuan
    while n != awal:
        n = par[n]
        rute.append(n)
    return dist[tujuan], rute[::-1], "selesai"
