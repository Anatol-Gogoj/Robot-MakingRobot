# Runs every fixture of x1_fixtures.py through x1_check_lib.py and asserts the outcome.
# Run: freecadcmd run_fixtures.py   (from this folder)
# Writes fixture_reports/<name>.txt and fixture_reports/summary.txt. Exits non-zero if any expectation fails.
import os, sys, re, time
Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)
sys.dont_write_bytecode = True
import x1_check_lib as CL
import x1_fixtures as FX

Out = os.path.join(Here, "fixture_reports")
os.makedirs(Out, exist_ok=True)

# (name, builder, must find these regexes among FAIL / CONFLICT lines, must NOT find these)
Cases = [
    ("corner_bracket_pass2", lambda: FX.CornerBracket(11.5), [r"F/scr_a x F/scr_b overlap|F/scr_b x F/scr_a overlap"], []),
    ("corner_bracket_pass3", lambda: FX.CornerBracket(12.5), [], [r"scr_a x F/scr_b|scr_b x F/scr_a"]),
    ("pem_tie_pass2", lambda: FX.PemTie(False), [r"T/bTieFL.*tip 12\.00 short of the PEM's far face", r"F-M3-1 needs 1\.50 sheet"], []),
    ("pem_tie_fixed", lambda: FX.PemTie(True), [], [r"T/bTieFL"]),
    ("detent_flat", lambda: FX.DetentBall("flat"), [r"listed contact D/tray - D/ball|listed contact D/ball - D/tray"], []),
    ("detent_ride", lambda: FX.DetentBall("ride"), [r"payload gap D/(mask - D/upper|upper - D/mask) 1\.6", r"sweep pull P0 -> P1.*payload gap D/(mask - D/upper|upper - D/mask) 1\.6"], []),
    ("detent_good", lambda: FX.DetentBall("good"), [], [r"D/ball", r"payload gap"]),
    ("misc_bad", lambda: FX.Misc(False), [r"drive M/lift: drive has no 'home': it cannot home",
                                          r"drive M/lift: drive has no 'ends'", r"margin M/tab 1\.2 x under",
                                          r"OWED item hides 1 failing check", r"CONFLICT.*kind 'design'"], []),
    ("misc_good", lambda: FX.Misc(True), [], [r"drive M/lift", r"margin M/tab", r"OWED item hides"]),
    ("lever_clips_block", lambda: FX.Lever(40.0), [r"sweep swing A0 -> A1 at t .*L/(lever x L/block|block x L/lever) overlap"], []),
    ("lever_clear", lambda: FX.Lever(60.0), [], [r"L/lever", r"L/block"]),
    ("screw_off_hole", lambda: FX.OffHole(0.5), [r"T/bTieFL.*off its hole T/tie_h: 0\.500"], []),
    ("tnut_m5x10_bottoms", lambda: FX.TNutRules("long"), [r"F/scr_a.*tip 10\.00 past the profile core"], []),
    ("tnut_roll_in", lambda: FX.TNutRules("rollin"), [r"F/scr_a.*roll-in spring T-nut: loose in this rail"], []),
    ("tnut_old_tuple", lambda: FX.TNutRules("old"), [r"CONFLICT F/scr_a: T-nut joint gives its own slot numbers"], []),
    ("shared_param_differs", lambda: FX.TNutRules("param"), [r"CONFLICT param Slot2020Lip: F gives 2\.0, the shared value is 1\.8"], []),
    ("engage_gap_0p6", lambda: FX.Engage(0.6), [r"approach gap E/(mask - E/tine|tine - E/mask) 0\.600 nominal, -0\.200 worst"],
     [r"payload gap E/(mask - E/tine|tine - E/mask)", r"E/pin"]),
    ("engage_gap_1p0", lambda: FX.Engage(1.0), [], [r"E/tine", r"E/pin", r"E/above"]),
    # ids, heads and washers, round parts across the travel
    ("id_taken_twice", lambda: FX.SameId(), [r"id 'M/lip' is both a part and a fastener"], [r"off its home stop"]),
    ("head_washer", lambda: FX.Heads("washer"), [], [r"H/"]),
    ("head_washer_wrong_p0", lambda: FX.Heads("washer_p0"), [r"head washer not seated on H/plate"], []),
    ("flat_head", lambda: FX.Heads("flat"), [], [r"H/"]),
    ("flat_head_proud", lambda: FX.Heads("flat_proud"), [r"flat head stands 0\.50 proud"], []),
    ("flat_head_no_csk", lambda: FX.Heads("flat_uncut"), [r"flat head not sunk"], []),
    ("flat_head_deep_csk", lambda: FX.Heads("flat_deep"), [r"flat head not seated"], []),
    ("cross_pin_hits_block", lambda: FX.CrossPin("hit"), [r"sweep rise LO -> HI.*X/(pin x X/block|block x X/pin) overlap 125\.0"], []),
    ("cross_pin_mask_1p9", lambda: FX.CrossPin("mask_1p9"), [r"sweep rise LO -> HI.*payload gap X/(pin - X/mask|mask - X/pin) 1\.9000"], []),
    ("cross_pin_mask_2p0", lambda: FX.CrossPin("clear"), [], [r"X/"]),
    ("guide_gap_reported", lambda: FX.Guide(), [], [r"M/rod"]),
    # export and load: the combined-run path (manifest.json + BREPs) must give the same verdicts
    ("roundtrip_pem_tie_pass2", lambda: CL.Load(FX.PemTie(False).export(os.path.join(Out, "rt_pem"))),
     [r"T/bTieFL.*tip 12\.00 short of the PEM's far face"], []),
    ("roundtrip_detent_ride", lambda: CL.Load(FX.DetentBall("ride").export(os.path.join(Out, "rt_detent"))),
     [r"sweep pull P0 -> P1.*payload gap D/(mask - D/upper|upper - D/mask) 1\.6"], []),
    ("roundtrip_misc_bad", lambda: CL.Load(FX.Misc(False).export(os.path.join(Out, "rt_misc"))),
     [r"drive M/lift: drive has no 'home'", r"OWED item hides 1 failing check"], []),
    # two subs together: ids from both, one combined report
    ("combined_bracket_and_tie", lambda: [FX.CornerBracket(11.5), FX.PemTie(False)],
     [r"F/scr_a x F/scr_b overlap|F/scr_b x F/scr_a overlap", r"T/bTieFL.*short of the PEM"], []),
]

