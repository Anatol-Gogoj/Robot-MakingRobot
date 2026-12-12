# Self-test of x1_bom_lib.py on a demo sub that holds one of each case. Asserts the rules.
# Run: freecadcmd run_bom_selftest.py   (from this folder)
# Writes bom_selftest/demo_bom.csv, demo_bom.txt, demo_bom.json and demo_diff.txt (its diff against a small made-up reference).
import os, sys
Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)
sys.dont_write_bytecode = True
import FreeCAD as App
import Part
import x1_check_lib as CL
import x1_bom_lib as BL

V = App.Vector
Out = os.path.join(Here, "bom_selftest")
os.makedirs(Out, exist_ok=True)


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


S = CL.Sub("Z")
S.mover("Z/m")
for i, L in enumerate((295, 295, 300)):
    S.part("Z/rail%d" % i, "MGN12 rail", "rail", "bought", "steel", Box(0, L, 0, 12, 0, 8), "Z/m", vendor="Motion Constrained",
           pn="MGN12HZ0C-%d-1" % L)
S.part("Z/screwF", "Tr8 screw F", "screw", "bought", "304 SS", Box(0, 8, 0, 8, 0, 300), "Z/m", vendor="VXB", pn="VXB 1134-4807")
S.part("Z/screwBad", "Tr8 screw (2-start)", "screw", "bought", "304 SS", Box(0, 8, 0, 8, 0, 250), "Z/m", vendor="VXB",
       pn="VXB 1141-2625")
for i in range(4):
    S.part("Z/collar%d" % i, "8 mm collar", "collar", "bought", "steel", Box(0, 16, 0, 16, 0, 8), "Z/m",
           vendor="McMaster-Carr", pn="6056N16")
for i in range(6):
    S.part("Z/beam%d" % i, "IR beam 3 mm", "sensor", "bought", "mixed", Box(0, 20, 0, 10, 0, 8), "Z/m", vendor="Digi-Key",
           pn="2167-ND")
for i in range(2):
    S.part("Z/motor%d" % i, "Stepper", "motor", "bought", "mixed", Box(0, 42, 0, 42, 0, 21.5), "Z/m",
           vendor="StepperOnline", pn="17HS08-1004S")
for i in range(2):
    S.part("Z/leg%d" % i, "Seat leg 8 mm, cut", "leg", "cut", "303 SS", Part.makeCylinder(4, 150), "Z/m",
           vendor="McMaster-Carr", pn="4143N18")
S.part("Z/plate", "Lift plate", "plate", "laser", "5052-H32", Box(0, 200, 0, 150, 0, 3.175), "Z/m", stock=".125 in",
       vendor="SendCutSend", pn="X1v2-plate")
S.part("Z/tray", "Printed block", "block", "print", "PETG-CF", Box(0, 50, 0, 50, 0, 20), "Z/m", vendor="in house",
       pn="X1v2-block")
S.part("Z/odd", "Something without a part number", "misc", "bought", "mixed", Box(0, 5, 0, 5, 0, 5), "Z/m",
       vendor="Amazon", pn="NO_PN", note="no listing read yet")
# fasteners: M2 FHCS x 6, M5 BHCS x 10, M5 SHCS x 40 (no read pn), M3 SHCS x 12 (kit), M2 into inserts
S.hole("Z/ins", "Z/tray", (10, 10, 20), (0, 0, -1), 3.0, depth=4, op="insert", size="M2", insert=("94180A307", 2.9))
for i in range(10):
    S.fastener("Z/m2f%d" % i, "M2", "fhcs", 6, (0, 0, 0), (0, 0, -1), "Z/m", [], ("insert", "Z/tray", "Z/ins"))
for i in range(4):
    S.fastener("Z/m5b%d" % i, "M5", "bhcs", 10, (0, 0, 0), (0, 0, -1), "Z/m", [], ("nut", "ISO4032"), washers=[("nut", "M5")])
S.fastener("Z/m5s", "M5", "shcs", 40, (0, 0, 0), (0, 0, -1), "Z/m", [], ("nut", "ISO4032"))
for i in range(3):
    S.fastener("Z/m3s%d" % i, "M3", "shcs", 12, (0, 0, 0), (0, 0, -1), "Z/m", [], ("tap", "Z/plate", "Z/ins"))
