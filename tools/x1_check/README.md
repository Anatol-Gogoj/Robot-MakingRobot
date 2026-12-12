# X1 storage tower: the checker and the BoM

These tools are for the detailed design of the X1 forklift storage tower (`docs/storage/X1_TOWER.md`, ADR-0040):
they check its parts and price them. The concept in `CAD/19_x1_tower/` has its own checks. They design nothing. The tower's two
subassemblies, A (fork, racks, integration) and B (cartridge lifts), build their geometry to `CONTRACT.md`
and run these tools on it.

| File | What it is |
|---|---|
| `CONTRACT.md` | The data contract: parts, holes, fasteners, movers, states, sequences, payloads, contacts, margins, OWED, BoM fields |
| `x1_check_lib.py` | The checker. `Sub` (build one), `CutHoles`, `Profile2020`, `Shared`, `TNuts`, `Mask()`, `Cartridge()`, `Check([subs], report)`, `Load(folder)`, `Main(fn)`, margin helpers |
| `x1_bom_lib.py` | The BoM: `Bom([subs]).Build().Write(csv, txt, json)`, `Diff(csv, reference_csv, txt)` |
| `make_payloads.py` | Builds the real mask and cartridge solids in `payloads/` from `tools/build_filter_cartridge.py` |
| `x1_fixtures.py`, `run_fixtures.py` | Known-bad cases and their corrected twins, run through the whole checker |
| `run_rules.py` | One known-bad case for every rule of the checker, and a proof that no rule is without one |
| `run_sweep_test.py` | The swept check against known answers and brute force |
| `run_bom_selftest.py` | The BoM rules on a demo subassembly |

## Run it from a clean clone

You need FreeCAD 1.1 and nothing else. Keep this folder inside the repository. The tools find the repository
root by themselves and read these files from it, without changing them:

| File | Why |
|---|---|
| `tools/build_belt_elevator.py` | Screw, nut, washer, thread and wall rules (read as text, never run) |
| `tools/stowage_interface.py` | Screw sizes that those rules use |
| `tools/build_filter_cartridge.py` | The mask and the cartridge |
| `docs/BOM_PURCHASE_2026-12-08_lines.csv` | Prices already read for this machine |

Open a terminal in this folder and run the tests. On Windows, `freecadcmd` is
`C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe`.

```
freecadcmd run_fixtures.py
freecadcmd run_rules.py
freecadcmd run_bom_selftest.py
freecadcmd run_sweep_test.py
```

| Test | Time | Expected |
|---|---|---|
| `run_fixtures.py` | about 1 min | `FIXTURES: 48 of 48 as expected` |
| `run_rules.py` | about 1 min | `RULES: all as expected` |
| `run_bom_selftest.py` | seconds | `SELFTEST: all rules hold` |
| `run_sweep_test.py` | about 11 min, or seconds with the environment variable `SWEEP_QUICK=1` | `SWEEP TEST: all as expected` |

- The first run builds `payloads/`, which takes a few seconds. A later run rebuilds it if the mask and cartridge
  generator has changed.
- The output appears **above** FreeCAD's banner.
- freecadcmd swallows tracebacks and exit codes, so every script here ends through `CL.Main` or `os._exit`. Use
  the same in yours.
- `payloads/`, `fixture_reports/` and `bom_selftest/` hold generated files.

## Check a subassembly

Put this script next to your model, then run it with `freecadcmd check_A.py` from that folder. Set `Tools` to
the path from your folder to this one.

```python
import os, sys
Here = os.path.dirname(os.path.abspath(__file__))
Tools = os.path.join(Here, "..", "x1_check")
sys.path.insert(0, Tools)
sys.dont_write_bytecode = True
import x1_check_lib as CL
import x1_bom_lib as BL
import a_fork_model                                   # yours: Build() returns a CL.Sub("A")

def Run():
    S = a_fork_model.Build()
    S.export(os.path.join(Here, "export_A"))          # the combined run reads this
    res = CL.Check([S], out_txt=os.path.join(Here, "A_checks.txt"), out_json=os.path.join(Here, "A_checks.json"),
                   log=os.path.join(Here, "A_checks.log"), title="X1 A (forklift)")
    BL.Bom([S]).Build().Write(os.path.join(Here, "A_bom.csv"), os.path.join(Here, "A_bom.txt"))
    print("A: %d FAIL, %d CONFLICT, %d OWED" % (res["counts"]["fail"], res["counts"]["conflict"], res["counts"]["owed"]))
    return 0 if not res["fails"] and not res["conflicts"] else 1

CL.Main(Run)
```

