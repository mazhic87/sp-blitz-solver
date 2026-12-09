"""A/B the dev-board metric: wall time over the 4 public examples, net of an empty main.py.

Usage:
    python bench/ab.py A.py B.py [C.py ...] [--rounds N] [--python EXE] [--examples DIR]

Each round runs, in a shuffled order, an empty null main.py and every variant over all
examples (one `python -P -s main.py` subprocess per example, each in its own input dir).
Per variant it reports the median and mean over rounds of (variant total - null total of the
same round), in ms, plus the per-example median net times.  Standard library only.
"""
import argparse
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time

DEFAULT_EX = (r"C:\Users\24972\AppData\Local\Temp\claude\s\735996879151\scratchpad\mf\spkit"
              r"\u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6-kit\examples")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="+")
    ap.add_argument("--rounds", type=int, default=25)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--examples", default=DEFAULT_EX)
    args = ap.parse_args()

    work = tempfile.mkdtemp(prefix="spab_")
    null = os.path.join(work, "null.py")
    open(null, "w").write("")
    cases = []  # (name, indir, outdir)
    indir = os.path.join(args.examples, "input")
    for fn in sorted(os.listdir(indir)):
        if fn.endswith(".in"):
            d = os.path.join(work, "in_" + fn[:-3])
            os.makedirs(d)
            with open(os.path.join(indir, fn), "rb") as a, open(os.path.join(d, fn), "wb") as b:
                b.write(a.read())
            o = os.path.join(work, "out_" + fn[:-3])
            os.makedirs(o)
            cases.append((fn[:-3], d, o))

    progs = [("null", null)] + [(os.path.basename(os.path.dirname(os.path.abspath(v))) + "/" + os.path.basename(v), v)
                                for v in args.variants]
    names = [p[0] for p in progs]
    # make labels unique
    seen = {}
    for i, n in enumerate(names):
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[i] = "%s#%d" % (n, seen[n])
    ex_names = [c[0] for c in cases]
    times = {n: {e: [] for e in ex_names} for n in names}   # per variant, per example: wall per round
    rng = random.Random(1)
    for r in range(args.rounds + 2):                # 2 warm-up rounds
        for cname, d, o in cases:
            order = list(range(len(progs)))
            rng.shuffle(order)                       # variants interleaved at the finest grain
            env = dict(os.environ, MAKEFUN_INPUT_DIR=d, MAKEFUN_OUTPUT_DIR=o)
            for i in order:
                t = time.perf_counter()
                subprocess.run([args.python, "-P", "-s", progs[i][1]], env=env, check=True)
                dt = time.perf_counter() - t
                if r >= 2:
                    times[names[i]][cname].append(dt)

    def net_rounds(n):                               # per-round sum over examples of (variant - null)
        return [sum(times[n][e][k] - times["null"][e][k] for e in ex_names) for k in range(args.rounds)]

    def q(v, f):
        v = sorted(v)
        return v[min(len(v) - 1, int(f * len(v)))]

    print("python:", args.python, "| rounds:", args.rounds)
    print("null total median: %.1f ms" % (sum(statistics.median(times["null"][e]) for e in ex_names) * 1e3))
    for n in names[1:]:
        net = net_rounds(n)
        lo = sorted(net)[:max(1, len(net) * 3 // 4)]
        pe = "  ".join("%s %.1f" % (e[:6], (statistics.median(times[n][e]) - statistics.median(times["null"][e])) * 1e3)
                       for e in ex_names)
        mins = sum(min(times[n][e]) - min(times["null"][e]) for e in ex_names) * 1e3
        print("%-22s net med %5.1f  p25 %5.1f  p75 %5.1f  trim-mean %5.1f  min-diff %5.1f | %s"
              % (n, statistics.median(net) * 1e3, q(net, 0.25) * 1e3, q(net, 0.75) * 1e3,
                 statistics.mean(lo) * 1e3, mins, pe))

if __name__ == "__main__":
    main()