# a second screw out of one 2-pack, parts bought inside another line, the repo's own pn text
S.part("Z/screwS", "Tr8 screw S", "screw", "bought", "304 SS", Box(0, 8, 0, 8, 0, 300), "Z/m", vendor="VXB", pn="VXB 1134-4807")
for i in range(2):
    S.part("Z/nut%d" % i, "Tr8 nut (bought with the screw)", "nut", "bought", "brass", Box(0, 22, 0, 22, 0, 14), "Z/m",
           vendor="VXB", pn="with VXB 1134-4807")
for i in range(3):
    S.part("Z/block%d" % i, "MGN12H block (bought with its rail)", "block", "bought", "steel", Box(0, 45, 0, 27, 0, 13),
           "Z/m", vendor="Motion Constrained", pn="with MGN12HZ0C-295-1")
S.part("Z/half", "Beam half of a pair nobody orders", "sensor", "bought", "mixed", Box(0, 20, 0, 10, 0, 8), "Z/m",
       vendor="Adafruit", pn="with Adafruit 2168")
S.part("Z/hub5", "Coupling hub, 5 mm bore", "hub", "bought", "Al", Box(0, 16, 0, 16, 0, 8), "Z/m", vendor="McMaster-Carr",
       pn="6133N11, 5 mm bore (mcmaster.com/6133N11-6133N112)")
S.part("Z/hub8", "Coupling hub, 8 mm bore", "hub", "bought", "Al", Box(0, 16, 0, 16, 0, 8), "Z/m", vendor="McMaster-Carr",
       pn="6133N11 (8 mm bore)")
S.bom_extra("shuttle", "Pushrod wire 1.5 mm music wire, coil", "9666K69", "McMaster-Carr", 1, "coil")
S.bom_extra("electronics", "Stepper driver TB6600", "B08SG7L54W", "Amazon", 2, "pcs")

B = BL.Bom([S]).Build()
T = B.Write(os.path.join(Out, "demo_bom.csv"), os.path.join(Out, "demo_bom.txt"), os.path.join(Out, "demo_bom.json"))
ref = os.path.join(Out, "demo_reference.csv")                 # made up: one line the same, one changed, one removed
open(ref, "w", newline="").write("line,part_number,part,order_qty,line_total,cheap_line_total\r\n"
                                 "1,6056N16,8 mm collar,4,7.72,7.72\r\n2,9666K69,Pushrod wire,2,12.32,12.32\r\n"
                                 "3,GONE-1,A part no longer used,1,5.00,5.00\r\n")
D = BL.Diff(os.path.join(Out, "demo_bom.csv"), ref, os.path.join(Out, "demo_diff.txt"))


def Find(sub):
    r = [l_.d for l_ in B.L if sub in l_.d["part"] or sub == l_.d["part_number"]]
    assert r, "no line for %s" % sub
    return r


Bad = []
def Expect(cond, what):
    if not cond:
        Bad.append(what)


