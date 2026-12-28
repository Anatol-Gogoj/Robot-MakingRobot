# Host test of the firmware syringe guard (issues 568 and 636): compiles syringe_guard_core.h with a host C++ compiler, with
# the limits block of Configuration_adv.h as it stands, once per head and syringe place, and runs it against
# ui/tests/syringe-guard-vectors.json. ui/tests/syringe-guard.test.mjs runs the same cases through both UI pages.
#
#   python tools/syringe_guard_host_test.py [--cxx g++]
#
# The cases' Y is the carriage's. A head that hangs forward (RMR_HEAD_Y_OFFSET, issue 542) reads that much more in G-code,
# so the offset is added to every Y here, and the second opinion below has its limit at 50 plus the offset. Gripper-B runs
# once more with the numbers of the planned adapter (Adapter below), so an offset that is not 0 stays tested.
# The rails region (issue 636) holds only for Gripper-B with the syringe at today's place: that build runs the cases of
# "rails", whose Y is G-code Y, and the cases of "moves" at a Z that the region does not reach.
# Also checks that the block refuses an unknown place, and, on random moves, that the test agrees with a second, simpler
# one that samples the path.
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
Adapter = (("RMR_HEAD_X_OFFSET", "-10.0"), ("RMR_HEAD_Y_OFFSET", "30.0"), ("RMR_X_SWITCH_SHIFT", "26.0"))   # issue 542
Reasons = {None: "X_MAY_HOME", "Y not homed": "Y_NOT_HOMED", "Y not at the rear": "Y_NOT_REAR",
           "B not homed": "B_NOT_HOMED", "B down": "B_DOWN"}
Regions = {None: "ALLOWED", "beam": "BEAM", "column": "COLUMN", "head": "HEAD", "rails": "RAILS", "not homed": "NOT_HOMED",
           "Z not homed": "Z_NOT_HOMED"}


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


def YOffset(head, adapter):
    """G-code Y less carriage Y, read here and not by the compiler: Main() has the compiled value compared with it."""
    if adapter:
        return float(dict(Adapter)["RMR_HEAD_Y_OFFSET"])
    found = re.findall(r"(?m)^ *#define RMR_HEAD_Y_OFFSET +(-?[\d.]+)", Config())   # Gripper-B's, then Gripper-A's
    if len(found) != 2:
        sys.exit("RMR_HEAD_Y_OFFSET is defined %d times, not once per head" % len(found))
    off = float(found[head == Heads[0]])
    # Gripper-A is the zero. Gripper-B's collar hangs it in line with the column, good to about 2 (issue 636).
    if not (off == 0 if head == Heads[0] else abs(off) <= 3):
        sys.exit("FAIL: RMR_HEAD_Y_OFFSET of %s is %g" % (head[9:], off))
    return off


def ConfigBlock(head, place, adapter):
    """The head's and the guard's defines from Configuration_adv.h, with the head, the place and the adapter's numbers replaced."""
    text = Config()
    a = text.index("#define RMR_HEAD_GRIPPER_A 1")
    end = "#endif // RMR_SYRINGE_GUARD"
    block = text[a:text.index(end, a) + len(end)]
    for name, value in (("RMR_HEAD", head), ("RMR_SYRINGE_PLACE", place)):
        block, n = re.subn(r"(?m)^#define %s\s+\S+" % name, "#define %s %s" % (name, value), block)
        if n != 1:
            sys.exit("%s is defined %d times in the block" % (name, n))
    for name, value in Adapter if adapter else ():   # the first of each is Gripper-B's
        block, n = re.subn(r"(?m)^( *#define %s +)-?[\d.]+" % name, r"\g<1>" + value, block, count=1)
        if n != 1:
            sys.exit("%s is not in the block" % name)
    if not re.search(r"(?m)^#define RMR_SYRINGE_GUARD\s*$", block):
        sys.exit("RMR_SYRINGE_GUARD is not enabled in Configuration_adv.h")
    return Enabled + "\n" + block + "\n"


