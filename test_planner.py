from courier_planner import *
def test_sort():
    P, _ = generate_dataset(50, 10)
    assert [p.deadline for p in prioritise(P)] == sorted(p.deadline for p in P)
def test_knapsack_bruteforce():
    from itertools import combinations
    P, _ = generate_dataset(10, 5); cap = 30
    best = max(sum(p.value for p in c) for r in range(11) for c in combinations(P, r) if sum(p.weight for p in c) <= cap)
    assert knapsack(P, cap)[0] == best
def test_dijkstra():
    g = build_graph(4, [(0, 1, 1), (1, 2, 1), (0, 2, 5), (2, 3, 1)])
    assert dijkstra(g, 0)[0][3] == 3
def test_route_returns_to_depot():
    g = build_graph(4, [(0, 1, 1), (1, 2, 1), (2, 3, 1)])
    o, _, d = nearest_neighbour_route(g, [1, 3]); assert o[0] == o[-1] == 0 and d == 6
