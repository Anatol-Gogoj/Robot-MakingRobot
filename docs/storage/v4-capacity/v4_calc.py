# Storage towers v4 capacity study (2026-11-28): calc script.
# Question: how many masks (library A/B, U axis) and cartridges (C/D, I axis) the two belt towers can hold if the
# stacks come down toward the tabletop, which drive layout gets there, and what it costs in loads and run time.
# Run:  python v4_calc.py   (writes v4_calc.txt and v4_calc.json next to this file; no FreeCAD needed)
#
# Frame (tools/stowage_interface.py): x from the strip's left edge, y from the inner front wall, z above the table.
# Every input names its source. Tags: SI = tools/stowage_interface.py v20261128-A (#279, branch
# claude/275-storage-interface-14690c at bc4f62d); BE = tools/build_belt_elevator.py v20261128-D, the v3 working copy
# of #282 (read 2026-11-28 20:08, before PR #288 merged it) and its _Checks.txt;
# BS = the 2026-11-27 belt elevator study (BeltElevator_calc.py, local); LE = the 2026-11-20 study's
# lanes/L-E/L-E_sim.py (local); RT = that study's review/STUDY_BRIEF.md (RT-ops corrections). ASSUMED = an estimate
# or a layout choice nobody has measured or read. UNCONFIRMED = from memory, to be read before use.

import json
import math
import os
import random
import statistics

Here = os.path.dirname(os.path.abspath(__file__))
Out = []


def Say(s=""):
    Out.append(s)


def Floor(x):
    return int(math.floor(x + 1e-9))


# ------------------------------------------------------------------------------------------------ inputs
I = dict(
    # items and faces (SI Item, Faces)
    BarePitch=5.133573,      # SI Item BarePitch (PROVISIONAL, #247)
    CartPitch=4.762,         # SI Item CartPitch (PROVISIONAL, #247)
    S0=344.0,                # SI Faces S0: library placement surface
    CPick=350.0,             # SI Faces CPick
    DLand=339.5,             # SI Faces DLandTop
    MaskN=0.14,              # BE LA StackN / 32: mask weight, estimate (#247 "estimated, not weighed")
    CartN=0.31,              # BE Mat CartN
    LibToday=32, CartToday=40,      # SI Counts
    # v3 library tower (BE checks "Clamp window" and LA)
    V3LibTabCentre=(75.5, 261.5),   # BE checks: tab centre window (2 mm over the drive flanges, under the idler cheeks)
    V3LibTabToBlockTop=69.5,        # BE LA: pad top - 23.5 is the upper block top, tab centre is pad top - 93
    V3LibTabToBlockBot=30.9,        # BE LA: lower block bottom = pad top - 23.5 - (55 + 45.4) = tab centre - 30.9
    V3LibRail=(45.0, 320.5),        # BE LA RailZ
    # v3 cartridge tower (BE checks): carriage 62.6 tall, window 70.85 (2 over the base bar top 68.85) to 324.5
    V3CartWindow=(70.85, 324.5), CartCarriageH=62.6,
    # worm stages (BE P Hz, SI LowFloorTop) and the floor bands (SI cable routes)
    WormTop=95.0, LowFloorTop=97.0, BandTop=30.0, ShaftZ=40.0,
    BasePlateT=6.35,                # BE LA BaseT
    RailStopH=6.0,                  # ASSUMED: printed or steel end stop under the lowest block
    # pulleys: GT2, 2 mm pitch. Flange radii ASSUMED (v3 uses OD 43 printed flanges on the 60T; the 20T flange r 9 is
    # BE PC IdFlangeR, itself ASSUMED); 30T flange r 12.5 ASSUMED (tooth OD about 18.6 plus 3 mm)
    FlangeR={20: 9.0, 30: 12.5, 60: 21.5},
    PulleyGap=2.0,                  # BE: carriages stay 2 mm off the drive flanges and the idler flanges
    # library top: a 20T toothed idler (Ooznest, as BE PC) at axle 320 under a 4.76 mm 6061 head plate at
    # 332.09..336.85, inside the library ceiling 337 (SI Faces LibCeiling)
    LibTopIdlerZ=320.0, LibHeadPlateT=4.76, LibCeiling=337.0,
    LibTabH=24.0,                   # BE LA TabH
    MGN12H_L=45.4,                  # BE LA BlockL (HIWIN G99TE24-2410 p. 88, read by the v3 builder)
    MGN12C_L=34.7,                  # UNCONFIRMED (memory of the same HIWIN table; not read)
    MGN7H_L=30.8,                   # BE PC BlkL (read)
    MGN7C_L=22.5,                   # UNCONFIRMED (memory of the same HIWIN table; not read)
    BlockGap=1.0,
    # pad structure depth inside the stack footprint, pad top to underside (BE LA: ring 3.18 + disc 6.35; PC PadT 4.76)
    LibPadDepth=3.18 + 6.35, CartPadDepth=4.76,
    CWebDepth=58.3, DWebDepth=47.8, # BE checks: web inner depths under the pads (s -48..50)
    PadLevelTongue=5.0,             # ASSUMED: extra depth of a pad-level web tongue when the web may not hang lower
    MinSlack=1.0,                   # this study's rule: at least 1 mm of spare travel in every window
)