The combined run, once both exports exist. Set `ExportB` to B's export folder.

```python
import os, sys
Here = os.path.dirname(os.path.abspath(__file__))
Tools = os.path.join(Here, "..", "x1_check")
ExportB = os.path.join(Here, "..", "B_lifts", "export_B")
sys.path.insert(0, Tools)
sys.dont_write_bytecode = True
import x1_check_lib as CL
import x1_bom_lib as BL

def Run():
    subs = [CL.Load(os.path.join(Here, "export_A")), CL.Load(ExportB)]
    res = CL.Check(subs, out_txt=os.path.join(Here, "X1_checks.txt"), out_json=os.path.join(Here, "X1_checks.json"),
                   log=os.path.join(Here, "X1_checks.log"), title="X1 combined", profile="X1")
    T = BL.Bom(subs).Build().Write(os.path.join(Here, "X1_bom.csv"), os.path.join(Here, "X1_bom.txt"),
                                   os.path.join(Here, "X1_bom.json"))
    print("X1: %d FAIL, %d CONFLICT; BoM $%.2f as designed, $%.2f cheaper, %d UNPRICED, %d NO_PN" % (
        res["counts"]["fail"], res["counts"]["conflict"], T["total"], T["cheap"], len(T["unpriced"]), len(T["no_pn"])))
    return 0 if not res["fails"] and not res["conflicts"] else 1

CL.Main(Run)
```

`profile="X1"` makes the run FAIL when a required state is missing, such as both cartridge stacks full while the
deck passes (CONTRACT 5a).

The log (`log=`) gets one line per stage and per swept segment, so a long run can be watched.

## What the checker proves, and what it does not

Proves:
- That the required states were there: full stacks, each drive's whole travel, the fork's ways in and out of the
  racks, the recovery heights, and X1 beside the head at the press and at both cartridge stacks.
- Every pair of items, screws, nuts and washers included, in every state. An overlap passes only for an
  explicit `contact(a, b, reason, max_mm3)`, or for a screw in its own joint (allowance computed from the joint).
- Every payload keeps 2.000 nominal, with no slack, and 1.0 worst case after the tolerance chains. The report
  lists every payload pair under 3.0 with its chain.
- Every motion between consecutive states. Pure translation is checked exactly with a swept volume. Rotation is
  sampled with a proven bound, stated slack 0.025, and a FAIL past 600 samples.
- The hole table against the solids: each bore is cut, walled and sized for its op. Every screw lies on its holes'
  axes and reaches full thread in its tap, insert, PEM, nut or T-nut. Heads seat.
- SendCutSend DFM: gauge, size, flanges, 2 t to an edge, taps by gauge and only through faces, PEM edge and sheet,
  holes 6.0 from a bend. The P1S bed. Part numbers.
- Every driven mover homes, touching its stop, and has end stops. Its motor margin is computed here, not taken
  from the sub. Vertical screws self-lock.
- Margins under their required value FAIL whatever their basis. An OWED item that hides a FAIL is that FAIL. A
  design clash filed as OWED is a CONFLICT.

Does not prove (read the report with these in mind):
- **Two parts that are no payloads are only checked for overlap, over 0.01 mm3.** They need no gap: two moving parts
  0.01 apart pass. Give running clearances as a `margin`, or check them by hand.
- Tolerances are process defaults, all ASSUMED and listed as OWED, unless a part gives its own `tol`.
- Thread geometry is not modeled. Engagement comes from the screw's length and the hole records. A tapped hole is
  its tap drill.
