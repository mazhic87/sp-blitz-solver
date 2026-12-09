"""A/B compare two variants of main.py in-process, interleaved to cancel drift.

Usage: python bench/cmp.py A.py B.py [--reps N] [--cases DIR] [--extra FILE.in ...]
Prints per-case median and min (ms) for A and B, the B/A ratio of medians, and totals.
"""
import argparse
import gc
import os
import runpy
import statistics
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def one(main, indir, outdir):
    os.environ["MAKEFUN_INPUT_DIR"] = indir
    os.environ["MAKEFUN_OUTPUT_DIR"] = outdir
    sys.argv = [main]
    gc.enable()   # a variant may call gc.disable(); do not let that leak into the next run
    gc.collect()
    t = time.perf_counter()
    runpy.run_path(main, run_name="__bench__")["main"]()  # main() itself; not the __main__ guard (os._exit)
    return time.perf_counter() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--cases", default=os.path.join(HERE, "in"))
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--only", nargs="*", default=None, help="case names to run")
    args = ap.parse_args()

    cases = [(n, os.path.join(args.cases, n)) for n in sorted(os.listdir(args.cases))
             if os.path.isdir(os.path.join(args.cases, n)) and (not args.only or n in args.only)]
    for path in args.extra:
        stem = os.path.splitext(os.path.basename(path))[0]
        d = tempfile.mkdtemp(prefix="spx_")
        with open(path, "rb") as x, open(os.path.join(d, stem + ".in"), "wb") as y:
            y.write(x.read())
        cases.append((stem, d))
    outdir = tempfile.mkdtemp(prefix="spo_")
    ta = tb = ma = mb = 0.0
    print("%-12s %8s %8s %8s %8s %7s" % ("case", "A med", "A min", "B med", "B min", "B/A"))
    for name, d in cases:
        ra, rb = [], []
        one(args.a, d, outdir)
        one(args.b, d, outdir)
        for _ in range(args.reps):
            ra.append(one(args.a, d, outdir))
            rb.append(one(args.b, d, outdir))
        a, b = statistics.median(ra), statistics.median(rb)
        ta += a
        tb += b
        ma += min(ra)
        mb += min(rb)
        print("%-12s %8.1f %8.1f %8.1f %8.1f %7.3f" % (name, a * 1e3, min(ra) * 1e3, b * 1e3, min(rb) * 1e3, b / a))
    print("%-12s %8.1f %8.1f %8.1f %8.1f %7.3f" % ("TOTAL", ta * 1e3, ma * 1e3, tb * 1e3, mb * 1e3, tb / ta))


if __name__ == "__main__":
    main()