P = I["BarePitch"]
PC = I["CartPitch"]


def PitchR(teeth):
    """GT2 pitch radius, mm."""
    return teeth * 2.0 / (2 * math.pi)


Say("Storage towers v4 capacity study, calc (2026-11-28)")
Say("=" * 100)
Say("Inputs: SI = tools/stowage_interface.py v20261128-A; BE = tools/build_belt_elevator.py v20261128-D (v3 working")
Say("copy, #282); BS = 2026-11-27 belt study; LE = 2026-11-20 L-E sim; ASSUMED and UNCONFIRMED as tagged in the script.")
Say()

# --------------------------------------------------------------------- 1. the rough ceiling in the brief
Say("1. The brief's rough ceiling (stacks down to z 40), checked")
LibCeil40 = Floor((I["S0"] - 40.0) / P)
CartCeil40D = Floor((I["DLand"] - 40.0) / PC)
CartCeil40C = Floor((I["CPick"] - 40.0) / PC)
Say("  library: (S0 %.1f - 40) / %.4f = %.2f -> %d masks (brief: about 59): confirmed" % (
    I["S0"], P, (I["S0"] - 40) / P, LibCeil40))
Say("  cartridges: D lands 10.5 under C's pick, so D binds: (339.5 - 40) / 4.762 = %.2f -> %d (C alone would give %d;"
    % ((I["DLand"] - 40) / PC, CartCeil40D, CartCeil40C))
Say("  brief: about 64): corrected to %d, since D's pad must reach as low as C's stroke takes it" % CartCeil40D)
Say("  But the floor is not what binds a coupled belt tower. A carriage clamps the run, so it travels the full stroke,")
Say("  and the stroke plus the carriage's own height must fit between the loop's two turnarounds (section 2).")
Say()

# --------------------------------------------------------------------- 2. what binds today (v3)
Say("2. What sets each column's lowest pad in v3 (Q1)")
t0, t1 = I["V3LibTabCentre"]
lo = max(t0, I["V3LibRail"][0] + I["V3LibTabToBlockBot"])
hi = min(t1, I["V3LibRail"][1] - I["V3LibTabToBlockTop"])
V3LibTravel = hi - lo
V3LibMax = Floor((V3LibTravel - I["MinSlack"]) / P)
Say("  library: tab centre %.1f..%.1f (drive flanges at 61.5 + 2 + half the 24 mm tab; idler cheeks at 275.5), blocks"
    % (t0, t1))
Say("    on rails %.1f..%.1f, 69.5 above and 30.9 below the tab centre: centre %.1f..%.1f, %.1f of travel" % (
    I["V3LibRail"][0], I["V3LibRail"][1], lo, hi, V3LibTravel))
Say("    -> at most %d masks; v3 holds 32 (164.27, %.1f spare). The 60T drive pulley at z 40 (flange top 61.5), the"
    % (V3LibMax, V3LibTravel - 32 * P))
Say("    93 mm clamp drop and the two-block carriage set the floor; the pad never reaches the worm stage (z 95), the")
Say("    cable bands (z 30) or the table. The cage spiders (z 125..130) sit under the lowest pad (179.7) by choice.")
c0, c1 = I["V3CartWindow"]
V3CartTravel = c1 - c0 - I["CartCarriageH"]
V3CartMax = Floor((V3CartTravel - I["MinSlack"]) / PC) + 1
Say("  cartridges: carriage 62.6 tall in %.2f..%.1f (2 over the base bar, which spans the 60T drive pulley; 2 under the"
    % (c0, c1))
Say("    20T idlers at 336.5): %.2f of travel -> at most %d; v3 holds 40 (185.72, %.2f spare). The base bar over the 60T"
    % (V3CartTravel, V3CartMax, V3CartTravel - 39 * PC))
Say("    and the 62.6 carriage set the floor. The webs do not: BE sizes each web from its column's lowest pad, so its")
Say("    inner part ends 1.5 over the cartridge worm housing (CartGeom: Din = lowest pad - 96.5); the tubes start at z 140.")
Say()

# --------------------------------------------------------------------- 3. capacity model and variants
Say("3. Capacity by drive layout (Q2). Rule: N is the smaller of the window bound and the floor bound, each with")
Say("   1 mm spare. Window bound: the clamp tab between the turnarounds and the blocks between the rail's ends,")
Say("   their offset chosen by the carriage design. Floor bound: the pad's underside over what lies below it.")


def LibN(tabLo, tabHi, blockLo, blockHi, blockSpan, floorTop, padDepth):
    tabTravel = tabHi - tabLo - I["LibTabH"]
    blockTravel = blockHi - blockLo - blockSpan
    wTravel = min(tabTravel, blockTravel)
    nW = Floor((wTravel - I["MinSlack"]) / P)
    padLowFloor = floorTop + padDepth
    nF = Floor((I["S0"] - padLowFloor - I["MinSlack"]) / P)
    n = min(nW, nF)
    bind = "tab window" if (nW <= nF and tabTravel <= blockTravel) else ("block window" if nW <= nF else "floor")
    return dict(N=n, NWindow=nW, NFloor=nF, TabTravel=tabTravel, BlockTravel=blockTravel, Bind=bind,
                PadLow=I["S0"] - n * P, Spare=min(wTravel, I["S0"] - padLowFloor) - n * P)


