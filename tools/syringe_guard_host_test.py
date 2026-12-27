# Host test of the firmware syringe guard (issue 568): compiles syringe_guard_core.h with a host C++ compiler, with the
# limits block of Configuration_adv.h as it stands, once per syringe place, and runs it against
# ui/tests/syringe-guard-vectors.json. ui/tests/syringe-guard.test.mjs runs the same cases through both UI pages.
#
#   python tools/syringe_guard_host_test.py [--cxx g++]
#
# The cases' Y is the carriage's. A head that hangs forward (RMR_HEAD_Y_OFFSET, issue 542) reads that much more in G-code,
# so the offset is added to every Y here, and the second opinion below has its limit at 50 plus the offset.
# Also checks that the block refuses Gripper-B with the syringe at today's place and an unknown place, that it accepts
# the other pairs, and, on a grid of random moves, that the test agrees with a second, simpler one that samples the path.
# Float only, as on the AVR (a double is a float there). Exits non-zero on a failure or when no compiler is found.

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
Marlin = os.path.join(Root, "firmware", "Marlin-2.1.2.7", "Marlin")
Feature = os.path.join(Marlin, "src", "feature")
Vectors = os.path.join(Root, "ui", "tests", "syringe-guard-vectors.json")
Places = (("today", "RMR_SYRINGE_PLACE_TODAY"), ("new", "RMR_SYRINGE_PLACE_NEW"))
Heads = ("RMR_HEAD_GRIPPER_A", "RMR_HEAD_GRIPPER_B")
Reasons = {None: "X_MAY_HOME", "Y not homed": "Y_NOT_HOMED", "Y not at the rear": "Y_NOT_REAR",
           "B not homed": "B_NOT_HOMED", "B down": "B_DOWN"}
Regions = {None: "ALLOWED", "beam": "BEAM", "column": "COLUMN", "head": "HEAD", "not homed": "NOT_HOMED"}


# Marlin's ENABLED(), so that the block's own #if lines decide
Enabled = """#define _CAT(a, ...) a##__VA_ARGS__
#define _P_ ~, 1
#define _P_1 ~, 1
#define _E3(a, b, ...) b
#define _E2(...) _E3(__VA_ARGS__)
#define _E1(v) _E2(_CAT(_P_, v), 0, 0)
#define ENABLED(v) _E1(v)"""


def Config():
    with open(os.path.join(Marlin, "Configuration_adv.h"), encoding="utf-8") as f:
        return f.read()


def YOffset(head):
    """G-code Y less carriage Y, read here and not by the compiler: Main() has the compiled value compared with it."""
    found = re.findall(r"(?m)^ *#define RMR_HEAD_Y_OFFSET +(-?[\d.]+)", Config())   # Gripper-B's, then Gripper-A's
    if len(found) != 2:
        sys.exit("RMR_HEAD_Y_OFFSET is defined %d times, not once per head" % len(found))
    off = float(found[head == Heads[0]])
    # Gripper-A is the zero. Gripper-B's adapter hangs it about 30 forward; near 0 its limits would be Gripper-A's.
    if not (off == 0 if head == Heads[0] else 20 <= off <= 40):
        sys.exit("FAIL: RMR_HEAD_Y_OFFSET of %s is %g" % (head[9:], off))
    return off


def ConfigBlock(head, place):
    """The head's and the guard's defines from Configuration_adv.h, with the head and the place replaced."""
    text = Config()
    a = text.index("#define RMR_HEAD_GRIPPER_A 1")
    end = "#endif // RMR_SYRINGE_GUARD"
    block = text[a:text.index(end, a) + len(end)]
    for name, value in (("RMR_HEAD", head), ("RMR_SYRINGE_PLACE", place)):
        block, n = re.subn(r"(?m)^#define %s\s+\S+" % name, "#define %s %s" % (name, value), block)
        if n != 1:
            sys.exit("%s is defined %d times in the block" % (name, n))
    if not re.search(r"(?m)^#define RMR_SYRINGE_GUARD\s*$", block):
        sys.exit("RMR_SYRINGE_GUARD is not enabled in Configuration_adv.h")
    return Enabled + "\n" + block + "\n"


def F(v):
    return "%.9ef" % v   # exponent form: always a valid float literal


