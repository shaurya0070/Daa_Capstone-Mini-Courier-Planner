# Intelligent Courier Planning System (Capstone)

Python prototype that, given parcels and a road network, produces a prioritised
list, an optimal parcel set for one trip, and a delivery route.

## Design (Phase 1)
| Step | Algorithm | Complexity | Why |
|---|---|---|---|
| Prioritise parcels | Merge sort on (deadline, -priority) | O(n log n) | Stable, predictable |
| Choose parcels for the van | 0/1 Knapsack DP | O(n·W) | Optimal value under weight capacity |
| Shortest paths | Dijkstra (binary heap) | O((V+E) log V) | Non-negative road lengths |
| Overall route | Nearest-neighbour TSP | O(k²) lookups | Fast approximation (NP-hard exactly) |

**Parcel:** id, weight (kg), priority 1-5, deadline (hrs), destination node.
`value = priority*10 + max(0, 24 - deadline)`. **Graph:** undirected weighted
adjacency list; node 0 is the depot.

Flow: parcels → merge sort → knapsack → destinations → Dijkstra from each stop
→ nearest-neighbour order → expanded road path back to depot.

## Run
```
python courier_planner.py --generate                  # create data/small.json, data/large.json
python courier_planner.py --data data/small.json --capacity 40
python courier_planner.py --data data/large.json --capacity 300
python courier_planner.py --benchmark                 # writes runtime_chart.png
python -c "import test_planner as t; [getattr(t,n)() for n in dir(t) if n.startswith('test_')]"
```
Needs Python 3.8+; matplotlib only for the chart.

## Results (see sample_output.txt, benchmark_output.txt, runtime_chart.png)
Small dataset: 7 of 12 parcels chosen (value 350, 40/40 kg), route
0→1→6→2→5→7→0, length 111. Tests check sort order, knapsack vs brute force,
Dijkstra and the depot-return route.

## Performance analysis (Phase 4)
Sorting is negligible (<1 ms at 400 parcels). Knapsack dominates (~236 ms at
n=400) because of its O(n·W) table, with capacity scaled as 4n. Routing grows
roughly quadratically with stops because Dijkstra runs once per stop.

**Future improvements:** 1-D rolling DP array (O(W) memory), Dijkstra
early-exit, 2-opt refinement of the NN tour, multi-trip/multi-vehicle
packing, time-window constraints.

## Limitations
Nearest-neighbour is not optimal (typically 15-25% above optimum); one
vehicle and one trip; the dataset is synthetic.