def CartN(carrLo, carrHi, carrH, floorTopC, depthC, floorTopD, depthD):
    travel = carrHi - carrLo - carrH
    nW = Floor((travel - I["MinSlack"]) / PC) + 1
    nFC = Floor((I["CPick"] - (floorTopC + depthC) - I["MinSlack"]) / PC)
    nFD = Floor((I["DLand"] - (floorTopD + depthD) - I["MinSlack"]) / PC)
    n = min(nW, nFC, nFD)
    bind = "carriage window" if n == nW else ("floor under C" if n == nFC else "floor under D")
    return dict(N=n, NWindow=nW, NFloorC=nFC, NFloorD=nFD, Travel=travel, Bind=bind,
                CPadLow=I["CPick"] - n * PC, DPadLow=I["DLand"] - n * PC, Spare=travel - (n - 1) * PC)


R = {}
two12H = 2 * I["MGN12H_L"] + I["BlockGap"]          # 91.8
two12C = 2 * I["MGN12C_L"] + I["BlockGap"]          # 70.4
two7H = I["CartCarriageH"]                           # 62.6 (BE PC PlateH: 30.8 + 1 + 30.8)
two7C = 2 * I["MGN7C_L"] + I["BlockGap"]            # 46.0
libTabHi = I["LibTopIdlerZ"] - I["FlangeR"][20] - I["PulleyGap"]          # 309.0
libRailTop = I["LibCeiling"] - 0.15 - I["LibHeadPlateT"]                  # 332.09
libRailBot = I["BasePlateT"] + I["RailStopH"]                             # 12.35
tab30 = I["ShaftZ"] + I["FlangeR"][30] + I["PulleyGap"]                   # 54.5
tab20 = I["ShaftZ"] + I["FlangeR"][20] + I["PulleyGap"]                   # 51.0

# D1: drives where they are (worm stages under the columns, z <= 95); smaller pulleys; re-proportioned carriages
R["D1 lib (rec.)"] = LibN(tab30, libTabHi, libRailBot, libRailTop, two12H, I["LowFloorTop"], I["LibPadDepth"])
R["D1 lib, bands kept"] = LibN(tab30, libTabHi, I["BandTop"] + 1.0, libRailTop, two12H, I["LowFloorTop"],
                               I["LibPadDepth"])
R["D1 lib, 20T drive"] = LibN(tab20, libTabHi, libRailBot, libRailTop, two12H, I["LowFloorTop"], I["LibPadDepth"])
R["D1 lib, 2 x MGN12C"] = LibN(tab30, libTabHi, libRailBot, libRailTop, two12C, I["LowFloorTop"], I["LibPadDepth"])
cartBar = I["ShaftZ"] + I["FlangeR"][30] + 1.0 + I["BasePlateT"] + I["PulleyGap"]     # 61.85
# both webs pass over the cartridge worm housing (BE: x 195..235.5, z 0..95). BE sizes each web from its column's
# lowest pad (CartGeom: Din = lowest pad - 96.5), so the webs follow the pads down; the floor bound is a web too shallow
# to carry S2, here a 20 mm inner depth from the pad top (ASSUMED; v3's neck is 39.6 deep)
WebMin = 20.0
R["D1 cart (rec.)"] = CartN(cartBar, I["V3CartWindow"][1], two7H, I["WormTop"] + 1.5, WebMin,
                            I["WormTop"] + 1.5, WebMin)
R["D1 cart, 2 x MGN7C"] = CartN(cartBar, I["V3CartWindow"][1], two7C, I["WormTop"] + 1.5, WebMin,
                                I["WormTop"] + 1.5, WebMin)
R["D1 cart, no base bar"] = CartN(tab30, I["V3CartWindow"][1], two7H, I["WormTop"] + 1.5, WebMin,
                                  I["WormTop"] + 1.5, WebMin)
# D2: worm stages moved to the back strip, tiny turnarounds at the floor, the loop's floor strands run to the drive
# (an omega); the two floor strands stack, so the upper one sets the higher turnaround: 30T drive, strands at
# z 4 and 23.1, upper 20T idler axle 29.5
d2Upper = 4.0 + 2 * PitchR(30) + PitchR(20)
d2Tab = d2Upper + I["FlangeR"][20] + I["PulleyGap"]
R["D2 lib"] = LibN(d2Tab, libTabHi, libRailBot, libRailTop, two12H, I["BandTop"], I["LibPadDepth"])
R["D2 lib, 2 x MGN12C"] = LibN(d2Tab, libTabHi, libRailBot, libRailTop, two12C, I["BandTop"], I["LibPadDepth"])
R["D2 cart"] = CartN(d2Upper + I["FlangeR"][20] + 1.0 + I["BasePlateT"] + I["PulleyGap"], I["V3CartWindow"][1],
                     two7H, I["BandTop"], I["CWebDepth"], I["BandTop"], I["DWebDepth"])
