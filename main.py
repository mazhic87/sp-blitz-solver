"""Shortest Path Blitz: exact single-source shortest paths, one search per distinct source.

Reads the single case file in the input directory (default /input) and writes
<same stem>.out into the output directory (default /output).  Local runs can
use MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR or argv[1] / argv[2].
"""
import gc
import os
import sys
try:
    from _heapq import heappop, heappush  # C accelerator directly: skips heapq.py's import cost
except ImportError:
    from heapq import heappop, heappush

gc.disable()

SHIFT = 15
MASK = (1 << SHIFT) - 1  # nodes are < 2**15 (N <= 25,000)


def parse(data):
    """Return n, edge ints (u v w ...), distinct query lines, their (s, t) ints, all query lines.

    Queries are handled as raw byte lines so repeated queries are parsed once.
    Falls back to a plain token parse when the line layout is not the expected one.
    """
    head = data[:data.index(b"\n")].split()
    n, m, q = int(head[0]), int(head[1]), int(head[2])
    parts = data.rstrip().rsplit(b"\n", q)   # [header + edges, q query lines]
    qlines = parts[1:]
    if len(parts) == q + 1:
        ev = list(map(int, parts[0].split()))
        if len(ev) == 3 + 3 * m:
            dl = list(set(qlines))
            qv = list(map(int, b" ".join(dl).split()))
            if len(qv) == 2 * len(dl):
                return n, m, ev, dl, qv, qlines
    # fallback: tokens only, rebuild canonical lines
    vals = list(map(int, data.split()))
    n, m, q = vals[0], vals[1], vals[2]
    ev = vals[:3 + 3 * m]
    qv = vals[3 + 3 * m:3 + 3 * m + 2 * q]
    qlines = ["%d %d" % (qv[i], qv[i + 1]) for i in range(0, 2 * q, 2)]
    dl = list(set(qlines))
    qv = [int(x) for ln in dl for x in ln.split()]
    return n, m, ev, dl, qv, qlines


def solve(data):
    n, m, ev, dl, qv, qlines = parse(data)

    adj = [[] for _ in range(n)]
    # packed edge: weight in the high bits, head node in the low 15 bits
    packed = [(w << SHIFT) | v for v, w in zip(ev[4::3], ev[5::3])]
    for u, e in zip(ev[3::3], packed):
        adj[u].append(e)

    ans = {}
    groups = {}
    for s, t, ln in zip(qv[0::2], qv[1::2], dl):
        if s == t:
            ans[ln] = "0"
        else:
            g = groups.get(s)
            if g is None:
                groups[s] = [(t, ln)]
            else:
                g.append((t, ln))

    INF = 1 << 100
    best = [INF] * n          # packed keys (dist << 15) | node, shared by all sources
    mark = [-1] * n           # mark[t] == source id when t is a pending target
    pop = heappop
    push = heappush

    for s, targets in groups.items():
        if not adj[s]:
            for t, ln in targets:
                ans[ln] = "-1"
            continue
        for t, ln in targets:
            mark[t] = s
        left = len(targets)
        best[s] = s           # distance 0
        touched = [s]
        heap = [s]
        while heap:
            k = pop(heap)
            u = k & MASK
            if k != best[u]:
                continue      # stale entry
            if mark[u] == s:
                left -= 1
                if not left:
                    break
            base = k - u
            for e in adj[u]:
                nk = base + e
                v = e & MASK
                if nk < best[v]:
                    best[v] = nk
                    push(heap, nk)
                    touched.append(v)
        for t, ln in targets:
            b = best[t]
            ans[ln] = "-1" if b == INF else str(b >> SHIFT)
        for v in touched:
            best[v] = INF
        # mark entries are keyed by source id, so no reset is needed

    return "\n".join(map(ans.__getitem__, qlines)) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if len(sys.argv) > 1:
        in_dir = sys.argv[1]
    if len(sys.argv) > 2:
        out_dir = sys.argv[2]

    names = sorted(f for f in os.listdir(in_dir) if os.path.isfile(os.path.join(in_dir, f)))
    in_names = [f for f in names if f.endswith(".in")]
    name = (in_names or names)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    stem = name[:-3] if name.endswith(".in") else os.path.splitext(name)[0]

    result = solve(data)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "wb") as fh:
        fh.write(result.encode())


if __name__ == "__main__":
    main()
    os._exit(0)  # output is written and closed; skip interpreter teardown of the big structures
