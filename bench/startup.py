"""Startup A/B: alternate subprocess runs of two main.py variants on one case dir.

Usage: python bench/startup.py A.py B.py CASE_DIR [--reps N]
Prints mean/median wall ms for each, plus the `-c pass` control.
"""
import os
import statistics
import subprocess
import sys
import tempfile
import time


def timed(argv, env):
    t = time.perf_counter()
    subprocess.run(argv, env=env, check=True)
    return time.perf_counter() - t


def main():
    a, b, case = sys.argv[1:4]
    reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 60
    out = tempfile.mkdtemp(prefix="sps_")
    env = dict(os.environ, MAKEFUN_INPUT_DIR=case, MAKEFUN_OUTPUT_DIR=out)
    py = [sys.executable, "-P", "-s"]
    res = {"control": [], "A": [], "B": []}
    for i in range(reps + 3):
        r = {"control": timed(py + ["-c", "pass"], env), "A": timed(py + [a], env), "B": timed(py + [b], env)}
        if i >= 3:
            for k, v in r.items():
                res[k].append(v)
    for k, v in res.items():
        print("%-8s mean %.2f ms  median %.2f ms  min %.2f ms" % (k, statistics.mean(v) * 1e3, statistics.median(v) * 1e3, min(v) * 1e3))
    print("B - A (mean): %.2f ms, (median): %.2f ms" % ((statistics.mean(res["B"]) - statistics.mean(res["A"])) * 1e3, (statistics.median(res["B"]) - statistics.median(res["A"])) * 1e3))


if __name__ == "__main__":
    main()