# D3: turnarounds, drives and the carriages' low end pass through cut-outs in the tabletop; floor bound only
# (floor ring 6.35 under the pads; webs replaced by pad-level tongues)
R["D3 lib"] = LibN(-1e3, libTabHi, -1e3, libRailTop, two12H, I["BasePlateT"], I["LibPadDepth"])
R["D3 cart"] = CartN(-1e3, I["V3CartWindow"][1], two7H, I["BasePlateT"], I["CartPadDepth"] + I["PadLevelTongue"],
                     I["BasePlateT"], I["CartPadDepth"] + I["PadLevelTongue"])
for k, v in R.items():
    if k.startswith("D3"):
        Say("  %-22s N %2d  (window open below the table; binds: floor; pads %s; spare %.2f)" % (
            k, v["N"], ("%.2f" % v["PadLow"]) if "lib" in k else ("C %.2f, D %.2f" % (v["CPadLow"], v["DPadLow"])),
            min(v["Spare"], I["S0"] - I["BasePlateT"] - I["LibPadDepth"] - v["N"] * P) if "lib" in k else
            I["DLand"] - I["BasePlateT"] - I["CartPadDepth"] - I["PadLevelTongue"] - v["N"] * PC))
    elif "lib" in k:
        Say("  %-22s N %2d  (window %2d, floor %2d; tab %.1f, blocks %.1f; binds: %s; pad low %.2f; spare %.2f)" % (
            k, v["N"], v["NWindow"], v["NFloor"], v["TabTravel"], v["BlockTravel"], v["Bind"], v["PadLow"],
            v["Spare"]))
    else:
        Say("  %-22s N %2d  (window %2d, floor C %2d, D %2d; travel %.2f; binds: %s; pads C %.2f, D %.2f; spare %.2f)"
            % (k, v["N"], v["NWindow"], v["NFloorC"], v["NFloorD"], v["Travel"], v["Bind"], v["CPadLow"],
               v["DPadLow"], v["Spare"]))
Say("  D4 (drive on top, inverted loop): no plan room for a worm stage at z 240..337 beside either spine (the A-B gap")
Say("    between the column keep-ins is 20 mm, the C-D wedge 17 to 21 mm), and nothing in the strip may rise above")
Say("    StorageCeiling 350 (SI) under the 360 transit plane. Infeasible; not scored.")
Say("  Window inputs: library tab %.1f (30T flange top + 2) or %.1f (20T) to %.1f (20T top idler at axle %.0f); rails"
    % (tab30, tab20, libTabHi, I["LibTopIdlerZ"]))
Say("    %.2f..%.2f (base plate + %.0f mm stop; head plate 4.76 mm under the 337 ceiling); cartridge %.2f (base bar over a"
    % (libRailBot, libRailTop, I["RailStopH"], cartBar))
Say("    30T drive and 20T idler at z 40) to 324.5 (v3). D2 upper strand turnaround axle %.1f. D3 window open below the"
    % d2Upper)
Say("    table. Floor: pad underside 2 mm over the worm stages (SI LowFloorTop 97); the C and D webs are re-derived from")
Say("    the new lowest pads as BE does (inner depth from the pad top: C %.1f, D %.1f at 42; C %.1f, D %.1f at 46), with a"
    % (R["D1 cart (rec.)"]["CPadLow"] - 96.5, R["D1 cart (rec.)"]["DPadLow"] - 96.5,
       R["D1 cart, 2 x MGN7C"]["CPadLow"] - 96.5, R["D1 cart, 2 x MGN7C"]["DPadLow"] - 96.5))
Say("    20 mm minimum (ASSUMED); D3 on a 6.35 floor ring.")
d3LibDepth = libTabHi - I["LibTabH"] - R["D3 lib"]["N"] * P
d3CartDepth = I["V3CartWindow"][1] - I["CartCarriageH"] - (R["D3 cart"]["N"] - 1) * PC
Say("  D3 needs the library tab window to start at %.1f and the cartridge carriage window at %.1f, so the bottom"
    % (d3LibDepth, d3CartDepth))
d3LibAxle = -(d3LibDepth - I["PulleyGap"] - I["FlangeR"][30])
d3CartAxle = -(d3CartDepth - I["PulleyGap"] - I["BasePlateT"] - 1.0 - I["FlangeR"][30])
Say("    turnaround axles sit about %.0f and %.0f below the tabletop, and the worm stages (95 tall, 55 of it on one side"
    % (d3LibAxle, d3CartAxle))
Say("    of the wheel axis, hung inverted) reach about %.0f and %.0f below it. The table, its thickness and what is under"
    % (d3LibAxle + 55, d3CartAxle + 55))
Say("    it are UNMEASURED.")
Say()

# pitch sensitivity (#247)
Say("  Pitch sensitivity of the recommended D1 windows (#247 thinner mask and cartridge), N:")
libW = min(R["D1 lib (rec.)"]["TabTravel"], R["D1 lib (rec.)"]["BlockTravel"]) - I["MinSlack"]
libF = I["S0"] - I["LowFloorTop"] - I["LibPadDepth"] - I["MinSlack"]
cartW = R["D1 cart (rec.)"]["Travel"] - I["MinSlack"]
Sens = {}
for p in (5.1336, 4.8, 4.6, 4.4):
    Sens["lib %.4f" % p] = min(Floor(libW / p), Floor(libF / p))
