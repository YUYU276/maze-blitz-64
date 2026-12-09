# 64-Maze Blitz

Exact four-neighbour shortest distances for the [64-Maze Blitz challenge](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142). Pure Python 3.13, standard library only.

## Run
```sh
python3.13 main.py < examples/sample.in
```

Expected output: `8`, then `-1`, each on its own line.

In the judge, run `python3.13 main.py` with the case available at `/input/<id>.in`. The program writes `/output/<id>.out`; the standard input fallback is for local runs only.

## Method

A Manhattan-distance shortcut is used only when a monotone path is proven within the endpoint rectangle. Otherwise bidirectional BFS expands one complete frontier at a time. The rectangular grid is padded to an odd stride with walls so horizontal shifts cannot wrap; a layer occupies one checkerboard colour, cutting the size of the working integers in half. On grids dominated by straight corridors, an alternative exact Dijkstra search contracts straight degree-two cells into weighted edges. The first previously unvisited meeting of BFS layers gives the minimum distance; a disconnected pair produces `-1`.

## Verify
```sh
python3.13 main.py < examples/sample.in | diff - examples/sample.out
```

Run `python3.13 test_solver.py` for 10,740 independently checked mazes and entrypoint tests. With the organizer's unpacked kit, add `--public-examples /path/to/kit/examples` for all 57 public answers. The organizer's [public kit](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/kit) includes two additional batches. The competition's hidden inputs and leaderboard timing are not used in local validation.

In a local alternating, same-process CPython 3.13.5 benchmark (31 repeats), the 40-maze practice batch used about 3.65 ms median CPU vs 5.90 ms for our prior full-width implementation. The timing is not a leaderboard result.