def Cpp(head, place, key, data):
    off = YOffset(head)
    Native = lambda p: [p[0], p[1] + off, p[2]]
    out = [ConfigBlock(head, place), "#include <cstdio>", "#include <cmath>", '#include "syringe_guard_core.h"',
           "using namespace syringe_core;",
           'static_assert(float(RMR_HEAD_Y_OFFSET) == %s, "the block gives this head another offset");' % F(off),
           'static const char *Names[] = { "allowed", "beam", "column", "head", "not homed" };',
           "static int Move(const char *name, const float *a, const float *b, bool homed, Result want) {",
           "  const Result r = test(a, b, homed);",
           '  if (r != want) printf("  FAIL  %s: got %s, want %s\\n", name, Names[r], Names[want]);',
           "  return r != want;", "}",
           "static int Home(const char *name, float y, bool yh, float b, bool bh, XHome want) {",
           "  const XHome r = xHome(y, float(RMR_HEAD_Y_OFFSET), yh, b, bh);",
           '  if (r != want) printf("  FAIL  X home, %s: got %d, want %d\\n", name, int(r), int(want));',
           "  return r != want;", "}",
           "// The second opinion: walk the path in 4000 steps and ask at each point which regions hold it.",
           "static const double YLimit = 50 + %r;   // carriage Y 50, in G-code" % off,
           "static bool Sampled(const float *a, const float *b) {",
           "  const bool out = b[0] >= a[0] && b[1] <= a[1] && b[2] <= a[2];",
           "  if (out) return false;",
           "  for (int i = 0; i <= 4000; i++) {",
           "    const double t = i / 4000.0, x = a[0] + t * (b[0] - a[0]), y = a[1] + t * (b[1] - a[1]), s = a[2] + t * (b[2] - a[2]);",
           "    if (y > YLimit + 0.01 && s > 20.01) return true;   // Tol of the core",
           "    if (x < 299.99 && s > 20.01) return true;",
           "    if (%s && x < 299.99 && y > YLimit + 0.01) return true;" % ("true" if key == "new" else "false"),
           "  }", "  return false;", "}",
           "int main() {", "  int bad = 0;"]
    for c in data["moves"]:
        out.append("  { const float a[3] = { %s }, b[3] = { %s }; bad += Move(%s, a, b, %s, %s); }" % (
            ", ".join(map(F, Native(c["p0"]))), ", ".join(map(F, Native(c["p1"]))), json.dumps(c["name"]),
            "true" if c["homed"] else "false", Regions[c[key]]))
    for c in data["xhome"]:
        out.append("  bad += Home(%s, %s, %s, %s, %s, %s);" % (
            json.dumps(c["name"]), F(c["y"] + off), "true" if c["yHomed"] else "false", F(c["b"]),
            "true" if c["bHomed"] else "false", Reasons[c["want"]]))
    # Integer millimeters, so a sampled path is never closer to a limit than the sampling can see by rounding alone.
    rng = random.Random(568)
    pts = [[rng.choice((rng.randrange(0, 771), rng.randrange(280, 321))), rng.choice((rng.randrange(0, 201), rng.randrange(40, 61))),
            rng.choice((rng.randrange(0, 296), rng.randrange(10, 31)))] for _ in range(6000)]
    out.append("  static const short P[][3] = { %s };" % ", ".join("{%d,%d,%d}" % tuple(p) for p in pts))
    out += ["  const double Off = %r;" % off, "  int hits = 0, differ = 0;",
            "  for (int i = 0; i + 1 < %d; i++) {" % len(pts),
            "    const float a[3] = { float(P[i][0]), float(P[i][1] + Off), float(P[i][2]) }, b[3] = { float(P[i+1][0]), float(P[i+1][1] + Off), float(P[i+1][2]) };",
            "    const bool got = test(a, b, true) != ALLOWED, want = Sampled(a, b);",
            "    hits += want;",
            "    if (want && !got) { printf(\"  FAIL  random %d: %g %g %g -> %g %g %g let through\\n\", i, a[0], a[1], a[2], b[0], b[1], b[2]); bad++; }",
            "    differ += got && !want;   // a corner cut shorter than one sampling step",
            "  }",
            '  printf("%%d of %d cases passed; %%d random moves enter a region, %%d refused that the sampling missed\\n", %d - bad, hits, differ);' % (
                len(data["moves"]) + len(data["xhome"]), len(data["moves"]) + len(data["xhome"])),
            "  if (differ > 10) { printf(\"  FAIL  too many moves refused that enter no region\\n\"); bad++; }",
            "  return bad ? 1 : 0;", "}"]
    return "\n".join(out) + "\n"


def Compile(cxx, tmp, name, text):
    src, exe = os.path.join(tmp, name + ".cpp"), os.path.join(tmp, name + ".exe")
    open(src, "w", encoding="utf-8").write(text)
    r = subprocess.run([cxx, "-std=c++17", "-O2", "-Wall", "-Wextra", "-I", Feature, src, "-o", exe],
                       capture_output=True, text=True)
    return exe, r.returncode, r.stdout + r.stderr


def Main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = ap.parse_args()
    cxx = shutil.which(args.cxx)
    if not cxx:
        sys.exit("no host C++ compiler (%s) found" % args.cxx)
    data = json.load(open(Vectors, encoding="utf-8"))
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for head in Heads:
            for key, place in Places:
                exe, rc, log = Compile(cxx, tmp, "%s_%s" % (head, key), Cpp(head, place, key, data))
                label = "%s, syringe at %s place" % (head[9:], "today's" if key == "today" else "its new")
                if head.endswith("_B") and key == "today":
                    ok = rc != 0 and "needs the syringe at its new place" in log
                    print("%s: %s" % (label, "refused by the compiler, as it must be" if ok else "FAIL, not refused:\n" + log))
                    bad += not ok
                    continue
                if rc:
                    print("%s: FAIL, does not compile\n%s" % (label, log))
                    bad += 1
                    continue
                r = subprocess.run([exe], capture_output=True, text=True)
                print("%s, Y limit %g: %s" % (label, 50 + YOffset(head), r.stdout.strip()))
                bad += r.returncode != 0
        _, rc, log = Compile(cxx, tmp, "unknown", Cpp(Heads[0], "7", "today", data))
        ok = rc != 0 and "RMR_SYRINGE_PLACE must be" in log
        print("unknown syringe place: %s" % ("refused by the compiler, as it must be" if ok else "FAIL, not refused"))
        bad += not ok
    sys.exit(1 if bad else 0)


Main()