for p in (4.762, 4.512, 4.262, 3.762):
    Sens["cart %.3f" % p] = Floor(cartW / p) + 1
Say("    bare mask pitch 5.134 / 4.8 / 4.6 / 4.4: %s masks" % " / ".join(str(Sens[k]) for k in Sens if "lib" in k))
Say("    cartridge pitch 4.762 / 4.512 / 4.262 / 3.762: %s cartridges" % " / ".join(
    str(Sens[k]) for k in Sens if "cart" in k))
Say()

# --------------------------------------------------------------------- 4. scores
Say("4. Scores (1 = worst, 5 = best; weights capacity 3, cost 1, stiffness 2, access 2, cable routes 1, unknowns 2)")
W = dict(Capacity=3, Cost=1, Stiffness=2, Access=2, Routes=1, Unknowns=2)
Scores = {
    "D0 v3 as is (32/40)": dict(Capacity=1, Cost=5, Stiffness=4, Access=4, Routes=3, Unknowns=4),
    "D1 drives stay under the pads, small pulleys (44/42)": dict(Capacity=3, Cost=4, Stiffness=4, Access=4, Routes=3,
                                                                 Unknowns=4),
    "D2 drives at the back, floor omega (44..47/45)": dict(Capacity=3, Cost=2, Stiffness=2, Access=3, Routes=3,
                                                           Unknowns=2),
    "D3 through the tabletop (63/67)": dict(Capacity=5, Cost=1, Stiffness=3, Access=2, Routes=2, Unknowns=1),
}
Tot = {}
for k, s in Scores.items():
    Tot[k] = sum(W[c] * s[c] for c in W)
    Say("  %-54s %s  total %d of %d" % (k, " ".join("%s %d" % (c[:4], s[c]) for c in W), Tot[k], 5 * sum(W.values())))
for wc in (5, 7):
    W2 = dict(W, Capacity=wc)
    t = {k: sum(W2[c] * s[c] for c in W2) for k, s in Scores.items()}
    Say("  with capacity weighted %d: %s" % (wc, ", ".join("%s %d" % (k.split(" ")[0], v) for k, v in t.items())))
Say("  D3 does not overtake D1 even at capacity weight 7. If the table is measured and a cut-out approved (D3's")
Say("  unknowns 1 -> 4, +6), D3 ties D1 at capacity weight 5 and wins at 7.")
Say()

# --------------------------------------------------------------------- 5. loads (Q3) for D1
Say("5. Loads with the bigger stacks (Q3), recommended D1: 30T drive pulleys, U and I drivers at 0.5 A")
T08 = (13.0, 16.0)            # BS: 17HS08-1004S holding torque, N.cm, at 1.0 A (two listings)
EtaHi, EtaLo = 0.224, 0.125   # BE checks: forward efficiency at mu 0.2 and 0.4
WheelRating, StartFactor = 1.96, 2.0   # BE: KHK PG1-50R1 allowable 1.96 N.m, 200 % starting basis
Amps = 0.5                    # ASSUMED: the TB6600's lowest DIP setting (to read on its label); torque ~ current
NL, NC = R["D1 lib (rec.)"]["N"], R["D1 cart (rec.)"]["N"]
LibAMoving, LibBMoving = 15.14, 4.43   # BE checks: carriage A's and B's moving weight, N
CartCMoving, CartDMoving = 0.317 * 9.81, 0.291 * 9.81   # BE checks: moving mass C 317 g, D 291 g
BiasN = 6.0                   # BE LA BiasN: one-way load on the library worm
LibBFull = NL * I["MaskN"]
BiasAdd = max(0.0, BiasN - (LibAMoving - LibBMoving - LibBFull))
LibHeavy = LibAMoving + BiasAdd + NL * I["MaskN"]
CartHeavy = CartCMoving + NC * I["CartN"]
Loads = {}
for name, teeth, heavy, net in (("library", 30, LibHeavy, LibHeavy - LibBMoving),
                                ("cartridge", 30, CartHeavy, CartHeavy - CartDMoving),
                                ("library v3 (60T)", 60, LibAMoving + 4.48, None)):
    r = PitchR(teeth) / 1000.0
    s2 = (110.0 + heavy) * r
    d = dict(Teeth=teeth, HeavySideN=heavy, S2WheelNm=s2, S2VsRating=WheelRating / s2)
    if net is not None:
        tm = T08[1] / 100.0 * Amps / 1.0
        stallWheel = tm * 50 * EtaHi
        need = net * r / (50 * EtaLo)
        d.update(MotorNcmAtAmps=tm * 100, StallPadN=stallWheel / r, RunNeedNcm=need * 100,
                 RunMargin=(T08[0] / 100.0 * Amps) / need)
    Loads[name] = d
    Say("  %-17s %dT r %.2f: heavier side %.1f N; S2 (110 N + that) %.2f N.m on the wheel = %.2fx under KHK's 1.96" % (
        name, teeth, r * 1000, heavy, s2, WheelRating / s2))
    if net is not None:
        Say("                    at %.1f A the 17HS08 holds about %.1f N.cm: a stall pushes the pad with %.0f N (S2 asks 110;"
            % (Amps, d["MotorNcmAtAmps"], d["StallPadN"]))
        Say("                    ISO/TS 15066 hand 140, BS); lifting the %.1f N one-way load needs %.2f N.cm at mu 0.4:"
            % (net, d["RunNeedNcm"]))
        Say("                    margin %.1f on the lower listing (13 N.cm at 1 A, scaled to %.1f A)" % (
            d["RunMargin"], Amps))
