"""Independent maze oracle, deterministic regression suite, and cold CLI timings.

    python3.13 test_solver.py
    python3.13 test_solver.py --bench --rounds 5
    python3.13 test_solver.py --public-examples /path/to/kit/examples
    python3.13 test_solver.py --emit-fixtures /tmp/maze-fixtures

All generated input batches respect the stated T/dimension/total-cell limits.
No third-party dependencies. The oracle shares no search code with main.py.
"""

import argparse
from collections import Counter, deque
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter_ns


@dataclass(slots=True)
class Case:
    kind: str
    name: str
    rows: tuple[str, ...]
    known: int | None = None


def oracle(rows):
    """Plain coordinate BFS with explicit bounds in all four directions."""
    nr, nc = len(rows), len(rows[0])
    start = next((r, line.index('S')) for r, line in enumerate(rows) if 'S' in line)
    goal = next((r, line.index('E')) for r, line in enumerate(rows) if 'E' in line)
    visited = [[False] * nc for _ in rows]
    visited[start[0]][start[1]] = True
    queue = deque([(start[0], start[1], 0)])
    while queue:
        r, c, dist = queue.popleft()
        if (r, c) == goal:
            return dist
        for rr, cc in ((r-1, c), (r+1, c), (r, c-1), (r, c+1)):
            if (0 <= rr < nr and 0 <= cc < nc and not visited[rr][cc]
                    and rows[rr][cc] != '#'):
                visited[rr][cc] = True
                queue.append((rr, cc, dist+1))
    return -1


def with_marks(rows, start, goal):
    cells = [list(row) for row in rows]
    assert start != goal
    for (r, c), mark in ((start, 'S'), (goal, 'E')):
        cells[r][c] = mark
    return tuple(''.join(line) for line in cells)


def transpose(rows):
    return tuple(map(''.join, zip(*rows)))


