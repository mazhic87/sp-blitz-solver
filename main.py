"""Shortest Path Blitz: exact single-source shortest paths, one search per distinct source.

Reads the single case file in the input directory (default /input) and writes
<same stem>.out into the output directory (default /output).  Local runs can
use MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR or argv[1] / argv[2].
"""
import os
import sys
from heapq import heappop, heappush

SHIFT = 15
MASK = (1 << SHIFT) - 1  # nodes are < 2**15 (N <= 25,000)


def solve(data):
    vals = list(map(int, data.split()))
    n, m, q = vals[0], vals[1], vals[2]
    end_edges = 3 + 3 * m

    adj = [[] for _ in range(n)]
    # packed edge: weight in the high bits, head node in the low 15 bits
    packed = [(w << SHIFT) | v for v, w in zip(vals[4:end_edges:3], vals[5:end_edges:3])]
    for u, e in zip(vals[3:end_edges:3], packed):
        adj[u].append(e)

    ss = vals[end_edges:end_edges + 2 * q:2]
    ts = vals[end_edges + 1:end_edges + 2 * q:2]

    # distinct targets per distinct source
    groups = {}
    for s, t in zip(ss, ts):
        if s != t:
            g = groups.get(s)
            if g is None:
                groups[s] = {t}
            else:
                g.add(t)

    INF = 1 << 100
    best = [INF] * n          # packed keys (dist << 15) | node, shared by all sources
    mark = [-1] * n           # mark[t] == source id when t is a pending target
    ans = {}
    pop = heappop
    push = heappush

    for s, targets in groups.items():
        sk = s << SHIFT
        if not adj[s]:
            for t in targets:
                ans[sk | t] = "-1"
            continue
        for t in targets:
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
        for t in targets:
            b = best[t]
            ans[sk | t] = "-1" if b == INF else str(b >> SHIFT)
        for v in touched:
            best[v] = INF
        # mark entries are keyed by source id, so no reset is needed

    out = []
    append = out.append
    for s, t in zip(ss, ts):
        append("0" if s == t else ans[(s << SHIFT) | t])
    return "\n".join(out) + "\n"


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