Say("  v3 for comparison: BE checks print 2.48 N.m at S2, 1.26x OVER the 1.96 life rating (an owner decision). With")
Say("  30T pulleys the S2 torque halves and stays under the rating itself, so the 4037N133 wheel and the 17HS08 stay;")
Say("  nothing is replaced. The price is half the speed per motor turn (1.2 mm) and a current set to 0.5 A.")
Say("  Library bias: with B full (%d masks, %.2f N) A must carry %.2f N more steel (%.0f g) to keep the 6 N one-way load"
    % (NL, LibBFull, BiasAdd, BiasAdd / 9.81 * 1000))
Say("    (BE rule). Belt preload rule 1.25 x the heavier side: library %.1f N against 30 (BE), cartridge %.1f N against 25:"
    % (1.25 * LibHeavy, 1.25 * CartHeavy))
Say("    both ok. SDP/SI's working tension for 6 mm GT2 is about 21.5 N and Gates lists 169 N (BS cannot reconcile them);")
Say("    v3 already runs above the SDP/SI figure.")
# pad S1 chains scaled from BE checks (library A 0.0282 mm at 9.15 N on the arm; cartridge C 0.0173 at 15.5 N)
libParts = 9.15 - 4.48
s1Lib = 0.0282 * (NL * I["MaskN"] + libParts) / 9.15
s1Cart = 0.0173 * (NC * I["CartN"] + CartCMoving) / 15.5 + 0.0003 * ((58.3 / 48.0) ** 3 - 1)
Say("  Pad sag S1 (whole chain, scaled from BE's printed chains by the pad load): library %.4f mm, cartridge %.4f mm," % (
    s1Lib, s1Cart))
Say("    both under 0.05. The library blocks sit 46.4 apart instead of 55, and BE's pitch-couple share grows by")
Say("    (55 / 46.4)^2 = 1.40; on BE's vertical S3 chain (0.0765 at B) that is at most +0.031: about 0.11, under 0.5.")
BeltEA = 18000 * 6 / 25.4 * 0.82 * 4.448     # BS: SDP/SI 2M GT2 modulus, N per unit strain
lFull = 66.5 - I["ShaftZ"]                     # full column's tab centre over the drive axle at its lowest
loop = 2 * (libTabHi - I["ShaftZ"]) + math.pi * (PitchR(30) + PitchR(20))
kFull = BeltEA * (1 / lFull + 1 / (loop - lFull))
Say("  Belt stretch: a full column sits at the bottom, next to the drive; %.0f mm of belt under it gives %.0f N/mm and"
    % (lFull, kFull))
Say("    %.4f mm for the whole library stack (loop about %.0f mm)." % (NL * I["MaskN"] / kFull, loop))
Say()

# --------------------------------------------------------------------- 6. process (Q4)
Say("6. Process (Q4)")
Stations = dict(A=(67.5, 103.6875), B=(67.5, 283.6875), C=(196.0, 213.6875), D=(196.0, 93.6875),
                T1=(345.0, 283.6875), T2=(345.0, 103.6875))       # SI Axes
Faces = dict(A=344.328, B=344.328, C=350.0, D=355.0, T1=308.037, T2=308.037)   # SI Faces (ring face)
Transit = 360.0                                                                # SI Transit: every storage move
VMax = dict(x=400.0, y=333.0, z=50.0)       # Configuration.h DEFAULT_MAX_FEEDRATE (LE)
AMax = dict(x=500.0, y=200.0, z=100.0)      # Configuration.h DEFAULT_MAX_ACCELERATION (LE)
Dw = dict(Pick=0.5, Release=1.0, Strip=1.0, Eject=1.0, Arm=1.0)   # LE, ASSUMED
LegRT, PickCheck = 0.4, 0.6                  # RT: host round trip per leg; lift-3-mm-then-read after a library pick
UFeed, UAccel = 10.0, 50.0                   # ASSUMED, as LE (30T: 10 mm/s is 500 motor rpm)
Window = 475.0                               # SI: 480 s cure less 5 s


def Trap(d, v, a):
    if d <= 0:
        return 0.0
    if d <= v * v / a:
        return 2.0 * math.sqrt(d / a)
    return d / v + v / a


def XY(dx, dy):
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return 0.0
    v, a = 1e9, 1e9
    for d, k in ((dx, "x"), (dy, "y")):
        u = abs(d) / L
        if u > 1e-9:
            v, a = min(v, VMax[k] / u), min(a, AMax[k] / u)
    return Trap(L, v, a)


