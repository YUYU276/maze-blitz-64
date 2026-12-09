# maze-blitz-64

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/YUYU276/maze-blitz-64/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/YUYU276/maze-blitz-64/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

A Python 3.13 standard-library program that answers a batch of mazes with the fewest steps from `S` to `E`, or `-1` when `E` cannot be reached. One breadth-first search per maze, on a flat grid.

## Run it

```sh
python3 main.py < examples/sample.in
```

The grader hands the program one test file at a time: it reads the batch from `/input/<id>.in` and writes one answer per maze to `/output/<id>.out`. With no input file present it falls back to standard input and output, so the public sample works as a pipe.

## How to check it locally

```
python3 check_local.py <path-to-the-competition-kit>
```

That runs the program over the kit's three public examples (`ex1-brief`, `ex2-edges`, `p1-practice`) through the same file contract and compares each answer with the reference output.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
