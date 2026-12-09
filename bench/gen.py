"""Seeded generator for 10 benchmark cases imitating the hidden tests.

Usage: python bench/gen.py [--seed S] [--out DIR]
Writes DIR/<name>/<name>.in (default DIR = bench/in, which .gitignore skips).
"""
import argparse
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))


def fmt(n, edges, queries):
    out = ["%d %d %d" % (n, len(edges), len(queries))]
    out += ["%d %d %d" % e for e in edges]
    out += ["%d %d" % q for q in queries]
    return "\n".join(out) + "\n"


def small_graph(rng, n, m, wmax, offset):
    edges = []
    for _ in range(m):
        u = rng.randrange(n)
        v = u if rng.random() < 0.06 else rng.randrange(n)
        w = 0 if rng.random() < 0.2 else rng.randint(0, wmax)
        edges.append((u + offset, v + offset, w))
        if rng.random() < 0.1:
            edges.append((u + offset, v + offset, rng.randint(0, wmax)))
    return edges


def case_small(rng):
    # 244 small graphs glued into one id space (ids shuffled), 6949 nodes
    sizes = []
    total = 0
    while total < 6949 - 60:
        s = rng.randint(2, 60)
        sizes.append(s)
        total += s
    sizes.append(6949 - total) if 6949 - total >= 1 else None
    n = sum(sizes)
    perm = list(range(n))
    rng.shuffle(perm)
    edges = []
    queries = []
    off = 0
    blocks = []
    for s in sizes:
        m = int(s * 1.75)
        for (u, v, w) in small_graph(rng, s, m, rng.choice([5, 100, 10 ** 9, 2 * 10 ** 13]), off):
            edges.append((perm[u], perm[v], w))
        blocks.append((off, s))
        off += s
    while len(queries) < 1545:
        o, s = rng.choice(blocks)
        a = o + rng.randrange(s)
        b = a if rng.random() < 0.05 else o + rng.randrange(s)
        queries.append((perm[a], perm[b]))
    rng.shuffle(edges)
    return n, edges, queries


def case_noedge(rng):
    n = 1000
    queries = []
    for _ in range(603):
        a = rng.randrange(n)
        queries.append((a, a) if len(queries) % 3 == 0 and sum(1 for x, y in queries if x == y) < 190 else (a, rng.randrange(n)))
    return n, [], queries


def case_random(rng):
    n, m = 15000, 30000
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 9)) for _ in range(m)]
    srcs = [rng.randrange(n) for _ in range(2)]
    queries = [(rng.choice(srcs), rng.randrange(n)) for _ in range(15000)]
    return n, edges, queries


def case_chain(rng):
    n = 20000
    edges = [(i, i + 1, rng.randint(10 ** 11, 10 ** 12)) for i in range(n - 1)]
    for _ in range(3000):  # dearer shortcuts
        i = rng.randrange(n - 50)
        j = i + rng.randint(2, 50)
        edges.append((i, j, rng.randint(10 ** 12, 10 ** 12 * (j - i)) + 10 ** 11 * (j - i)))
    for _ in range(3000):  # edges back
        i = rng.randrange(1, n)
        j = rng.randrange(i)
        edges.append((i, j, rng.randint(10 ** 11, 10 ** 12)))
    srcs = [0, 1, 2]
    queries = [(srcs[i % 3], rng.randrange(n)) for i in range(10001)]
    return n, edges, queries


def case_fan(rng):
    n = 21003
    hub_a = 0
    leaves = list(range(1, 15001))
    sinks = list(range(15001, 20001))
    hub_b = 20001
    rest = list(range(20002, n))
    edges = [(hub_a, l, rng.randint(1, 10 ** 6)) for l in leaves]
    for l in leaves:
        for _ in range(2):
            edges.append((l, rng.choice(sinks), rng.randint(1, 10 ** 6)))
    for s in sinks:
        edges.append((s, hub_b, rng.randint(1, 10 ** 6)))
    edges += [(hub_b, r, rng.randint(1, 10 ** 6)) for r in rest]
    while len(edges) < 52120:
        edges.append((rng.randrange(n), rng.randrange(n), rng.randint(1, 10 ** 6)))
    srcs = [hub_a, hub_b]
    queries = [(srcs[i % 2], rng.randrange(n)) for i in range(10001)]
    return n, edges, queries


def case_repeat(rng):
    n, m = 7500, 17500
    edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10 ** 9)) for _ in range(m)]
    srcs = [rng.randrange(n) for _ in range(6)]
    pairs = [(srcs[i % 6], rng.randrange(n)) for i in range(25)]
    queries = [rng.choice(pairs) for _ in range(50000)]
    return n, edges, queries


