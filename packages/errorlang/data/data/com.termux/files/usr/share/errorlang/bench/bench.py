#!/usr/bin/env python3
"""Compare the two engines, and optionally an older interpreter.

    python3 bench/bench.py                      # VM vs fast engine
    python3 bench/bench.py --old ../v0.2/main.py  # also time an older version

Startup (importing the standard library) is measured separately and subtracted,
so the "work" column is the cost of running the program itself.
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")
PROGRAMS = ["fib.el", "loop.el", "strings.el"]
RUNS = 3

OLD = None
if "--old" in sys.argv:
    OLD = sys.argv[sys.argv.index("--old") + 1]


def timed(command, runs=RUNS):
    best = 9e9
    output = ""
    for _ in range(runs):
        start = time.perf_counter()
        done = subprocess.run(command, capture_output=True, text=True)
        best = min(best, time.perf_counter() - start)
        output = done.stdout.strip()
    return best, output


def startup(main, extra=()):
    return timed([sys.executable, main, "--version"] + list(extra))[0]


def main():
    engines = [("vm", ["--no-sandbox"]),
               ("fast", ["--no-sandbox", "--fast"])]
    base = {}
    for name, extra in engines:
        base[name] = startup(MAIN, extra)
    if OLD:
        base["old"] = startup(OLD)

    header = "%-12s %10s %10s" % ("program", "vm (s)", "fast (s)")
    if OLD:
        header += " %10s" % "old (s)"
    header += "   %s" % "fast speedup (work)"
    print(header)
    print("-" * len(header))

    for program in PROGRAMS:
        path = os.path.join(HERE, program)
        times = {}
        outputs = {}
        for name, extra in engines:
            total, output = timed([sys.executable, MAIN] + extra + [path])
            times[name] = total - base[name]
            outputs[name] = output
        if OLD:
            total, output = timed([sys.executable, OLD, path])
            times["old"] = total - base["old"]
            outputs["old"] = output

        row = "%-12s %10.3f %10.3f" % (program, times["vm"], times["fast"])
        if OLD:
            row += " %10.3f" % times["old"]
        reference = times.get("old", times["vm"])
        row += "   %.1fx%s" % (reference / times["fast"],
                               "" if len(set(outputs.values())) == 1
                               else "  OUTPUT DIFFERS")
        print(row)

    print("")
    print("startup measured separately and removed: "
          + ", ".join("%s %.0f ms" % (k, v * 1000) for k, v in base.items()))


if __name__ == "__main__":
    main()