r = Find("MGN12HZ0C-295-1")[0]
Expect(r["order_qty"] == 2 and abs(float(r["line_total"]) - 159.28) < 0.01, "295 rails: 2 x 79.64 (one block each)")
r = [l_ for l_ in Find("MGN12HZ0C-300-1")][0]
Expect("QUOTE" in r["flags"] and r["price_basis"] == "ESTIMATE", "300 rail: QUOTE flag, ESTIMATE at 320")
Expect(any("Cut-length quote" in l_.d["part"] for l_ in B.L), "a cut-length quote line")
r = Find("VXB 1134-4807")[0]
Expect(r["need"] == 2 and r["order_qty"] == 1, "two lead screws out of one VXB 2-pack")
Expect(abs(float(r["line_total"]) - 80.0) < 0.01 and abs(float(r["cheap_line_total"]) - 49.98) < 0.01, "VXB 80 / 49.98")
r = Find("VXB 1141-2625")[0]
Expect("NOT_SINGLE_START" in r["flags"] and "FAIL" in r["flags"], "2-start screw flagged FAIL")
r = Find("6056N16")[0]
Expect(abs(float(r["line_total"]) - 7.72) < 0.01, "four 8 mm collars 4 x 1.93")
r = Find("485-2167")[0]
Expect("PN_REWRITTEN" in r["flags"] and abs(float(r["line_total"]) - 17.70) < 0.01, "2167 -> Mouser 485-2167, 6 x 2.95")
r = Find("17HS08-1004S")[0]
Expect("PRICE_CONFLICT" in r["flags"], "motor price conflict, vendor page against repo, flagged")
r = Find("4143N18")[0]
Expect(abs(float(r["line_total"]) - 29.90) < 0.01 and "4143N19" in r["cheap_part_number"], "legs: 2 x 4143N18, cheaper 1 x 4143N19")
r = Find("92125A052")[0]
Expect(abs(float(r["line_total"]) - 12.00) < 0.01, "M2 FHCS x 6 priced (pack 50)")
r = Find("92095A208")[0]
Expect(abs(float(r["line_total"]) - 17.80) < 0.01, "M5 BHCS x 10 priced")
r = Find("M5 SHCS x 40 (part number for this length not read)")[0]
Expect("NO_PN" in r["flags"], "M5 SHCS x 40 flagged NO_PN")
r = Find("94180A307")[0]
Expect(abs(float(r["line_total"]) - 22.63) < 0.01, "M2 inserts priced")
r = Find("9666K69")[0]
Expect(abs(float(r["line_total"]) - 6.16) < 0.01, "pushrod wire priced")
r = [l_.d for l_ in B.L if l_.d["part"].startswith("Shipping, SendCutSend")][0]
Expect(r["line_total"] in (0.0, "0.0", 0) or r["price_basis"] == "UNPRICED", "SendCutSend shipping by the $39 rule")
r = Find("Something without a part number")[0]
Expect("NO_PN" in r["flags"], "NO_PN part flagged")

r = Find("with VXB 1134-4807")[0]
Expect(r["price_basis"] == "INCLUDED" and r["line_total"] == 0.0 and "FAIL" not in r["flags"], "nuts inside the screw pack, $0")
r = Find("with MGN12HZ0C-295-1")[0]
Expect("BUNDLE_SHORT" in r["flags"], "3 blocks on 2 rails: BUNDLE_SHORT")
r = Find("with Adafruit 2168")[0]
Expect("BUNDLE_MISSING" in r["flags"], "a beam half with no pair ordered: BUNDLE_MISSING")
r = Find("Coupling hub, 5 mm bore")[0]
Expect(abs(float(r["line_total"] or 0) - 4.67) < 0.01 and "PN_VARIANT" not in r["flags"], "hub by the repo's own pn text: 4.67")
r = Find("Coupling hub, 8 mm bore")[0]
Expect(abs(float(r["line_total"] or 0) - 4.67) < 0.01 and "PN_VARIANT" in r["flags"], "8 mm hub: 4.67, flagged PN_VARIANT")
bk = BL.Book()                                             # made-up entry: the repo BoM's own lines come and go
bk.Repo["TEST1234"], bk.RepoMulti["TEST1234"] = BL.Price("TEST1234", "X", "two lengths", 5.0), {3.0, 5.0}
p_, n_ = bk.Get("TEST1234")
Expect(p_.PriceV == 5.0 and any("PRICE_AMBIGUOUS" in x for x in n_), "a pn with two repo prices: the higher, flagged")
for kit in ("B0FG2BRXL3", "B0FGV561HZ"):
    n = [l_ for l_ in B.L if l_.d["part_number"] == kit]
    Expect(len(n) <= 1, "one line per kit %s, got %d" % (kit, len(n)))
Expect(any("nuts" in l_.d["part"] and l_.d["part_number"] == "B0FGV561HZ" for l_ in B.L), "M5 kit carries the nuts and washers")

print("BOM total %.2f, cheaper %.2f, %d lines, %d unpriced, %d NO_PN" % (T["total"], T["cheap"], T["lines"],
                                                                        len(T["unpriced"]), len(T["no_pn"])))
Expect(D["removed"] == 1 and D["changed"] == 1, "the diff finds one removed and one changed line")
print("diff against the reference: this %.2f, ref %.2f, +%d -%d ~%d" % (D["this"], D["ref"], D["added"], D["removed"], D["changed"]))
print("SELFTEST: %s" % ("all rules hold" if not Bad else "FAILED: " + "; ".join(Bad)))
sys.stdout.flush()
os._exit(1 if Bad else 0)   # freecadcmd swallows SystemExit and its buffered output; this keeps both
