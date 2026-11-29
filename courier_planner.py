"""Intelligent Courier Planning System (Capstone)
Pipeline: Merge Sort (prioritise) -> 0/1 Knapsack DP (pack) ->
          Dijkstra (shortest paths) -> Nearest-Neighbour TSP (route)
"""
import heapq, json, random, time, argparse, os
from dataclasses import dataclass


# ---------------- Phase 1: data model ----------------
@dataclass
class Parcel:
    pid: int
    weight: int      # kg
    priority: int    # 1 (low) .. 5 (urgent)
    deadline: int    # hours from now
    dest: int        # graph node id (0 is the depot)

    @property
    def value(self):  # DP "value": urgent + near-deadline parcels are worth more
        return self.priority * 10 + max(0, 24 - self.deadline)


def generate_dataset(n_parcels, n_nodes, seed=42):
    rnd = random.Random(seed)
    parcels = [Parcel(i + 1, rnd.randint(1, 15), rnd.randint(1, 5),
                      rnd.randint(1, 24), rnd.randint(1, n_nodes - 1))
               for i in range(n_parcels)]
    edges = set()
    for u in range(1, n_nodes):                      # ensure connectivity
        edges.add((rnd.randint(0, u - 1), u, rnd.randint(2, 30)))
    for _ in range(n_nodes * 2):                     # extra roads
        u, v = rnd.sample(range(n_nodes), 2)
        edges.add((u, v, rnd.randint(2, 30)))
    return parcels, sorted(edges)


def build_graph(n_nodes, edges):
    g = {i: [] for i in range(n_nodes)}
    for u, v, w in edges:
        g[u].append((v, w)); g[v].append((u, w))     # undirected roads
    return g


# ---------------- Phase 2: sorting + knapsack ----------------
def merge_sort(items, key):
    """Stable O(n log n) merge sort."""
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    L, R = merge_sort(items[:mid], key), merge_sort(items[mid:], key)
    out, i, j = [], 0, 0
    while i < len(L) and j < len(R):
        if key(L[i]) <= key(R[j]): out.append(L[i]); i += 1
        else: out.append(R[j]); j += 1
    return out + L[i:] + R[j:]


def prioritise(parcels):
    # earliest deadline first, ties -> higher priority first
    return merge_sort(parcels, key=lambda p: (p.deadline, -p.priority))


def knapsack(parcels, capacity):
    """0/1 knapsack DP. Returns (best_value, chosen_parcels, dp_table)."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, p in enumerate(parcels, 1):
        for c in range(capacity + 1):
            dp[i][c] = dp[i - 1][c]
            if p.weight <= c:
                dp[i][c] = max(dp[i][c], dp[i - 1][c - p.weight] + p.value)
    chosen, c = [], capacity
    for i in range(n, 0, -1):                        # backtrack
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(parcels[i - 1]); c -= parcels[i - 1].weight
    return dp[n][capacity], chosen[::-1], dp


# ---------------- Phase 3: graph algorithms ----------------
def dijkstra(graph, src):
    dist = {v: float("inf") for v in graph}; prev = {}
    dist[src] = 0; pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]: continue
        for v, w in graph[u]:
            if d + w < dist[v]:
                dist[v] = d + w; prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def path_to(prev, src, dst):
    path = [dst]
    while path[-1] != src: path.append(prev[path[-1]])
    return path[::-1]


def nearest_neighbour_route(graph, stops, depot=0):
    """Greedy TSP approximation on shortest-path distances; returns to depot."""
    sp = {s: dijkstra(graph, s) for s in set(stops) | {depot}}
    unvisited, cur = set(stops), depot
    order, total, full = [depot], 0, [depot]
    while unvisited:
        nxt = min(unvisited, key=lambda s: sp[cur][0][s])
        total += sp[cur][0][nxt]
        full += path_to(sp[cur][1], cur, nxt)[1:]
        order.append(nxt); unvisited.remove(nxt); cur = nxt
    total += sp[cur][0][depot]
    full += path_to(sp[cur][1], cur, depot)[1:]
    order.append(depot)
    return order, full, total


# ---------------- Pipeline + Phase 4 timing ----------------
def run_pipeline(parcels, edges, n_nodes, capacity, verbose=True):
    graph, t = build_graph(n_nodes, edges), {}
    s = time.perf_counter(); ordered = prioritise(parcels); t["sort"] = time.perf_counter() - s
    s = time.perf_counter(); best, chosen, _ = knapsack(ordered, capacity); t["knapsack"] = time.perf_counter() - s
    stops = sorted({p.dest for p in chosen})
    s = time.perf_counter(); order, full, dist = nearest_neighbour_route(graph, stops); t["routing"] = time.perf_counter() - s
    if verbose:
        print(f"Parcels: {len(parcels)} | Capacity: {capacity} kg")
        print("\nSorted (deadline, priority) - first 5:")
        for p in ordered[:5]: print("  ", p)
        w = sum(p.weight for p in chosen)
        print(f"\nKnapsack: value={best}, {len(chosen)} parcels, {w}/{capacity} kg")
        print("  Selected IDs:", [p.pid for p in chosen])
        print("\nStops:", stops)
        print("Route order:", " -> ".join(map(str, order)))
        print("Full road path:", " -> ".join(map(str, full)))
        print(f"Total route length: {dist}")
        print("Runtimes (ms):", {k: round(v * 1000, 3) for k, v in t.items()})
    return dict(ordered=ordered, chosen=chosen, value=best, route=order, path=full, distance=dist, times=t)


def benchmark(sizes=(10, 25, 50, 100, 200, 400), out="runtime_chart.png"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    rows = {"sort": [], "knapsack": [], "routing": []}
    for n in sizes:
        parcels, edges = generate_dataset(n, max(10, n // 2))
        r = run_pipeline(parcels, edges, max(10, n // 2), capacity=n * 4, verbose=False)
        for k in rows: rows[k].append(r["times"][k] * 1000)
        print(f"n={n:4d}", {k: round(v[-1], 3) for k, v in rows.items()}, "ms")
    for k, v in rows.items(): plt.plot(sizes, v, marker="o", label=k)
    plt.yscale("log"); plt.xlabel("Number of parcels"); plt.ylabel("Runtime (ms, log)")
    plt.title("Runtime of major steps"); plt.legend(); plt.grid(alpha=.3)
    plt.savefig(out, dpi=150, bbox_inches="tight"); print("Saved", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true", help="write sample datasets to data/")
    ap.add_argument("--data", default="data/small.json")
    ap.add_argument("--capacity", type=int, default=40)
    ap.add_argument("--benchmark", action="store_true")
    a = ap.parse_args()
    if a.generate:
        os.makedirs("data", exist_ok=True)
        for name, n, nodes in (("small", 12, 8), ("large", 200, 60)):
            P, E = generate_dataset(n, nodes)
            json.dump({"nodes": nodes, "parcels": [p.__dict__ for p in P], "edges": E},
                      open(f"data/{name}.json", "w"), indent=1)
        print("Datasets written."); return
    if a.benchmark: benchmark(); return
    d = json.load(open(a.data))
    run_pipeline([Parcel(**p) for p in d["parcels"]], d["edges"], d["nodes"], a.capacity)


if __name__ == "__main__":
    main()