def case_ties(rng):
    rows, cols = 60, 100
    gn = rows * cols
    n = 12345
    edges = []

    def w():
        return 0 if rng.random() < 0.335 else rng.choice([1, 2])

    for r in range(rows):
        for c in range(cols):
            a = r * cols + c
            if c + 1 < cols:
                edges.append((a, a + 1, w()))
                edges.append((a + 1, a, w()))
            if r + 1 < rows:
                edges.append((a, a + cols, w()))
                edges.append((a + cols, a, w()))
    for _ in range(8):
        edges.append((rng.randrange(gn), rng.randrange(gn), rng.randint(3, 64)))
    while len(edges) < 35249:
        edges.append((rng.randrange(gn, n), rng.randrange(gn, n), w()))
    srcs = [0, gn - 1, rng.randrange(gn)]
    queries = [(srcs[i % 3], rng.randrange(n)) for i in range(10000)]
    return n, edges, queries


def case_road(rng):
    rows, cols = 110, 110
    n = rows * cols
    edges = []
    for r in range(rows):
        for c in range(cols):
            a = r * cols + c
            for b in ((a + 1) if c + 1 < cols else None, (a + cols) if r + 1 < rows else None):
                if b is None:
                    continue
                fwd, back = (a, b) if rng.random() < 0.5 else (b, a)
                edges.append((fwd, back, rng.randint(1, 1000)))
                if rng.random() < 0.68:  # two-way street
                    edges.append((back, fwd, rng.randint(1, 1000)))
    for _ in range(20):
        edges.append((rng.randrange(n), rng.randrange(n), rng.randint(10000, 27692)))
    srcs = [0, n - 1, rng.randrange(n)]
    queries = [(srcs[i % 3], rng.randrange(n)) for i in range(10000)]
    return n, edges, queries


def case_many(rng):
    edges = []
    queries = []
    off = 0
    blocks = []
    for _ in range(150):
        s = rng.randint(40, 200)
        m = int(s * 1.75)
        edges += small_graph(rng, s, m, rng.choice([100, 10 ** 6, 10 ** 12]), off)
        blocks.append((off, s))
        off += s
    srcs = []
    for o, s in blocks:
        for _ in range(2):
            srcs.append(o + rng.randrange(s))
    while len(queries) < 1054:
        s0 = rng.choice(srcs)
        o, s = next(b for b in blocks if b[0] <= s0 < b[0] + b[1])
        queries.append((s0, o + rng.randrange(s)))
    return off, edges, queries


def case_mixed(rng):
    n = 13003
    rnd_n = 7000
    chain_n = 3000
    edges = []
    for _ in range(14000):
        edges.append((rng.randrange(rnd_n), rng.randrange(rnd_n), rng.randint(0, 10 ** 12)))
    c0 = rnd_n
    for i in range(chain_n - 1):
        edges.append((c0 + i, c0 + i + 1, rng.randint(10 ** 9, 10 ** 12)))
    hub = c0 + chain_n
    fan = list(range(hub + 1, n))
    edges += [(hub, f, rng.randint(1, 10 ** 9)) for f in fan]
    for _ in range(6000):
        edges.append((rng.choice(fan), rng.choice(fan), rng.randint(1, 10 ** 9)))
    edges.append((rng.randrange(rnd_n), c0, rng.randint(0, 10 ** 9)))
    edges.append((c0 + chain_n - 1, hub, rng.randint(0, 10 ** 9)))
    edges.append((rng.randrange(rnd_n), hub, rng.randint(0, 10 ** 9)))
    srcs = [0, rng.randrange(rnd_n), c0]
    queries = [(srcs[i % 3], rng.randrange(n)) for i in range(10000)]
    return n, edges, queries


CASES = [
    ("f01_small", case_small), ("f02_noedge", case_noedge), ("f03_random", case_random),
    ("f04_chain", case_chain), ("f05_fan", case_fan), ("f06_repeat", case_repeat),
    ("f07_ties", case_ties), ("f08_road", case_road), ("f09_many", case_many),
    ("f10_mixed", case_mixed),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=os.path.join(HERE, "in"))
    args = ap.parse_args()
    for i, (name, fn) in enumerate(CASES):
        rng = random.Random(args.seed * 100 + i)
        n, edges, queries = fn(rng)
        d = os.path.join(args.out, name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + ".in"), "w", newline="\n") as fh:
            fh.write(fmt(n, edges, queries))
        print("%-12s n=%d m=%d q=%d" % (name, n, len(edges), len(queries)))


if __name__ == "__main__":
    main()