def serpent(r, c, *, cut=False):
    """Alternating one-cell corridors; a 120×120 instance is 7,258 steps."""
    target_row = ((r-1)//2)*2
    cells = [['#']*c for _ in range(r)]
    for y in range(0, target_row+1, 2):
        cells[y] = ['.']*c
        if y < target_row:
            cells[y+1][c-1 if (y//2) % 2 == 0 else 0] = '.'
    target_col = c-1 if (target_row//2) % 2 == 0 else 0
    if cut:
        cells[target_row//4*2][c//2] = '#'
    return with_marks(cells, (0, 0), (target_row, target_col))


def room_grid(r, c, rng):
    # Walled rooms with off-centre doors, including loops across room boundaries.
    cells = [['.']*c for _ in range(r)]
    ys = list(range(7, r-1, 8))
    xs = list(range(8, c-1, 9))
    for y in ys:
        cells[y] = ['#']*c
    for x in xs:
        for line in cells:
            line[x] = '#'
    for y in ys:
        for left, right in zip([-1]+xs, xs+[c]):
            cells[y][rng.randrange(left+1, right)] = '.'
    for x in xs:
        for top, bottom in zip([-1]+ys, ys+[r]):
            cells[rng.randrange(top+1, bottom)][x] = '.'
    return with_marks(cells, (0, 0), (r-1, c-1))


def braid(r, c, rng):
    # Carve a DFS tree on a coarse lattice, then open some separating walls.
    cells = [['#']*c for _ in range(r)]
    cells[0][0] = '.'
    stack = [(0, 0)]
    while stack:
        y, x = stack[-1]
        possible = [(a, b) for a, b in ((y+2, x), (y-2, x), (y, x+2), (y, x-2))
                    if 0 <= a < r and 0 <= b < c and cells[a][b] == '#']
        if not possible:
            stack.pop()
            continue
        a, b = rng.choice(possible)
        cells[(y+a)//2][(x+b)//2] = cells[a][b] = '.'
        stack.append((a, b))
    for y in range(1, r-1):
        for x in range(1, c-1):
            if cells[y][x] == '#' and (y % 2 != x % 2) and rng.randrange(9) == 0:
                cells[y][x] = '.'
    return with_marks(cells, (0, 0), ((r-1)//2*2, (c-1)//2*2))


def random_grid(r, c, p, rng, *, carve=False, corners=False):
    cells = [['#' if rng.random() < p else '.' for _ in range(c)] for _ in range(r)]
    if corners:
        start, goal = (0, 0), (r-1, c-1)
    else:
        i, j = rng.sample(range(r*c), 2)
        start, goal = divmod(i, c), divmod(j, c)
    if carve:
        dr, dc = goal[0]-start[0], goal[1]-start[1]
        moves = [(1 if dr > 0 else -1, 0)] * abs(dr)
        moves += [(0, 1 if dc > 0 else -1)] * abs(dc)
        rng.shuffle(moves)
        y, x = start
        for a, b in moves:
            y, x = y+a, x+b
            cells[y][x] = '.'
    return with_marks(cells, start, goal), abs(goal[0]-start[0])+abs(goal[1]-start[1])


def structured():
    specs = [
        ('adjacent', ('SE', '##'), 1), ('reverse adjacent', ('ES', '##'), 1),
        ('horizontal wrap forbidden', ('#S', 'E#'), -1),
        ('vertical wrap forbidden', ('.S.', '###', '.E.'), -1),
        ('diagonal forbidden', ('S#', '#E'), -1),
        ('short detour', ('S#E', '...'), 4),
        ('two paths', ('S..', '...', '..E'), 4),
        ('two columns', ('S#', '..', '#E'), 3),
        ('two thin rows', ('S' + '.'*118 + 'E', '#'*120), 119),
        ('open antipodes', with_marks(['.'*120]*120, (0, 0), (119, 119)), 238),
        ('target inside open field', with_marks(['.'*119]*120, (61, 27), (75, 93)), 80),
        ('sealed target', with_marks(['.'*120]*118 + ['.'*119+'#', '.'*118+'#.'],
                                     (0, 0), (119, 119)), -1),
        ('large separate components', with_marks(['.'*120]*54+['#'*120]+['.'*120]*65,
                                                (2, 0), (114, 119)), -1),
        ('max horizontal snake', serpent(120, 120), 7258),
        ('snapped snake', serpent(120, 120, cut=True), -1),
        ('room doors', room_grid(83, 101, random.Random(73)), None),
        ('braided tree', braid(113, 97, random.Random(98)), None),
    ]
    for name, rows, known in specs:
        yield Case('structured', name, rows, known)
        # Swapping endpoints, transposition and reflection preserve distances.
        invariant = oracle(rows) if known is None else known
        variants = (tuple(line.translate(str.maketrans('SE', 'ES')) for line in rows),
                    transpose(rows), tuple(line[::-1] for line in rows[::-1]))
        for suffix, transformed in zip(('swap', 'transpose', 'rotate'), variants):
            yield Case('isometry', name+'/'+suffix, transformed, invariant)


def exhaustive():
    # Every pair of distinct ordered endpoints and every mask of all other cells.
    for r, c in ((2, 2), (2, 3), (3, 2), (3, 3)):
        n = r*c
        for s in range(n):
            for e in range(n):
                if s == e:
                    continue
                others = [i for i in range(n) if i not in (s, e)]
                for mask in range(1 << (n-2)):
                    cells = ['.']*n
                    cells[s], cells[e] = 'S', 'E'
                    for bit, index in enumerate(others):
                        if mask >> bit & 1:
                            cells[index] = '#'
                    rows = tuple(''.join(cells[i:i+c]) for i in range(0, n, c))
                    yield Case('all small', f'{r}x{c}:{s}:{e}:{mask}', rows)


def fuzz():
    rng = random.Random(0x64137)
    sizes = (2, 7, 8, 15, 16, 17, 29, 30, 31, 32, 33, 59, 60, 61, 63, 64, 65,
             89, 90, 91, 119, 120)
    for i in range(384):
        r = rng.choice(sizes) if i % 3 == 0 else rng.randint(2, 45)
        c = rng.choice(sizes) if i % 3 != 2 else rng.randint(2, 45)
        p = (0.02, 0.16, 0.32, 0.40, 0.50, 0.72, 0.90)[i % 7]
        carve = i % 5 == 1
        rows, lower = random_grid(r, c, p, rng, carve=carve)
        kind = 'planted path' if carve else 'random sparse' if p < .35 else 'random dense'
        yield Case(kind, f'seeded-{i}:{r}x{c}:walls={p}', rows, lower if carve else None)


FAMILIES = ('open', 'snake', 'split', 'pocket', 'sparse', 'dense', 'carved', 'rooms', 'braid')


def family_case(family, r, c, seed):
    rng = random.Random(seed)
    if family == 'open':
        rows, known = with_marks(['.'*c]*r, (0, 0), (r-1, c-1)), r+c-2
    elif family == 'snake':
        rows = serpent(r, c)
        k = (r+1)//2
        known = k*(c-1)+2*(k-1)
    elif family == 'split':
        rows = ['.'*c]*r
        rows[r//2] = '#'*c
        rows, known = with_marks(rows, (0, 0), (r-1, c-1)), -1
    elif family == 'pocket':
        rows = ['.'*c]*r
        rows[-1], rows[-2] = '.'*(c-2)+'#.', '.'*(c-1)+'#'
        rows, known = with_marks(rows, (0, 0), (r-1, c-1)), -1
    elif family in ('sparse', 'dense', 'carved'):
        p = {'sparse': .18, 'dense': .43, 'carved': .72}[family]
        rows, lower = random_grid(r, c, p, rng, carve=family == 'carved', corners=True)
        known = lower if family == 'carved' else None
    elif family == 'rooms':
        rows, known = room_grid(r, c, rng), None
    else:
        assert family == 'braid'
        rows, known = braid(r, c, rng), None
    # Alternate endpoint order/orientation without making batches nondeterministic.
    if seed % 2:
        rows = tuple(line.translate(str.maketrans('SE', 'ES')) for line in rows)
    if seed % 3 == 1:
        rows = tuple(line[::-1] for line in rows)
    return Case('boundary', f'{family}:{r}x{c}:{seed}', rows, known)


def max_t_batch():
    # Exactly 64 mazes AND exactly 250,000 cells, non-square with varying widths.
    return [family_case(FAMILIES[i % len(FAMILIES)], 50, 79 if i < 8 else 78, 134+i)
            for i in range(64)]


def stress_batch(family):
    # Each family also gets a maximal-area batch dominated by maximal single mazes.
    return [family_case(family, 120, 120, 420+i) for i in range(17)] + [
        family_case(family, 52, 100, 437)]


def cell_count(cases):
    return sum(len(case.rows)*len(case.rows[0]) for case in cases)


def pack(cases, crlf=False, final=True):
    assert 1 <= len(cases) <= 64 and cell_count(cases) <= 250_000
    lines = [str(len(cases))]
    for case in cases:
        rows = case.rows
        r, c = len(rows), len(rows[0])
        assert 2 <= r <= 120 and 2 <= c <= 120 and all(len(row) == c for row in rows)
        lines.append(f'{r} {c}')
        lines.extend(rows)
    nl = '\r\n' if crlf else '\n'
    return (nl.join(lines)+(nl if final else '')).encode('ascii')


def batches(cases):
    batch = []
    area = 0
    for case in cases:
        cost = len(case.rows)*len(case.rows[0])
        if len(batch) == 64 or area+cost > 250_000:
            yield batch
            batch, area = [], 0
        batch.append(case)
        area += cost
    if batch:
        yield batch


def expected(cases):
    answers = []
    for case in cases:
        value = oracle(case.rows)
        if case.known is not None and case.known != value:
            raise AssertionError(f'fixture/oracle disagree: {case.name}: {case.known} != {value}')
        answers.append(str(value).encode('ascii'))
    return answers


def verify(output, target, cases):
    if not isinstance(output, bytes):
        raise AssertionError(f'expected solve to return bytes, received {type(output).__name__}')
    result = output.splitlines()
    if len(result) != len(target):
        raise AssertionError(f'expected {len(target)} output lines, got {len(result)}')
    for i, (actual, answer) in enumerate(zip(result, target)):
        if actual != answer:
            case = cases[i]
            raise AssertionError(f'{case.name} answer {actual!r}, expected {answer!r}\n'
                                 + '\n'.join(case.rows))


def load_candidate(candidate):
    spec = importlib.util.spec_from_file_location('_maze_candidate', candidate)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def file_run(entry, data, stem):
    # Preserve the judge's basename contract; do not require global /input mounts.
    with tempfile.TemporaryDirectory(prefix='maze-file-io-') as tmp:
        folder = Path(tmp)
        incoming, outgoing = folder/'input', folder/'output'
        incoming.mkdir()
        outgoing.mkdir()
        (incoming/'not-a-case.txt').write_bytes(b'ignore me')
        (incoming/f'{stem}.in').write_bytes(data)
        entry(str(incoming), str(outgoing))
        if [f.name for f in outgoing.iterdir()] != [f'{stem}.out']:
            raise AssertionError(f'incorrect output filename(s) for {stem!r}')
        return (outgoing/f'{stem}.out').read_bytes()


def public_examples(candidate, examples):
    files = sorted((examples/'input').glob('*.in'))
    if not files:
        raise ValueError(f'no examples/input/*.in in {examples}')
    for path in files:
        data = path.read_bytes()
        target = (examples/'reference'/path.with_suffix('.out').name).read_bytes()
        lines = iter(data.decode('ascii').splitlines())
        cases = []
        for i in range(int(next(lines))):
            r, c = map(int, next(lines).split())
            rows = tuple(next(lines) for _ in range(r))
            assert all(len(row) == c for row in rows)
            cases.append(Case('public', f'{path.stem}:{i+1}', rows))
        verify(target, expected(cases), cases)
        if candidate.solve(data) != target:
            raise AssertionError(f'{path.name}: solve() differs from public answer bytes')
        if hasattr(candidate, 'entry') and file_run(candidate.entry, data, path.stem) != target:
            raise AssertionError(f'{path.name}: output file differs from public answer bytes')
        print(f'Public PASS: {path.name}, {len(cases)} answers, byte-exact.')


def cold_run(candidate, data, work):
    start = perf_counter_ns()
    run = subprocess.run([sys.executable, str(candidate)], input=data, capture_output=True,
                         cwd=work, timeout=20, check=True)
    return run.stdout, (perf_counter_ns()-start)/1_000_000


def check(mod, candidate):
    solve = mod.solve
    counts, solved = Counter(), Counter()
    total_batches = 0
    for source in (structured(), exhaustive(), fuzz(), max_t_batch()):
        for cases in batches(source):
            answers = expected(cases)
            verify(solve(pack(cases)), answers, cases)
            for case, answer in zip(cases, answers):
                counts[case.kind] += 1
                solved[case.kind] += answer != b'-1'
            total_batches += 1
    for kind in counts:
        print(f'  {kind:15} {counts[kind]:5}  ({solved[kind]} reachable)')
    print(f'Differential PASS: {sum(counts.values())} mazes in {total_batches} batches.')
    # Multiple invocations, no terminal newline, conventional DOS line endings.
    tiny = [Case('cli', 'detour', ('S#E', '...'), 4)]
    fixtures = [(tiny, pack(tiny)), (tiny, pack(tiny, crlf=True, final=False))]
    mixed = max_t_batch()
    assert len(mixed) == 64 and cell_count(mixed) == 250_000
    fixtures.append((mixed, pack(mixed)))
    for cases, data in fixtures:
        verify(solve(data), expected(cases), cases)
    if hasattr(mod, 'entry'):
        for name, (cases, data) in zip(('short', 'line.endings', 'mixed-64'), fixtures):
            verify(file_run(mod.entry, data, name), expected(cases), cases)
        print('File I/O PASS: isolated input/output directories, exact basename, one .out per run.')
    if Path('/input').is_dir():
        print('CLI stdin tests skipped: /input exists; not touching live judge directories.')
        return
    with tempfile.TemporaryDirectory(prefix='maze-cli-') as tmp:
        for cases, data in fixtures:
            verify(cold_run(candidate, data, tmp)[0], expected(cases), cases)
    print('CLI stdin PASS: single maze, CRLF without final newline, and joint T/area cap.')


def extra(candidate, bench, rounds, emit):
    if emit:
        # Fresh directory only, so existing user data/fixtures can never be overwritten.
        emit.mkdir(parents=True, exist_ok=False)
        (emit/'input').mkdir()
        (emit/'expected').mkdir()
    if bench and Path('/input').is_dir():
        raise SystemExit('Refusing stdin benchmarks with a live /input directory.')
    if bench:
        print(f'Fresh Python {sys.version.split()[0]} process incl. startup + pipe I/O; {rounds} run(s).')
        print('  family           T    cells      min   median      max  (ms)')
    with tempfile.TemporaryDirectory(prefix='maze-bench-') as work:
        for name in (*FAMILIES, 'mix64'):
            cases = max_t_batch() if name == 'mix64' else stress_batch(name)
            assert cell_count(cases) == 250_000
            data, target = pack(cases), expected(cases)
            if emit:
                (emit/'input'/f'{name}.in').write_bytes(data)
                (emit/'expected'/f'{name}.out').write_bytes(b'\n'.join(target)+b'\n')
            if bench:
                times = []
                for _ in range(rounds):
                    output, ms = cold_run(candidate, data, work)
                    verify(output, target, cases)
                    times.append(ms)
                print(f'  {name:12} {len(cases):5} {cell_count(cases):8} '
                      f'{min(times):8.2f} {statistics.median(times):8.2f} {max(times):8.2f}')
    if emit:
        print(f'Wrote {len(FAMILIES)+1} deterministic input/expected fixture pairs in {emit}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=Path(__file__).with_name('main.py'))
    parser.add_argument('--bench', action='store_true')
    parser.add_argument('--rounds', type=int, default=3)
    parser.add_argument('--public-examples', type=Path, metavar='KIT_EXAMPLES_DIR')
    parser.add_argument('--emit-fixtures', type=Path, metavar='NEW_DIR')
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error('--rounds must be positive')
    candidate = args.candidate.resolve()
    # Fixture-only mode is useful even if no candidate has been built yet.
    if candidate.is_file() or not args.emit_fixtures or args.bench or args.public_examples:
        mod = load_candidate(candidate)
        check(mod, candidate)
        if args.public_examples:
            public_examples(mod, args.public_examples)
    if args.bench or args.emit_fixtures:
        extra(candidate, args.bench, args.rounds, args.emit_fixtures)


if __name__ == '__main__':
    main()