Summary = []
bad = 0
for name, build, must, mustnot in Cases:
    t0 = time.time()
    S = build()
    res = CL.Check(S if isinstance(S, list) else [S], out_txt=os.path.join(Out, name + ".txt"), log=os.path.join(Out, name + ".log"),
                   title="FIXTURE " + name)
    lines = [t for _, t in res["fails"]] + ["CONFLICT " + c for c in res["conflicts"]]
    ok = True
    notes = []
    for pat in must:
        if not any(re.search(pat, ln) for ln in lines):
            ok = False
            notes.append("MISSING %s" % pat)
    for pat in mustnot:
        hit = [ln for ln in lines if re.search(pat, ln)]
        if hit:
            ok = False
            notes.append("UNWANTED %s: %s" % (pat, hit[0][:150]))
    bad += 0 if ok else 1
    Summary.append("%-4s %-22s %3d FAIL %2d CONFLICT %3.0f s  %s" % ("ok" if ok else "BAD", name, len(res["fails"]),
                                                                    len(res["conflicts"]), time.time() - t0,
                                                                    "; ".join(notes)))
    for ln in lines[:12]:
        Summary.append("       %s" % ln[:200])
open(os.path.join(Out, "summary.txt"), "w", encoding="ascii", errors="replace").write("\n".join(Summary) + "\n")
print("\n".join(Summary))
print("FIXTURES: %d of %d as expected" % (len(Cases) - bad, len(Cases)))
sys.stdout.flush()
os._exit(1 if bad else 0)   # freecadcmd swallows SystemExit and its buffered output; this keeps both