UStep = Trap(P, UFeed, UAccel)


class Head:
    def __init__(s):
        s.At, s.Face, s.T = "T1", Faces["T1"], 0.0

    def Go(s, to):
        x0, y0 = Stations[s.At]
        x1, y1 = Stations[to]
        s.T += Trap(abs(Transit - s.Face), VMax["z"], AMax["z"]) + XY(x1 - x0, y1 - y0) + \
            Trap(abs(Transit - Faces[to]), VMax["z"], AMax["z"]) + LegRT
        s.At, s.Face = to, Faces[to]


def NextUse(seq, i, m):
    for j in range(i, len(seq)):
        if seq[j] == m:
            return j
    return 10 ** 6


def RunDevice(seq, rng, n, policy):
    lib = list(range(n))
    rng.shuffle(lib)
    piles = [lib[0::2], lib[1::2]]
    names = ("A", "B")
    held, heldT = None, None
    h = Head()
    pa = [None]
    out = []

    def U(col, mode):
        # put column col's top at S0 (pick) or its top surface at S0 - p (place); count pitch steps of pad A
        K = 2 * I["S0"] - n * P
        target = (I["S0"] if mode == "pick" else I["S0"] - P) - len(piles[col]) * P
        a = target if col == 0 else K - target
        if pa[0] is not None:
            h.T += Trap(abs(a - pa[0]), UFeed, UAccel)
        pa[0] = a

    for i, x in enumerate(seq):
        t0, moves = h.T, 0
        if held is not None:
            h.T += Dw["Strip"]
            h.Go("D")
            h.T += Dw["Eject"]
        if held == x:
            h.Go("C")
            h.T += Dw["Pick"]
            h.Go(heldT)
            h.T += Dw["Arm"]
            out.append((0, h.T - t0))
            continue
        a = 0 if x in piles[0] else 1
        b = 1 - a
        while piles[a][-1] != x:
            U(a, "pick")
            h.Go(names[a])
            h.T += Dw["Pick"] + PickCheck
            m = piles[a].pop()
            U(b, "place")
            h.Go(names[b])
            h.T += Dw["Release"]
            piles[b].append(m)
            moves += 1
        U(a, "pick")
        h.Go(names[a])
        h.T += Dw["Pick"] + PickCheck
        piles[a].pop()
        tx = "T2" if heldT == "T1" else "T1"
        h.Go(tx)
        h.T += Dw["Release"]
        if held is not None:
            h.Go(heldT)
            h.T += Dw["Pick"]
            if policy == "shorter":
                k = 0 if len(piles[0]) <= len(piles[1]) else 1
            elif policy == "x column":
                k = a
            else:
                sc = [min([NextUse(seq, i + 1, m) for m in p[-3:]] or [10 ** 6]) for p in piles]
                k = 0 if sc[0] >= sc[1] else 1
            U(k, "place")
            h.Go(names[k])
            h.T += Dw["Release"]
            piles[k].append(held)
            moves += 1
        h.Go("C")
        h.T += Dw["Pick"]
        h.Go(tx)
        h.T += Dw["Arm"]
        held, heldT = x, tx
        out.append((moves, h.T - t0))
    return out


Sim = {}
for n in (I["LibToday"], NL, R["D3 lib"]["N"]):
    for policy in ("x column", "shorter", "lookahead"):
        for rname in ("random over the library", "random over 32 of them"):
            rng = random.Random(7)
            mv, sec = [], []
            for _ in range(200):
                pool = n if rname.startswith("random over the") else min(32, n)
                seq = [rng.randrange(pool) for _ in range(32)]
                o = RunDevice(seq, rng, n, policy)
                for m, s in o[1:]:
                    mv.append(m)
                    sec.append(s)
            mv.sort()
            sec.sort()
            k = len(sec)
            Sim[(n, policy, rname)] = dict(MovesMean=statistics.mean(mv), MovesMax=mv[-1], SecMean=statistics.mean(sec),
                                           SecP95=sec[int(0.95 * k)], SecMax=sec[-1],
                                           OverWindow=sum(1 for s in sec if s > Window) / k,
                                           OverCount=sum(1 for s in sec if s > Window), Layers=k)
Say("  Seconds per layer (one mask swapped per layer, 200 random 32-layer devices; move times from the axis limits,")
Say("  LE's dwells, RT's 0.4 s per leg and 0.6 s pick check, U at 10 mm/s and 50 mm/s^2 in series), against 475 s:")
Say("  %-6s %-10s %-26s %8s %8s %9s %9s %9s %12s" % ("masks", "policy", "recipe", "moves", "max", "mean s", "p95 s",
                                                   "max s", "> 475 s"))
for (n, pol, rn), v in Sim.items():
    Say("  %-6d %-10s %-26s %8.1f %8d %9.1f %9.1f %9.1f %5d of %4d" % (n, pol, rn, v["MovesMean"], v["MovesMax"],
                                                                       v["SecMean"], v["SecP95"], v["SecMax"],
                                                                       v["OverCount"], v["Layers"]))
