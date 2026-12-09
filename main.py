"""Exact batched shortest distances; pure Python 3.13 standard library."""
from os import listdir
from sys import stdin, stdout

_BITS = bytes.maketrans(b".#SE", b"1011")
def monotone(rows, sr, sc, er, ec):
    """Prove a Manhattan-length route, or leave the question to BFS."""
    if ec > sc:
        sr, sc, er, ec = er, ec, sr, sc
    # int(..., 2) puts the leftmost column at the highest bit.
    target = 1 << (sc - ec)
    reach = 1
    step = 1 if er >= sr else -1
    for r in range(sr, er + step, step):
        free = int(rows[r][ec:sc + 1].translate(_BITS), 2)
        seeds = reach & free
        if not seeds:
            return False
        # A carry advances a seed through its open run and stops at a wall.
        reach = free & (seeds | ~(free + seeds))
    return bool(reach & target)


def ray_kernel(raw, stride, start, end, keys):
    """Exact Dijkstra after contracting straight degree-two vertices; raw has wall perimeter."""
    from heapq import heappop, heappush

    n=len(raw)
    keybits = keys | (1 << (n-1-start)) | (1 << (n-1-end))
    marks = format(keybits, '0%db'%n).encode()
    columns=[None]*stride
    dist=[99999]*n
    dist[start]=0
    h=[(0,start)]
    while h:
        cost,p=heappop(h)
        if p==end: return cost
        if cost!=dist[p]: continue
        r,c=divmod(p,stride)
        if raw[p-1]!=35:
            q=marks.rfind(b'1',p-c,p)
            new=cost+p-q
            if new<dist[q]: dist[q]=new; heappush(h,(new,q))
        if raw[p+1]!=35:
            q=marks.find(b'1',p+1,p+stride-c)
            new=cost+q-p
            if new<dist[q]: dist[q]=new; heappush(h,(new,q))
        if raw[p-stride]!=35 or raw[p+stride]!=35:
            col=columns[c]
            if col is None: col=columns[c]=marks[c::stride]
            if raw[p-stride]!=35:
                k=col.rfind(b'1',0,r); q=k*stride+c; new=cost+r-k
                if new<dist[q]: dist[q]=new; heappush(h,(new,q))
            if raw[p+stride]!=35:
                k=col.find(b'1',r+1); q=k*stride+c; new=cost+k-r
                if new<dist[q]: dist[q]=new; heappush(h,(new,q))
    return -1

def packed(rows, w, sr, sc, er, ec):
    """Exact bidirectional BFS on two half-width checkerboard bitsets."""
    stride=(w+1)|1; o=stride-w
    char=(b'#'*o).join(rows)
    raw=char.translate(_BITS)
    n=len(raw)
    si=n-1-(sr*stride+sc); ei=n-1-(er*stride+ec)
    if n >= 650:
        free=int(raw,2)
        ll=free<<1; rr=free>>1; uu=free<<stride; dd=free>>stride
        keys=free&~((ll&rr&~(uu|dd))|(uu&dd&~(ll|rr)))
        if 6*keys.bit_count()<=free.bit_count():
            return ray_kernel(b'#'*stride+char+b'#'*(stride+o),stride,(sr+1)*stride+sc,(er+1)*stride+ec,keys<<(stride+o))
    pa=si&1; pb=ei&1
    a=1<<(si>>1); b=1<<(ei>>1)
    split=1-(n&1)
    rem=[int(raw[split::2],2),int(raw[1-split::2],2)]
    rem[pa]^=a; rem[pb]^=b
    u=stride>>1; v=u+1
    dist=0
    while a and b:
        if (not (dist & 7) or dist<7) and a.bit_count()>b.bit_count():
            a,b=b,a; pa,pb=pb,pa
        if pa: nb=(a|(a<<1))|((a<<v)|(a>>u))
        else: nb=(a|(a>>1))|((a<<u)|(a>>v))
        pa^=1; dist+=1
        if pa==pb and nb&b: return dist
        a=nb&rem[pa]; rem[pa]^=a
    return -1


def solve(data):
    """Read bytes in the contest input format; return canonical output bytes."""
    lines = data.splitlines()
    count = int(lines[0])
    pos = 1
    answers = []
    for _ in range(count):
        height, width = map(int, lines[pos].split())
        pos += 1
        rows = lines[pos:pos + height]
        pos += height
        sc = ec = -1
        for r, row in enumerate(rows):
            if sc < 0:
                sc = row.find(b"S")
                if sc >= 0:
                    sr = r
            if ec < 0:
                ec = row.find(b"E")
                if ec >= 0:
                    er = r
            if sc >= 0 and ec >= 0:
                break
        manhattan = abs(sr - er) + abs(sc - ec)
        if manhattan == 1 or (manhattan >= 8 and monotone(rows, sr, sc, er, ec)):
            result = manhattan
        else:
            result = packed(rows, width, sr, sc, er, ec)
        answers.append(str(result))
    return ("\n".join(answers) + "\n").encode("ascii")


def entry(input_dir="/input", output_dir="/output"):
    """Use the judge's file contract, or stdin/stdout for the public sample."""
    try:
        names = listdir(input_dir)
    except FileNotFoundError:
        names = []
    for name in names:
        if name.endswith(".in"):
            with open(input_dir + "/" + name, "rb") as source:
                result = solve(source.read())
            with open(output_dir + "/" + name[:-3] + ".out", "wb") as target:
                target.write(result)
            return
    stdout.buffer.write(solve(stdin.buffer.read()))


if __name__ == "__main__":
    entry()
