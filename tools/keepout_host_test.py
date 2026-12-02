# Host test of the firmware keep-out gate (issue 285): compiles keepout_core.h and the generated keepout_zones.h with
# a host C++ compiler, once per head, and runs them against ui/tests/keepout-vectors.json, the answers of the reference
# gate in tools/build_head_interface.py. Every case must print the same refusal line (or none) as the reference.
#
#   python tools/keepout_host_test.py [--cxx g++]
#
# Float only, as on the AVR (a double is a float there). Exits non-zero on a failure or when no compiler is found.

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
Feature = os.path.join(Root, "firmware", "Marlin-2.1.2.7", "Marlin", "src", "feature")
Vectors = os.path.join(Root, "ui", "tests", "keepout-vectors.json")
Heads = (("A", "RMR_HEAD_GRIPPER_A"), ("B", "RMR_HEAD_GRIPPER_B"))


def TableNames(head):
    """Zone names of one head, in table order, from the generated header."""
    text = open(os.path.join(Feature, "keepout_zones.h"), encoding="ascii").read()
    macro = dict(Heads)[head]
    a = text.index("RMR_HEAD == %s" % macro)
    b = text.find("#elif", a)
    b = text.index("#else", a) if b < 0 else b
    return re.findall(r'KeepoutName\d+\[\] PROGMEM = "([^"]+)";', text[a:b])


def Cpp(head, cases, names):
    out = ["#include <cstdio>", "#include <cstring>", "#include <cstdint>", "#include <string>",
           "#define PROGMEM", "#define RMR_HEAD_GRIPPER_A 1", "#define RMR_HEAD_GRIPPER_B 2",
           "#define RMR_HEAD %s" % dict(Heads)[head], '#include "keepout_zones.h"',
           "static const uint8_t *Sel; static uint8_t NSel;",
           "static void Get(uint8_t i, keepout_core::Zone &z) { z = KeepoutZones[Sel[i]]; }",
           "static int Run(const char *name, const uint8_t *sel, uint8_t n, const float *p0, const float *p1,",
           "               bool homed, const char *want) {",
           "  Sel = sel; NSel = n; uint8_t idx = 0;",
           "  const keepout_core::Result r = keepout_core::gate(p0, p1, n, Get, homed, idx);",
           "  std::string got;",
           "  if (r == keepout_core::NOT_HOMED) got = \"Move refused: keep-out not homed (G28)\";",
           "  else if (r != keepout_core::ALLOWED) {",
           "    got = std::string(\"Move refused: keep-out \") + KeepoutNames[sel[idx]];",
           "    if (r == keepout_core::START_INSIDE) got += \" (start inside)\";",
           "  }",
           "  const bool ok = got == want;",
           "  if (!ok) printf(\"  FAIL  %s: got '%s', want '%s'\\n\", name, got.c_str(), want);",
           "  return ok ? 0 : 1;",
           "}",
           "int main() {", "  int bad = 0;"]
    for k, c in enumerate(cases):
        sel = list(range(len(names))) if c["zones"] is None else [names.index(n) for n in c["zones"]]
        f = lambda v: ", ".join("%.9ef" % x for x in v)   # exponent form: always a valid float literal
        out.append("  { static const uint8_t s[] = { %s }; const float a[4] = { %s }, b[4] = { %s };" % (
            ", ".join(str(i) for i in sel) or "0", f(c["p0"]), f(c["p1"])))
        out.append("    bad += Run(%s, s, %d, a, b, %s, %s); }" % (
            json.dumps(c["name"]), len(sel), "true" if c["homed"] else "false", json.dumps(c["want"] or "")))
    out += ['  printf("%%d of %d cases passed\\n", %d - bad);' % (len(cases), len(cases)), "  return bad ? 1 : 0;", "}"]
    return "\n".join(out) + "\n"


def Main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    args = ap.parse_args()
    cxx = shutil.which(args.cxx)
    if not cxx:
        sys.exit("no host C++ compiler (%s) found" % args.cxx)
    data = json.load(open(Vectors, encoding="ascii"))
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for head, _ in Heads:
            cases = [c for c in data["cases"] if c["head"] == head]
            names = TableNames(head)
            src = os.path.join(tmp, "keepout_%s.cpp" % head)
            exe = os.path.join(tmp, "keepout_%s.exe" % head)
            open(src, "w", encoding="ascii").write(Cpp(head, cases, names))
            r = subprocess.run([cxx, "-std=c++17", "-O2", "-Wall", "-Wextra", "-I", Feature, src, "-o", exe],
                               capture_output=True, text=True)
            if r.returncode:
                print(r.stdout + r.stderr)
                sys.exit("compile failed for head %s" % head)
            r = subprocess.run([exe], capture_output=True, text=True)
            print("head %s (%d zones): %s" % (head, len(names), r.stdout.strip()))
            bad += r.returncode != 0
    sys.exit(1 if bad else 0)


Main()