- A home switch must be touched by its flag at home, or change state within 0.5 of a home edge. Its own travel (the
  D2F's PT, OT and the spread of its trip point) is not checked. List the switch-to-flag contact with the overlap you
  designed.
- A listed contact that slides is sampled by volume every 1.0 of travel, not swept.
- Strength is checked only where a sub gives `load_N` (strip) or a `margin` (anything else).
- Kinematics are joint-space interpolations between states. A real trajectory that leaves that path (an S-curve
  overshoot, a servo's own path) is not covered.

## Results from before contract v1.5 are void

**A swept check that passed under contract v1.1 to v1.4 (2026-12-11, before about 19:00) is not proof. Rerun it.**
That version missed clashes with round parts lying across the travel, read gaps to them too large, missed a
part wholly inside the swept volume, and reported clashes for parts that only touch.

Still valid from those versions: the checks of single states, holes, fasteners, DFM, drives, margins, and motions
with a rotation (a different, sampled check).

## What the tests cover

`run_sweep_test.py`:
- **Known answers:** 26 cases. The 13 in set B are the ones that uncovered the fault. The 13 in set C add a ball, a
  horizontal shaft, a bored roller, a tilted cylinder, touching faces, and near misses at 0.1.
- **Regression:** the old routine runs the same cases and must fail. It gives the wrong verdict on 11 of 13 in set B
  and 12 of 13 in set C. The one it gets right has only flat faces.
- **Random:** 211 pairs against brute force along the travel. No gap was overstated by more than 0.0002, and no clash
  was missed.

`run_rules.py`:
- Two small correct models, and small variants just inside a limit, must pass with 0 FAIL.
- Each known-bad case changes one thing and must produce that rule's own message.
- The test then reads the checker's source. If any message the checker can file was not triggered by a case, it fails.
  So a new rule needs a new case, and a rule that someone switches off is noticed.
- The numbers a report must give (gaps, tolerance chains, motor margins, assumptions) are looked for as well.

`run_fixtures.py`:

| Case | Verdict |
|---|---|
| Corner bracket, holes 11.5 from the corner | screw against screw, 1.49 mm3 (12.5 passes) |
| M3 x 12 into an F-M3-1 in .040 sheet | tip 12.00 short of the PEM's far face 13.00, and the F-M3-1 needs 1.50 sheet (.080 with M3 x 16 passes) |
| Detent ball under a flat tray | listed contact at 3.49 mm3, over its 0.05, in the state and in the sweep |
| Detent ball the tray rides over, 0.7 up | the mask's gap to the slot above is 1.600, in the state and as the exact swept minimum (a sunk ball passes) |

It also covers:
- a clash that exists only between two states (a lever through a block at 45 deg);
- a pin lying across a lift, with a block in its path and with a mask 1.9 beside it (2.0 passes);
- a screw 0.5 off its hole, a screw with a part's id, a head washer with `p0` on the part, and flat heads that stand
  proud, have no countersink, or sit over one cut too deep;
- a driven lift with no home or end stops, a margin under its requirement, an OWED item that hides a FAIL, and an
  OWED filed as a design clash;
- an engagement (CONTRACT 7a): a tine's 0.6 approach gap FAILs at -0.20 worst case (tolerances 0.80), and 1.0
  passes at 0.20, while the mask above keeps the 2.0 rule;
- the shared 2020 rail and T-nut rules (CONTRACT 10);
- a fixed post standing in a fixed stack; the same post with only a short stack in the states (the cover FAILs); a
  deck passing another sub's full stack, with and without that sub's rest state; a drive whose states stop short of
  its travel; a deck that passes the pressing head, or is never moved while it presses; a mask carried
  on both fork seats, or left in its rack; and an X1 run with its required states missing;
- an export and load round trip, and a combined run of two subs.

`run_bom_selftest.py`: packs, kits, bundles, quote lines, price conflicts, missing part numbers, cut stock, shipping
and the diff.

## About the prices

- Each price in `x1_bom_lib.py` names the vendor page it was read on, with the date. Prices move: read the cart
  before you order.
- Laser parts are an area ESTIMATE until a quote replaces them.
- The tools place no orders, sign in nowhere and send nothing.
