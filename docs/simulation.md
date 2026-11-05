# Single simulations and library use

This project has no inference stage. Its equivalent is **running the consensus rule on a given graph**, from the CLI or from Python.

## CLI

```bash
# certified geometric graph (N=20, F=2, seed 0), stale replay, polarizing scheduler, tau=5
rdc simulate --tau 5 --schedule adversarial --attack replay --seed 0

# write the D(k) trace for plotting
rdc simulate --tau 10 --schedule fixed --attack constant --trace results/trace.csv

# under-trimming (F-hat = 0 is plain averaging)
rdc simulate --tau 5 --schedule random --attack constant --f-hat 0 --max-steps 2000

# counterexample G_F (a = 2F + 1), hubs = adversaries, x_A = 10, x_B = 0
rdc simulate --graph counterexample --f 2 --tau 1 --schedule adversarial --attack polarize --max-steps 500
```

Output is a JSON object with the metrics of `docs/evaluation.md`, plus the graph size and the adversary ids.

## Python API

```python
from rdc import simulate, SimulationConfig, trim_update
from rdc.graphs import place_instance, scaled_radius, two_cluster_graph

# 1. The update rule on its own (Algorithm 1)
x_next = trim_update(x_i=5.0, values=[1.0, 2.0, 3.0, 7.0, 8.0, 9.0], f_hat=2)   # -> 5.0

# 2. One run on a paper instance
graph, adversaries, x0 = place_instance(n=20, f=2, seed=3, radius=scaled_radius(20))
cfg = SimulationConfig(f=2, tau=5, schedule="random", attack="oscillating", max_steps=40000, seed=3)
res = simulate(graph.neighbors, adversaries, x0, cfg, record=True)
print(res.t_conv, res.viol, res.rate, len(res.D))

# 3. Your own graph: neighbors[i] lists in-neighbors of i
neighbors = [[1, 2, 3, 4], [0, 2, 3, 4], [0, 1, 3, 4], [0, 1, 2, 4], [0, 1, 2, 3]]
res = simulate(neighbors, adversaries=[4], x0=[0, 1, 2, 3, 100],
               config=SimulationConfig(f=1, tau=2, schedule="fixed", attack="constant", max_steps=1000))
```

Custom graphs may be directed: `neighbors[i]` is the in-neighbor list. The paper's experiments use undirected graphs only.

## Robustness certificates

```bash
rdc certify --n 20 --seed 0              # {"r5": true, "r6": false, "dmin": 5, "dmax": 13, "nedges": 91}
rdc certify --counterexample --f 2       # (F+1,F+1), 2F, 2F+1 robustness of G_2 and robustness after removing hubs
rdc certify --counterexample --f 1
```

`F = 3` (`n = 17`) is accepted, but the `(4,4)`-robustness check enumerates `3^17` pairs and is very slow in pure Python. The paper verified `(F+1,F+1)`-robustness only for `F ≤ 2`.

## Theorem 2 bound

```bash
rdc bound --num-normal 18 --dmax 13 --taus 0 2 5 10 20
```
