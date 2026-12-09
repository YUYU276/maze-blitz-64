# 64-Maze Blitz — batched shortest-path solver

A Python 3.13 standard-library program that answers a batch of mazes
with the fewest steps from `S` to `E`, or `-1` when `E` cannot be
reached. One breadth-first search per maze, on a flat grid.

## How it runs

The grader hands the program one test file at a time:

- it reads the batch from `/input/<id>.in`
- it writes one answer per maze to `/output/<id>.out`

With no input file present it falls back to standard input and output,
so the public sample works as a pipe:

```
python3 main.py < examples/sample.in
```

## How to check it locally

```
python3 check_local.py <path-to-the-competition-kit>
```

That runs the program over the kit's three public examples
(`ex1-brief`, `ex2-edges`, `p1-practice`) through the same file
contract and compares each answer with the reference output.