Say("  A pile move is one U step of one pitch (%.2f s) whatever the depth: a deeper column costs only the masks above" %
    UStep)
Say("  the one wanted, so the mean grows with the library (136 s at 32, about 175 s at 44). Drawing a device's masks")
Say("  from only 32 of the 44 barely helps, since the idle masks start shuffled among the working ones; sinking them")
Say("  to the column bottoms once, when the library is loaded, is the cheap fix (not simulated).")
# D drop, magnets, loading
Say("  D drop: coupled, so the landing stays at 339.5 and the drop at 15.5 mm for every count (SI); D's pad carries up")
Say("    to %.1f N (v3 %.1f N). The 10.74 mm unguided fall above D's rim is unchanged." % (NC * I["CartN"], 40 * 0.31))
Say("  Mask magnets (#247): the pull acts between neighbours (0.57 N at today's pitch) and does not add up with height;")
Say("    the bottom mask carries %.1f N of stack on its three ears (v3 %.1f). The double-pick knife edge and the keeper"
    % ((NL - 1) * I["MaskN"], 31 * I["MaskN"]))
Say("    under the bottom mask are #247's, unchanged by v4.")
Say("  Loading from above, gantry parked (ASSUMED 8 s per mask by hand plus one U pitch; 15 s per cartridge swap, spent")
Say("    off D and fresh onto C, plus one I pitch): library %.1f min (v3 %.1f), full cartridge exchange %.1f min (v3 %.1f)."
    % (NL * (8 + UStep) / 60, 32 * (8 + UStep) / 60, NC * (15 + UStep) / 60, 40 * (15 + UStep) / 60))
Say()

# --------------------------------------------------------------------- 7. interface deltas
Say("7. Interface values the recommended v4 changes (proposals to the storage lead; SI names)")
libPadMin = I["S0"] - NL * P
cPadMin = I["CPick"] - NC * PC
cPadMax = I["CPick"] - PC
dPadMax = I["DLand"] - PC
cartK = cPadMin + dPadMax
dPadMin = cartK - cPadMax
Delta = [
    ("Counts LibMax", 32, NL),
    ("Counts CartMax", 40, NC),
    ("Travel LibPadMin", 179.726, round(libPadMin, 3)),
    ("Travel LibK (PA + PB)", 523.726, round(libPadMin + I["S0"], 3)),
    ("Travel U", 164.274, round(I["S0"] - libPadMin, 3)),
    ("Travel CPadMin", 159.52, round(cPadMin, 3)),
    ("Travel CartK (PC + PD)", 494.258, round(cartK, 3)),
    ("Travel DPadMin", 149.02, round(dPadMin, 3)),
    ("Travel I", 185.718, round(cPadMax - cPadMin, 3)),
    ("DriveMmPerMotorRev", 2.4, 30 * 2.0 / 50.0),
    ("StepsPerMm (1/8 step)", 666.667, round(1600 / (30 * 2.0 / 50.0), 3)),
    ("steps per bare mask", 3422.4, round(1600 / 1.2 * P, 1)),
    ("steps per cartridge", 3174.7, round(1600 / 1.2 * PC, 1)),
    ("U and I driver current", "1.0 A", "0.5 A"),
    ("payload zone A, B bottom", 179.726, round(libPadMin, 3)),
    ("payload zone C bottom", 159.52, round(cPadMin, 3)),
    ("payload zone D bottom", 149.02, round(dPadMin, 3)),
]
for k, a, b in Delta:
    Say("  %-28s %-10s -> %s" % (k, a, b))
Say("  Unchanged: column axes, faces (S0, CPick, DEject, DLandTop), transit 360, StorageCeiling 350, LowFloorTop 97,")
Say("  pins, beams, the slide band. Keep-in changes: the library carriages now sweep to z %.2f beside the spine, so the"
    % libRailBot)
Say("  U-motor floor band (y 162..170) and the library beam band (y 212..222) and beam A's drop (x 80..96) must leave")
Say("  x 52..154, y 160..222 below z 97; kept, they hold the library to %d. D's tube reaches down to z <= %.1f and C's"
    % (R["D1 lib, bands kept"]["N"], dPadMin - 6.0))
Say("  to <= %.1f (v3: both from 140). Library cage spiders move from z 125..130 to under %.1f." % (
    cPadMin - 6.0, libPadMin - I["LibPadDepth"] - 1.0))
Say()

J = dict(Inputs={k: (list(v.items()) if isinstance(v, dict) else v) for k, v in I.items()},
         V3=dict(LibTravel=V3LibTravel, LibMax=V3LibMax, CartTravel=V3CartTravel, CartMax=V3CartMax),
         Variants=R, Sensitivity=Sens, Scores=Scores, Totals=Tot, Loads=Loads,
         Sim={"%d|%s|%s" % k: v for k, v in Sim.items()},
         Interface=[(k, a, b) for k, a, b in Delta])
open(os.path.join(Here, "v4_calc.txt"), "w", encoding="utf-8").write("\n".join(Out) + "\n")
json.dump(J, open(os.path.join(Here, "v4_calc.json"), "w", encoding="utf-8"), indent=1, default=str)
print("\n".join(Out))
