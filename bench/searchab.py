"""In-process A/B of search-loop variants on prepared adjacency (no parse/build/output).

Usage: python bench/searchab.py CASE.in [--reps N]
Each variant is a function f(n, adj, groups) -> dict line->answer string; all must agree with
variant 0.  Variants interleaved, medians reported.  Scratch tool for choosing search code.
"""
import gc
import statistics
import sys
import time

try:
    from _heapq import heappop, heappush, heapreplace
except ImportError:
    from heapq import heappop, heappush, heapreplace

SHIFT = 15
MASK = (1 << SHIFT) - 1
INF = 1 << 100


def prepare(path):
    data = open(path, "rb").read()
    lines = data.rstrip().split(b"\n")
    n, m, q = map(int, lines[0].split())
    adj = [[] for _ in range(n)]
    for ln in lines[1:1 + m]:
        u, v, w = map(int, ln.split())
        adj[u].append((w << SHIFT) | v)
    seen = {}
    for ln in lines[1 + m:1 + m + q]:
        seen[ln] = tuple(map(int, ln.split()))
    groups = {}
    for ln, (s, t) in seen.items():
        if s != t:
            groups.setdefault(s, []).append((t, ln))
    return n, adj, groups


def v0_current(n, adj, groups):
    ans = {}
    best = [INF] * n
    mark = [-1] * n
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
        best[s] = s
        touched = [s]
        heap = [s]
        while heap:
            k = pop(heap)
            u = k & MASK
            if k != best[u]:
                continue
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
    return ans


def v1_bytearray(n, adj, groups):
    ans = {}
    best = [INF] * n
    pop = heappop
    push = heappush
    for s, targets in groups.items():
        if not adj[s]:
            for t, ln in targets:
                ans[ln] = "-1"
            continue
        ist = bytearray(n)
        for t, ln in targets:
            ist[t] = 1
        left = len(targets)
        best[s] = s
        touched = [s]
        heap = [s]
        while heap:
            k = pop(heap)
            u = k & MASK
            if k != best[u]:
                continue
            if ist[u]:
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
    return ans


def v2_fresh(n, adj, groups):
    ans = {}
    pop = heappop
    push = heappush
    for s, targets in groups.items():
        if not adj[s]:
            for t, ln in targets:
                ans[ln] = "-1"
            continue
        ist = bytearray(n)
        for t, ln in targets:
            ist[t] = 1
        left = len(targets)
        best = [INF] * n
        best[s] = s
        heap = [s]
        while heap:
            k = pop(heap)
            u = k & MASK
            if k != best[u]:
                continue
            if ist[u]:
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
        for t, ln in targets:
            b = best[t]
            ans[ln] = "-1" if b == INF else str(b >> SHIFT)
    return ans


def v3_set(n, adj, groups):
    ans = {}
    pop = heappop
    push = heappush
    for s, targets in groups.items():
        if not adj[s]:
            for t, ln in targets:
                ans[ln] = "-1"
            continue
        pend = {t for t, ln in targets}
        best = [INF] * n
        best[s] = s
        heap = [s]
        while heap:
            k = pop(heap)
            u = k & MASK
            if k != best[u]:
                continue
            if u in pend:
                pend.remove(u)
                if not pend:
                    break
            base = k - u
            for e in adj[u]:
                nk = base + e
                v = e & MASK
                if nk < best[v]:
                    best[v] = nk
                    push(heap, nk)
        for t, ln in targets:
            b = best[t]
            ans[ln] = "-1" if b == INF else str(b >> SHIFT)
    return ans


def v4_replace(n, adj, groups):
    """Peek the minimum and fold the pop into the first push (heapreplace)."""
    ans = {}
    push = heappush
    rep = heapreplace
    pop = heappop
    for s, targets in groups.items():
        if not adj[s]:
            for t, ln in targets:
                ans[ln] = "-1"
            continue
        ist = bytearray(n)
        for t, ln in targets:
            ist[t] = 1
        left = len(targets)
        best = [INF] * n
        best[s] = s
        heap = [s]
        while heap:
            k = heap[0]
            u = k & MASK
            if k != best[u]:
                pop(heap)
                continue
            if ist[u]:
                left -= 1
                if not left:
                    break
            base = k - u
            first = True
            for e in adj[u]:
                nk = base + e
                v = e & MASK
                if nk < best[v]:
                    best[v] = nk
                    if first:
                        rep(heap, nk)
                        first = False
                    else:
                        push(heap, nk)
            if first:
                pop(heap)
        for t, ln in targets:
            b = best[t]
            ans[ln] = "-1" if b == INF else str(b >> SHIFT)
    return ans


VARIANTS = [v0_current, v1_bytearray, v2_fresh, v3_set, v4_replace]


def main():
    path = sys.argv[1]
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 15
    n, adj, groups = prepare(path)
    gc.disable()
    ref = VARIANTS[0](n, adj, groups)
    for f in VARIANTS[1:]:
        assert f(n, adj, groups) == ref, f.__name__ + " disagrees"
    times = {f.__name__: [] for f in VARIANTS}
    for _ in range(reps):
        for f in VARIANTS:
            t = time.perf_counter()
            f(n, adj, groups)
            times[f.__name__].append(time.perf_counter() - t)
    base = statistics.median(times["v0_current"])
    print("%s: n=%d sources=%d targets=%d" % (path.split("\\")[-1].split("/")[-1], n, len(groups), sum(len(g) for g in groups.values())))
    for name, ts in times.items():
        print("  %-14s median %6.2f ms  min %6.2f ms  ratio %.3f" % (name, statistics.median(ts) * 1e3, min(ts) * 1e3, statistics.median(ts) / base))


if __name__ == "__main__":
    main()