def F(v):
    return "%.9ef" % v   # exponent form: always a valid float literal


def Cpp(head, place, key, data, adapter=False):
    off, rails = YOffset(head, adapter), head == Heads[1] and key == "today"
    ry, rz = (float(re.findall(r"(?m)^ *#define %s +([\d.]+)" % n, Config())[0]) for n in ("RMR_RAILS_Y", "RMR_RAILS_Z"))
    if rails and (ry, rz) != (8, 100):
        sys.exit("FAIL: the rails cases are written for Y 8 and Z 100, not %g and %g: change them with the settings" % (ry, rz))
    Native = lambda p: [p[0], p[1] + off, p[2], 150]
    out = [ConfigBlock(head, place, adapter), "#include <cstdio>", "#include <cmath>", '#include "syringe_guard_core.h"',
           "#if %sdefined(RMR_SYRINGE_RAILS)" % ("!" if rails else ""), '  #error "the rails rule is on in the wrong builds"', "#endif",
           "using namespace syringe_core;",
           'static_assert(float(RMR_HEAD_Y_OFFSET) == %s, "the block gives this head another offset");' % F(off),
           'static const char *Names[] = { "allowed", "beam", "column", "head", "rails", "not homed", "Z not homed" };',
           "static int Move(const char *name, const float *a, const float *b, bool homed, bool zHomed, Result want) {",
           "  const Result r = test(a, b, homed, zHomed);",
           '  if (r != want) printf("  FAIL  %s: got %s, want %s\\n", name, Names[r], Names[want]);',
           "  return r != want;", "}",
           "static int Home(const char *name, float y, bool yh, float b, bool bh, XHome want) {",
           "  const XHome r = xHome(y, float(RMR_HEAD_Y_OFFSET), yh, b, bh);",
           '  if (r != want) printf("  FAIL  X home, %s: got %d, want %d\\n", name, int(r), int(want));',
           "  return r != want;", "}",
           "// The second opinion: walk the path in 4000 steps and ask at each point which regions hold it.",
           "static const double YLimit = 50 + %r;   // carriage Y 50, in G-code" % off,
           "static bool Sampled(const float *a, const float *b) {",
           "  const bool back = b[0] >= a[0] && b[1] <= a[1], out = back && b[2] <= a[2], down = back && b[3] >= a[3];",
           "  for (int i = 0; i <= 4000; i++) {",
           "    const double t = i / 4000.0, x = a[0] + t * (b[0] - a[0]), y = a[1] + t * (b[1] - a[1]), s = a[2] + t * (b[2] - a[2]), z = a[3] + t * (b[3] - a[3]);",
           "    if (!out && y > YLimit + 0.01 && s > 20.01) return true;   // Tol of the core",
           "    if (!out && x < 299.99 && s > 20.01) return true;",
           "    if (%s && !out && x < 299.99 && y > YLimit + 0.01) return true;" % ("true" if key == "new" else "false"),
           "    if (%s && !down && x < 299.99 && y > 8.01 && z < 99.99) return true;" % ("true" if rails else "false"),
           "  }", "  return false;", "}",
           "int main() {", "  int bad = 0;"]
    for c in data["moves"]:
        out.append("  { const float a[4] = { %s }, b[4] = { %s }; bad += Move(%s, a, b, %s, true, %s); }" % (
            ", ".join(map(F, Native(c["p0"]))), ", ".join(map(F, Native(c["p1"]))), json.dumps(c["name"]),
            "true" if c["homed"] else "false", Regions[c[key]]))
        if not rails:   # Z not homed must change nothing in the other builds
            out.append(out[-1].replace(", true, " + Regions[c[key]], ", false, " + Regions[c[key]]).replace("Move(\"", "Move(\"Z not homed; "))
    for c in data["rails"] if rails else ():
        out.append("  { const float a[4] = { %s }, b[4] = { %s }; bad += Move(%s, a, b, %s, %s, %s); }" % (
            ", ".join(map(F, c["p0"])), ", ".join(map(F, c["p1"])), json.dumps(c["name"]),
            "true" if c["homed"] else "false", "true" if c["zHomed"] else "false", Regions[c["rails"]]))
    for c in data["xhome"]:
        out.append("  bad += Home(%s, %s, %s, %s, %s, %s);" % (
            json.dumps(c["name"]), F(c["y"] + off), "true" if c["yHomed"] else "false", F(c["b"]),
            "true" if c["bHomed"] else "false", Reasons[c["want"]]))
    # Integer millimeters, so a sampled path is never closer to a limit than the sampling can see by rounding alone.
    rng = random.Random(568)
    pts = [[rng.choice((rng.randrange(0, 771), rng.randrange(280, 321))), rng.choice((rng.randrange(0, 201), rng.randrange(40, 61))),
            rng.choice((rng.randrange(0, 296), rng.randrange(10, 31))), 150] for _ in range(6000)]
    if rails:   # the syringe stays up in most, else beam and head hide the rails; every second Y near the limit
        pts = [[p[0], rng.choice((p[1], rng.randrange(0, 17))), rng.choice((0, 0, 0, p[2])), rng.choice((rng.randrange(0, 141), rng.randrange(90, 111)))] for p in pts]
    out.append("  static const short P[][4] = { %s };" % ", ".join("{%d,%d,%d,%d}" % tuple(p) for p in pts))
    out += ["  const double Off = %r;" % off, "  int hits = 0, differ = 0;",
            "  for (int i = 0; i + 1 < %d; i++) {" % len(pts),
            "    const float a[4] = { float(P[i][0]), float(P[i][1] + Off), float(P[i][2]), float(P[i][3]) }, b[4] = { float(P[i+1][0]), float(P[i+1][1] + Off), float(P[i+1][2]), float(P[i+1][3]) };",
            "    const bool got = test(a, b, true, true) != ALLOWED, want = Sampled(a, b);",
            "    hits += want;",
            "    if (want && !got) { printf(\"  FAIL  random %d: %g %g %g %g -> %g %g %g %g let through\\n\", i, a[0], a[1], a[2], a[3], b[0], b[1], b[2], b[3]); bad++; }",
            "    differ += got && !want;   // a corner cut shorter than one sampling step",
            "  }",
            '  printf("%%d of %d cases passed; %%d random moves enter a region, %%d refused that the sampling missed\\n", %d - bad, hits, differ);' % (
                (total := len(data["moves"]) * (1 if rails else 2) + len(data["xhome"]) + (len(data["rails"]) if rails else 0)), total),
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
        for head, adapter in ((Heads[0], False), (Heads[1], False), (Heads[1], True)):
            for key, place in Places:
                if adapter and key == "today":
                    continue   # syringe_guard.cpp refuses that pair: Y homes in front of the rails' limit
                exe, rc, log = Compile(cxx, tmp, "%s_%s_%d" % (head, key, adapter), Cpp(head, place, key, data, adapter))
                label = "%s%s, syringe at %s place" % (head[9:], " on the adapter" if adapter else "", "today's" if key == "today" else "its new")
                if rc:
                    print("%s: FAIL, does not compile\n%s" % (label, log))
                    bad += 1
                    continue
                r = subprocess.run([exe], capture_output=True, text=True)
                print("%s, Y limit %g: %s" % (label, 50 + YOffset(head, adapter), r.stdout.strip()))
                bad += r.returncode != 0
        _, rc, log = Compile(cxx, tmp, "unknown", Cpp(Heads[0], "7", "today", data))
        ok = rc != 0 and "RMR_SYRINGE_PLACE must be" in log
        print("unknown syringe place: %s" % ("refused by the compiler, as it must be" if ok else "FAIL, not refused"))
        bad += not ok
    sys.exit(1 if bad else 0)


Main()
