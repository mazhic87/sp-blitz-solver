"""Benchmark main.py on the cases written by bench/gen.py.

Usage:
    python bench/run.py [--reps N] [--main PATH] [--cases DIR] [--extra FILE.in ...]
                        [--verify] [--profile CASE]

Reports per case (median over reps):
  wall   wall time of `python -P -s main.py` in a subprocess (ms)
  net    wall minus the median wall of a do-nothing `python -P -s -c pass` start (ms)
  inproc perf_counter of running main.py's code in this process via runpy (ms);
         process_time ticks at 15.6 ms on Windows, so perf_counter is used (single
         threaded, CPU bound), and the min is reported too
and totals.  `--verify` compares each output to a textbook Dijkstra (test/check.py).
Standard library only.
"""
import argparse
import gc
import os
import runpy
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "test"))


def run_sub(main, indir, outdir):
    """Wall seconds of one `python -P -s main.py` subprocess run."""
    env = dict(os.environ, MAKEFUN_INPUT_DIR=indir, MAKEFUN_OUTPUT_DIR=outdir)
    t = time.perf_counter()
    subprocess.run([sys.executable, "-P", "-s", main], env=env, check=True)
    return time.perf_counter() - t


def control(reps):
    """Median wall seconds of a do-nothing Python start."""
    walls = []
    for _ in range(reps):
        t = time.perf_counter()
        subprocess.run([sys.executable, "-P", "-s", "-c", "pass"], check=True)
        walls.append(time.perf_counter() - t)
    return statistics.median(walls)


def run_inproc(main, indir, outdir, reps):
    os.environ["MAKEFUN_INPUT_DIR"] = indir
    os.environ["MAKEFUN_OUTPUT_DIR"] = outdir
    old = sys.argv
    sys.argv = [main]
    ts = []
    try:
        for _ in range(reps):
            gc.enable()
            gc.collect()
            t = time.perf_counter()
            runpy.run_path(main, run_name="__bench__")["main"]()  # not the __main__ guard (os._exit)
            ts.append(time.perf_counter() - t)
    finally:
        sys.argv = old
    return statistics.median(ts), min(ts)


def verify(indir, name, outdir):
    import check
    with open(os.path.join(indir, name + ".in")) as fh:
        toks = fh.read().split()
    n, m, q = int(toks[0]), int(toks[1]), int(toks[2])
    p = 3
    edges = []
    for _ in range(m):
        edges.append((int(toks[p]), int(toks[p + 1]), int(toks[p + 2])))
        p += 3
    queries = []
    for _ in range(q):
        queries.append((int(toks[p]), int(toks[p + 1])))
        p += 2
    want = check.textbook(n, edges, queries)
    with open(os.path.join(outdir, name + ".out"), "rb") as fh:
        got = check.trim(check.norm(fh.read().decode()))
    return got == want, sum(1 for x in want if x == "-1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=7)
    ap.add_argument("--main", default=os.path.join(ROOT, "main.py"))
    ap.add_argument("--cases", default=os.path.join(HERE, "in"))
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--profile", default=None, help="cProfile the in-process run of one case")
    ap.add_argument("--only", nargs="*", default=None)
    args = ap.parse_args()

    cases = []
    for name in sorted(os.listdir(args.cases)):
        d = os.path.join(args.cases, name)
        if os.path.isdir(d) and (not args.only or name in args.only):
            cases.append((name, d))
    tmp_extra = []
    for path in args.extra:
        stem = os.path.splitext(os.path.basename(path))[0]
        d = tempfile.mkdtemp(prefix="spx_")
        with open(path, "rb") as a, open(os.path.join(d, stem + ".in"), "wb") as b:
            b.write(a.read())
        cases.append((stem, d))
        tmp_extra.append(d)

    outdir = tempfile.mkdtemp(prefix="spo_")
    if args.profile:
        import cProfile
        import pstats
        name, d = next(c for c in cases if c[0] == args.profile)
        os.environ["MAKEFUN_INPUT_DIR"] = d
        os.environ["MAKEFUN_OUTPUT_DIR"] = outdir
        sys.argv = [args.main]
        pr = cProfile.Profile()
        pr.enable()
        runpy.run_path(args.main, run_name="__bench__")["main"]()
        pr.disable()
        pstats.Stats(pr).sort_stats("cumulative").print_stats(12)
        return

    cw = control(args.reps)
    print("control (python -P -s -c pass): wall %.1f ms" % (cw * 1e3))
    print("%-12s %8s %8s %8s %8s" % ("case", "wall", "net", "inproc", "inp_min"))
    tw = ti = tm = 0.0
    allok = True
    for name, d in cases:
        w = statistics.median([run_sub(args.main, d, outdir) for _ in range(args.reps)])
        ip, ipmin = run_inproc(args.main, d, outdir, args.reps * 3)
        tw += w
        ti += ip
        tm += ipmin
        line = "%-12s %8.1f %8.1f %8.1f %8.1f" % (name, w * 1e3, (w - cw) * 1e3, ip * 1e3, ipmin * 1e3)
        if args.verify:
            ok, neg = verify(d, name, outdir)
            allok &= ok
            line += "  verify=%s (-1 answers: %d)" % ("OK" if ok else "MISMATCH", neg)
        print(line)
    print("%-12s %8.1f %8.1f %8.1f %8.1f" % ("TOTAL", tw * 1e3, (tw - cw * len(cases)) * 1e3, ti * 1e3, tm * 1e3))
    if args.verify:
        print("verify:", "ALL OK" if allok else "FAILED")
        if not allok:
            sys.exit(1)


if __name__ == "__main__":
    main()
