"""Randomized + example checks for main.py.

Usage:
    python test/check.py [--rounds N] [--seed S] [--examples DIR]

DIR (optional) holds input/*.in and reference/*.out from the public kit.
Each case runs main.py in a subprocess via MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR
and is compared with a plain textbook tuple-heap Dijkstra.
"""
import argparse
import heapq
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "main.py")


def run_main(case_text, stem="case"):
    with tempfile.TemporaryDirectory() as tmp:
        ind = os.path.join(tmp, "in")
        outd = os.path.join(tmp, "out")
        os.makedirs(ind)
        os.makedirs(outd)
        with open(os.path.join(ind, stem + ".in"), "w", newline="\n") as fh:
            fh.write(case_text)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=ind, MAKEFUN_OUTPUT_DIR=outd)
        subprocess.run([sys.executable, MAIN], env=env, check=True)
        with open(os.path.join(outd, stem + ".out"), "rb") as fh:
            return fh.read().decode()


def norm(text):
    return [ln.rstrip(" \t\r\v\f") for ln in text.replace("\r\n", "\n").split("\n")]


def trim(lines):
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def textbook(n, edges, queries):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    cache = {}
    res = []
    for s, t in queries:
        if s not in cache:
            dist = {s: 0}
            done = set()
            pq = [(0, s)]
            while pq:
                d, u = heapq.heappop(pq)
                if u in done:
                    continue
                done.add(u)
                for v, w in adj[u]:
                    nd = d + w
                    if v not in dist or nd < dist[v]:
                        dist[v] = nd
                        heapq.heappush(pq, (nd, v))
            cache[s] = dist
        res.append(str(cache[s].get(t, -1)))
    return res


def gen_case(rng):
    n = rng.choice([1, 2, 3, 5, 8, 15, 40, 120, 400])
    kind = rng.choice(["tiny", "mid", "big", "zero", "none"])
    wmax = {"tiny": 3, "mid": 100, "big": 10 ** 12, "zero": 1, "none": 10}[kind]
    m = 0 if kind == "none" else rng.randint(0, 4 * n + 3)
    edges = []
    for _ in range(m):
        u = rng.randrange(n)
        v = u if rng.random() < 0.08 else rng.randrange(n)
        if kind == "zero":
            w = 0 if rng.random() < 0.7 else rng.randint(0, 2)
        elif kind == "big" and rng.random() < 0.3:
            w = rng.choice([0, 10 ** 12, 10 ** 12 - 1, rng.randint(0, 10 ** 12)])
        else:
            w = rng.randint(0, wmax)
        edges.append((u, v, w))
        if edges and rng.random() < 0.15:  # parallel edge, different weight
            edges.append((u, v, rng.randint(0, wmax)))
    if rng.random() < 0.2 and n > 3:  # a long chain with big weights
        base = rng.sample(range(n), min(n, 30))
        for a, b in zip(base, base[1:]):
            edges.append((a, b, rng.randint(10 ** 11, 10 ** 12)))
    rng.shuffle(edges)
    q = rng.randint(1, 60)
    queries = []
    srcs = [rng.randrange(n) for _ in range(rng.randint(1, 6))]
    for _ in range(q):
        r = rng.random()
        if r < 0.1:
            x = rng.randrange(n)
            queries.append((x, x))
        elif r < 0.3 and queries:
            queries.append(rng.choice(queries))
        elif r < 0.7:
            queries.append((rng.choice(srcs), rng.randrange(n)))
        else:
            queries.append((rng.randrange(n), rng.randrange(n)))
    lines = ["%d %d %d" % (n, len(edges), len(queries))]
    lines += ["%d %d %d" % e for e in edges]
    lines += ["%d %d" % x for x in queries]
    return n, edges, queries, "\n".join(lines) + "\n"


def gen_many_sources(rng):
    """n = 4000 with ~250 distinct sources: crosses main.py's fresh-list threshold (sources * n)."""
    n = 4000
    edges = []
    for _ in range(rng.randint(2000, 8000)):
        u = rng.randrange(n)
        v = u if rng.random() < 0.03 else rng.randrange(n)
        edges.append((u, v, rng.choice([0, 1, 5, rng.randint(0, 10 ** 12)])))
    queries = []
    for s in rng.sample(range(n), 250):
        queries.append((s, rng.randrange(n)))
        if rng.random() < 0.3:
            queries.append((s, s))
        if rng.random() < 0.3:
            queries.append((s, rng.randrange(n)))
    rng.shuffle(queries)
    lines = ["%d %d %d" % (n, len(edges), len(queries))]
    lines += ["%d %d %d" % e for e in edges]
    lines += ["%d %d" % x for x in queries]
    return n, edges, queries, "\n".join(lines) + "\n"


def mutate(text, m, kind):
    """Same case, different (still tolerable) file layout; expected answers do not change."""
    if kind == 1:
        return text.replace("\n", "\r\n")                  # CRLF line endings
    if kind == 2:
        return text.rstrip("\n")                           # no final LF
    if kind == 3:
        return text + "\n\n"                               # trailing blank lines
    if kind == 4:
        lines = text.split("\n")                           # blank line between edges and queries
        lines.insert(1 + m, "")
        return "\n".join(lines)
    if kind == 5:
        return "\n".join(ln + " " if ln else ln for ln in text.split("\n"))  # trailing spaces
    if kind == 6:
        lines = text.rstrip("\n").split("\n")              # blank line inside the query block
        lines.insert(1 + m + (len(lines) - 1 - m) // 2, "")
        return "\n".join(lines) + "\n"
    return text


def check_examples(exdir):
    indir = os.path.join(exdir, "input")
    refdir = os.path.join(exdir, "reference")
    bad = 0
    for name in sorted(os.listdir(indir)):
        if not name.endswith(".in"):
            continue
        stem = name[:-3]
        with open(os.path.join(indir, name), "rb") as fh:
            text = fh.read().decode()
        with open(os.path.join(refdir, stem + ".out"), "rb") as fh:
            ref = fh.read().decode()
        got = run_main(text, stem)
        if trim(norm(got)) == trim(norm(ref)):
            print("example %s: PASS" % stem)
        else:
            print("example %s: FAIL" % stem)
            bad += 1
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=12345)
    ap.add_argument("--examples", default=None)
    args = ap.parse_args()

    failures = 0
    if args.examples:
        failures += check_examples(args.examples)

    rng = random.Random(args.seed)
    for i in range(args.rounds):
        if i % 25 == 7:
            n, edges, queries, text = gen_many_sources(rng)
        else:
            n, edges, queries, text = gen_case(rng)
        want = textbook(n, edges, queries)
        text = mutate(text, len(edges), i % 10)   # kinds 1-6 vary the layout, others keep it
        got = trim(norm(run_main(text)))
        if got != want:
            failures += 1
            print("round %d: MISMATCH (n=%d m=%d q=%d)" % (i, n, len(edges), len(queries)))
            with open(os.path.join(HERE, "fail_%d.in" % i), "w", newline="\n") as fh:
                fh.write(text)
            break
    if failures:
        print("check.py: FAILED")
        sys.exit(1)
    print("check.py: %d random rounds passed (seed %d)" % (args.rounds, args.seed))


if __name__ == "__main__":
    main()
