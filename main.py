"""Batched shortest-path solver for 64-Maze Blitz.

Reads a batch of mazes from a file under /input and writes one answer
per maze to /output. Standard input/output are used only when no input
file is present, so the public sample check still works.
Pure Python 3.13 standard library, no network.
"""

import sys
from os import listdir

WALL = 35  # ord('#')
OPEN = 46  # ord('.')
START = 83  # ord('S')
EXIT = 69  # ord('E')


def parse_batch(data):
    """Split the raw input bytes into (grid, width, height, start, end)."""
    lines = data.split(b"\n")
    total = int(lines[0])
    cursor = 1
    mazes = []
    for _ in range(total):
        height, width = lines[cursor].split()
        cursor += 1
        height = int(height)
        width = int(width)
        grid = bytearray()
        start = -1
        end = -1
        for row in range(height):
            line = lines[cursor]
            cursor += 1
            grid += line
            if start < 0:
                col = line.find(b"S")
                if col >= 0:
                    start = row * width + col
            if end < 0:
                col = line.find(b"E")
                if col >= 0:
                    end = row * width + col
        mazes.append((bytes(grid), width, height, start, end))
    return mazes


def shortest_path(grid, width, height, start, end):
    """Breadth-first search on the flat grid; -1 when unreachable."""
    if start == end:
        return 0
    size = width * height
    dist = [-1] * size
    dist[start] = 0
    queue = [start]
    head = 0
    while head < len(queue):
        cell = queue[head]
        head += 1
        step = dist[cell] + 1
        row, col = divmod(cell, width)
        if col > 0:
            nxt = cell - 1
            if grid[nxt] != WALL and dist[nxt] < 0:
                if nxt == end:
                    return step
                dist[nxt] = step
                queue.append(nxt)
        if col + 1 < width:
            nxt = cell + 1
            if grid[nxt] != WALL and dist[nxt] < 0:
                if nxt == end:
                    return step
                dist[nxt] = step
                queue.append(nxt)
        if row > 0:
            nxt = cell - width
            if grid[nxt] != WALL and dist[nxt] < 0:
                if nxt == end:
                    return step
                dist[nxt] = step
                queue.append(nxt)
        if row + 1 < height:
            nxt = cell + width
            if grid[nxt] != WALL and dist[nxt] < 0:
                if nxt == end:
                    return step
                dist[nxt] = step
                queue.append(nxt)
    return -1


def solve_all(data):
    """Answer every maze in the batch, one integer per line."""
    answers = []
    for grid, width, height, start, end in parse_batch(data):
        answers.append(str(shortest_path(grid, width, height, start, end)))
    return ("\n".join(answers) + "\n").encode("ascii")


def run(indir="/input", outdir="/output"):
    """File contract first, stdin/stdout as a fallback."""
    try:
        names = listdir(indir)
    except FileNotFoundError:
        names = []
    for name in names:
        if name.endswith(".in"):
            with open(indir + "/" + name, "rb") as handle:
                blob = handle.read()
            with open(outdir + "/" + name[:-3] + ".out", "wb") as handle:
                handle.write(solve_all(blob))
            return
    sys.stdout.buffer.write(solve_all(sys.stdin.buffer.read()))


if __name__ == "__main__":
    run()
