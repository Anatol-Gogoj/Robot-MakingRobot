# Storage towers v4, layout D1: geometry of the study model (pure Python, no FreeCAD), shared by D1_model.py
# (FreeCAD solids, clash check, STEP) and D1_sketch.py (2D sheet).
# This is a study model, not the generator: positions come from tools/stowage_interface.py (SI) and the v3 working copy
# of tools/build_belt_elevator.py v20261128-D (BE); the D1 changes come from v4_calc.py. Every dimension here names
# its source in a comment or is ASSUMED. Frame as SI: x from the strip's left edge, y from the inner front wall,
# z above the table.

import math

P = 5.133573            # SI BarePitch
PC = 4.762              # SI CartPitch
S0, CPick, DLand = 344.0, 350.0, 339.5     # SI Faces
NL, NC = 44, 42         # v4_calc.py D1
LibPadLow = S0 - NL * P                    # 118.123
LibK = LibPadLow + S0                      # 462.123: pad A + pad B
CPadLow, CPadHigh = CPick - NC * PC, CPick - PC          # 149.996, 345.238
DPadHigh = DLand - PC                      # 334.738
CartK = CPadLow + DPadHigh                 # 484.734: pad C + pad D
DPadLow = CartK - CPadHigh                 # 139.496

Ax = dict(A=(67.5, 103.6875), B=(67.5, 283.6875), C=(196.0, 213.6875), D=(196.0, 93.6875))   # SI Axes

# ---- library tower (D1). Plan from BE LA; heights from v4_calc.py
L = dict(
    BaseT=6.35, BaseX=(46.0, 130.0), BaseY=(171.0, 211.0),          # BE LA BaseT; extended to x 130 for the
                                                                    # outboard bearing (ASSUMED)
    SpineX=(52.9, 91.0), SpineY=(181.475, 200.525), SpineWall=3.175,  # BE LA
    FinX=(48.14, 52.9), FinY=(161.5, 221.0),                         # BE LA FinT 4.76 on the -x face, FinY
    RailX=(76.0, 88.0), RailH=8.0, RailStopH=6.0,                    # BE LA RailX 82, RailW 12, RailH 8; stop ASSUMED
    HeadT=4.76, Ceiling=337.0,                                       # v4_calc.py: 4.76 head plate under 337
    HeadX=(46.0, 133.0), HeadY=(171.0, 210.0),                       # BE LA HeadNarrowY to 210 (B's label ear 211.2)
    LoopX=114.0, LoopY=191.0, BeltW=6.0, BeltT=1.38,                 # BE P LibShaftX, LA LoopY, P BeltW/BeltT
    DriveZ=40.0,                                                     # BE P ShaftZ (unchanged)
    IdlerZ=320.0,                                                    # v4_calc.py: 20T idler at axle 320
    BlockX=(68.5, 95.5), BlockH=13.0, BlockL=45.4, BlockPitch=46.4,  # BE LA (MGN12H, HIWIN p. 88); pitch v4
    PlateT=6.35, PlateX=(68.5, 100.0),                               # BE LA PlateT; x ASSUMED (clear of the stage)
    BlockDrop=58.84, TabDrop=49.3, TabH=24.0,                        # v4 offsets below the pad top (this model)
    ArmX=(70.5, 76.85), ArmD=30.0, ArmReach=40.0,                    # BE LA
    PadRing=(47.0, 58.0, 3.18), PadDisc=(30.0, 58.0, 6.35),          # BE LA
    HousingX=(77.0, 173.0), HousingY=(118.0, 160.0), HousingZ=(0.0, 95.0),   # BE P Hu, Hv, Hz about (114, 136)
    MotorX=(173.0, 194.5), MotorY=(117.85, 160.15), MotorZ=(51.85, 94.15),   # 17HS08 42.3 x 21.5 on the worm axis z 73
    BearingX=(104.0, 124.0), BearingY=(199.0, 207.0), BearingZ=(6.35, 54.0), # outboard 608 block, ASSUMED
    CheekX=(104.0, 124.0), CheekT=4.0, CheekZ0=309.0,                # ASSUMED, 6061
    CageRodR=62.5, CageRodD=6.0, CageRodT=7.75,                      # BE P (L-E)
    SpiderR=(45.0, 65.5), SpiderZ=(97.0, 102.0), SpiderGapDeg=25.0,  # v4: over the worm stages (SI LowFloorTop 97)
    TopRingR=(60.0, 66.0), TopRingZ=(332.5, 337.0), TopRingHalfDeg=20.0,     # SI LibraryCageTopRing, three segments
)


def PitchR(teeth):
    return teeth * 2.0 / (2 * math.pi)


Pul = {30: dict(R=PitchR(30), Tip=9.3, Flange=12.5, W=11.0, FT=1.5),   # 30T: tip and flange ASSUMED (v4_calc.py)
       20: dict(R=PitchR(20), Tip=6.112, Flange=9.0, W=7.0, FT=0.75)}  # BE PC IdToothR, IdFlangeR, IdToothW, IdFlangeT

# ---- cartridge tower (D1). Plan from BE PC; heights from v4_calc.py
C = dict(
    BeltX=243.0,                                                     # BE PC BeltX
    SpineX=(234.45, 253.5), SpineY=(144.16, 163.21), SpineWall=3.048, SpineTop=326.5,   # BE PC
    LowerX=(235.75, 253.5), LowerZ1=96.0,                            # BE PC SaddleX0, SaddleZ1: solid lower part
    PostX=(235.8, 248.5), PostY=((110.83, 129.88), (177.5, 196.55)), # BE PC BasePostX, BasePostY
    BarX=(235.75, 253.5), BarZ=(53.5, 59.85),                        # v4_calc.py: base bar 9 mm lower
    RailX=(241.5, 248.5), RailH=4.8,                                 # BE PC RailX 245, RailWR 7, RailHR 4.8
    BlockX=(236.5, 253.5), BlockH=8.0, BlockL=30.8, BlockGap=1.0,    # BE PC (MGN7H)
    PlateT=4.76, PlateH=62.6,                                        # BE PC
    DropC=54.4, DropD=43.9,                                          # v4: carriage centre below the pad top
    WebT=9.525, WebFar=-48.0, WebHousingGap=1.5,                     # BE PC WebT, WebFar; BE CartGeom: the web's
                                                                     # inner part ends 1.5 over the housing at the
                                                                     # column's lowest pad (Din = p0 - 96.5)
    PadR=54.0, PadT=4.76,                                            # BE PC
    TopIdlerZ=336.5, TopIdlerY=(140.95, 166.42),                     # BE PC
    HeadX=(247.75, 253.5), HeadY=(135.0, 172.5), HeadZ1=341.0,       # BE PC
    DriveZ=40.0, DriveY=144.15, BotIdlerY=166.42,                    # v4: 30T drive + 20T idler, runs at 134.6/172.8
    HousingX=(195.0, 235.5), HousingY=(107.15, 201.45), HousingZ=(0.0, 95.0),   # BE PC (Hu -37..57.3), wheel at y 144.15
    MotorX=(196.85, 239.15), MotorY=(201.45, 222.95), MotorZ=(51.85, 94.15),
    TubeBore=112.0, TubeWall=2.0, SlotW=24.0, TubeZ0=dict(C=140.0, D=133.5),    # BE P; v4 D tube lower
    TubeTop=dict(C=CPick - PC - 1.0, D=DLand),                       # SI CRim 344.238, DLandTop
)

Tie = dict(X=(138.0, 234.45), Y=(152.69, 154.69), Z=(300.0, 337.0), ArmX=(120.0, 138.0), ArmY=(150.0, 171.0))   # BE ST

Strip = dict(W=266.7, D=458.79, BoxX0=258.525, BoxTop=282.575)      # SI Frame
Bands = [("UMotorBandProposed", (32.0, 189.0, 100.0, 117.0, 0.0, 30.0))]   # v4_calc.py proposal

Tol = dict(blue="#4477AA", cyan="#66CCEE", green="#228833", yellow="#CCBB44", red="#EE6677", purple="#AA3377",
           grey="#BBBBBB", dark="#333333")


def Part(name, group, prims, color, alpha=0.0, mover=None, cuts=(), kind="part"):
    return dict(Name=name, Group=group, Prims=list(prims), Cuts=list(cuts), Color=color, Alpha=alpha, Mover=mover,
                Kind=kind)


def Box(x0, x1, y0, y1, z0, z1):
    return ("box", x0, x1, y0, y1, z0, z1)


def Cyl(axis, c1, c2, r, a0, a1, rin=0.0):
    """Cylinder along axis ('x', 'y' or 'z'); (c1, c2) are the other two coordinates in xyz order."""
    return ("cyl", axis, c1, c2, r, a0, a1, rin)


def Arc(cx, cy, rin, rout, z0, z1, deg0, deg1):
    return ("arc", cx, cy, rin, rout, z0, z1, deg0, deg1)


def OBox(cx, cy, deg, s0, s1, w, z0, z1):
    """Plan box along direction deg from (cx, cy), from s0 to s1, width w, z0..z1."""
    return ("obox", cx, cy, deg, s0, s1, w, z0, z1)


def Half(axis, c1, c2, rin, rout, a0, a1, side):
    """Half annulus (belt wrap) about an axis along x or y; side 'up' or 'down' in z."""
    return ("half", axis, c1, c2, rin, rout, a0, a1, side)


def HollowBox(x0, x1, y0, y1, z0, z1, w):
    return ("hollow", x0, x1, y0, y1, z0, z1, w)


def LibState(padA):
    return dict(A=padA, B=LibK - padA)


def CartState(padC):
    return dict(C=padC, D=CartK - padC)


def Library(pads, counts):
    out = []
    zt = L["HeadZ"] = L["Ceiling"] - 0.15
    head0 = zt - L["HeadT"]                                    # 332.09
    rail0 = L["BaseT"] + L["RailStopH"]
    out.append(Part("LibBasePlate", "LibTower", [Box(*L["BaseX"], *L["BaseY"], 0, L["BaseT"])], Tol["blue"]))
    out.append(Part("LibSpine", "LibTower", [HollowBox(*L["SpineX"], *L["SpineY"], L["BaseT"], head0, L["SpineWall"])],
                    Tol["blue"]))
    out.append(Part("LibFin", "LibTower", [Box(*L["FinX"], *L["FinY"], L["BaseT"], head0)], Tol["blue"]))
    s0, s1 = L["SpineY"]
    for k, (y0, y1) in (("A", (s0 - L["RailH"], s0)), ("B", (s1, s1 + L["RailH"]))):
        out.append(Part("LibRail" + k, "LibTower", [Box(*L["RailX"], y0, y1, rail0, head0)], Tol["cyan"]))
        out.append(Part("LibRailStop" + k, "LibTower", [Box(*L["RailX"], y0, y1, L["BaseT"], rail0)], Tol["purple"]))
    out.append(Part("LibHeadPlate", "LibTower", [Box(*L["HeadX"], *L["HeadY"], head0, zt)], Tol["blue"]))
    ly, lx = L["LoopY"], L["LoopX"]
    i20, d30 = Pul[20], Pul[30]
    cw = i20["W"] / 2 + i20["FT"] + 1.0
    for k, (y0, y1) in (("1", (ly - cw - L["CheekT"], ly - cw)), ("2", (ly + cw, ly + cw + L["CheekT"]))):
        out.append(Part("LibIdlerCheek" + k, "LibTower", [Box(*L["CheekX"], y0, y1, L["CheekZ0"], head0)], Tol["blue"]))
    out.append(Part("LibIdler20T", "LoopLib", Pulley("y", lx, ly, L["IdlerZ"], i20), Tol["grey"]))
    out.append(Part("LibIdlerAxle", "LoopLib", [Cyl("y", lx, L["IdlerZ"], 2.5, ly - cw - L["CheekT"],
                                                    ly + cw + L["CheekT"])], Tol["purple"]))
    out.append(Part("LibDrive30T", "LoopLib", Pulley("y", lx, ly, L["DriveZ"], d30) +
                    [Cyl("y", lx, L["DriveZ"], 8.0, ly - d30["W"] / 2 - d30["FT"] - 8.0, ly - d30["W"] / 2 - d30["FT"])],
                    Tol["grey"]))
    out.append(Part("LibShaft", "WormStageLib", [Cyl("y", lx, L["DriveZ"], 4.0, 117.0, L["BearingY"][1])],
                    Tol["purple"]))
    out.append(Part("LibOutboardBearing", "WormStageLib", [Box(*L["BearingX"], *L["BearingY"], *L["BearingZ"])],
                    Tol["blue"], cuts=[Cyl("y", lx, L["DriveZ"], 4.0, 100.0, 300.0)]))
    out.append(Part("LibWormHousing", "WormStageLib", [Box(*L["HousingX"], *L["HousingY"], *L["HousingZ"])],
                    Tol["yellow"], cuts=[Cyl("y", lx, L["DriveZ"], 4.0, 100.0, 300.0)]))
    out.append(Part("LibMotor", "WormStageLib", [Box(*L["MotorX"], *L["MotorY"], *L["MotorZ"])], Tol["dark"]))
    out += Belt("y", lx, ly, L["DriveZ"], L["IdlerZ"], d30["R"], i20["R"], "LibBelt", "LoopLib")
    # cages (reference)
    for k in "AB":
        cx, cy = Ax[k]
        armDeg = 84.5 if k == "A" else 275.5
        rods = []
        for e in (0.0, 120.0, 240.0):
            for sgn in (-1, 1):
                a = math.radians(e) + sgn * math.asin(L["CageRodT"] / L["CageRodR"])
                rods.append(Cyl("z", cx + L["CageRodR"] * math.cos(a), cy + L["CageRodR"] * math.sin(a),
                                L["CageRodD"] / 2, L["SpiderZ"][1], L["TopRingZ"][1]))
        out.append(Part("CageRods" + k, "Ref" + k, rods, Tol["grey"], 60, kind="ref"))
        out.append(Part("CageSpider" + k, "Ref" + k, [Arc(cx, cy, *L["SpiderR"], *L["SpiderZ"],
                                                          armDeg + L["SpiderGapDeg"], armDeg + 360 - L["SpiderGapDeg"])],
                        Tol["grey"], 60, kind="ref"))
        segs = [Arc(cx, cy, *L["TopRingR"], *L["TopRingZ"], e - L["TopRingHalfDeg"], e + L["TopRingHalfDeg"])
                for e in (0.0, 120.0, 240.0)]
        out.append(Part("CageTopRing" + k, "Ref" + k, segs, Tol["grey"], 60, kind="ref"))
    # moving: carriages and pads
    for k in "AB":
        z = pads[k]
        cx, cy = Ax[k]
        sgn = -1 if k == "A" else 1
        face = s0 if k == "A" else s1
        bY = (face - L["BlockH"], face) if k == "A" else (face, face + L["BlockH"])
        pY = (bY[0] - L["PlateT"], bY[0]) if k == "A" else (bY[1], bY[1] + L["PlateT"])
        c = z - L["BlockDrop"]
        half = L["BlockPitch"] / 2
        blocks = [Box(*L["BlockX"], *bY, c + d - L["BlockL"] / 2, c + d + L["BlockL"] / 2) for d in (-half, half)]
        out.append(Part("LibBlocks" + k, "Moving" + k, blocks, Tol["cyan"], mover=k))
        span = half + L["BlockL"] / 2
        out.append(Part("LibPlate" + k, "Moving" + k, [Box(*L["PlateX"], *pY, c - span, c + span)],
                        Tol["purple"] if k == "A" else Tol["blue"], mover=k))
        tz = z - L["TabDrop"]
        runX = (lx - (d30["R"] + i20["R"]) / 2) if k == "A" else (lx + (d30["R"] + i20["R"]) / 2)
        tx = (runX - 4.0, runX + 4.5) if k == "A" else (runX - 4.5, runX + 4.0)
        tab = [Box(L["PlateX"][1], tx[1], *pY, tz - L["TabH"] / 2, tz + L["TabH"] / 2),
               Box(*tx, min(pY[1], ly + 4.0) if k == "A" else ly - 4.0, ly + 4.0 if k == "A" else pY[0],
                   tz - L["TabH"] / 2, tz + L["TabH"] / 2)]
        out.append(Part("LibTab" + k, "Moving" + k, tab, Tol["purple"] if k == "A" else Tol["blue"], mover=k))
        armY = (cy - L["ArmReach"], pY[0]) if k == "A" else (pY[1], cy + L["ArmReach"])
        out.append(Part("LibArm" + k, "Moving" + k, [Box(*L["ArmX"], *armY, z - L["PadDisc"][2] - L["PadRing"][2]
                                                        - L["ArmD"], z - L["PadDisc"][2] - L["PadRing"][2])],
                        Tol["purple"] if k == "A" else Tol["blue"], mover=k))
        out.append(Part("LibPad" + k, "Moving" + k,
                        [Cyl("z", cx, cy, L["PadRing"][1], z - L["PadRing"][2], z, L["PadRing"][0]),
                         Cyl("z", cx, cy, L["PadDisc"][1], z - L["PadRing"][2] - L["PadDisc"][2], z - L["PadRing"][2],
                             L["PadDisc"][0])], Tol["green"], mover=k))
        n = counts[k]
        if n:
            out.append(Part("Masks" + k, "Stack" + k, MaskStack(cx, cy, z, z + n * P), Tol["cyan"], 55, mover=k,
                            kind="stack"))
    return out


def MaskStack(cx, cy, z0, z1):
    """A pile of lobe hold masks: frame r 56, three ball-lobe ears to r 66.5 (about 9 wide, ASSUMED) at 0/120/240 deg and
    the label ear at its 270 deg seating, r 51.7..72.5, 14.5 wide (SI Item)."""
    return ([Cyl("z", cx, cy, 56.0, z0, z1)] + [OBox(cx, cy, e, 50.0, 66.5, 9.0, z0, z1) for e in (0.0, 120.0, 240.0)] +
            [OBox(cx, cy, 270.0, 51.7, 72.5, 14.5, z0, z1)])


def Pulley(axis, a, b, c, p):
    """Toothed body and two flanges; axis 'y' (a = x, b = belt plane y, c = z) or 'x' (a = belt plane x, b = y, c = z)."""
    w, ft = p["W"] / 2, p["FT"]
    if axis == "y":
        return [Cyl("y", a, c, p["Tip"], b - w, b + w), Cyl("y", a, c, p["Flange"], b - w - ft, b - w),
                Cyl("y", a, c, p["Flange"], b + w, b + w + ft)]
    return [Cyl("x", b, c, p["Tip"], a - w, a + w), Cyl("x", b, c, p["Flange"], a - w - ft, a - w),
            Cyl("x", b, c, p["Flange"], a + w, a + w + ft)]


def Belt(axis, a, b, z0, z1, r0, r1, name, group):
    """A loop between a bottom pulley (pitch r0, axle z0) and a top one (r1, z1), drawn as two straight runs at the
    mean run line (the 0.65 deg tilt of a 30T/20T loop is not drawn) and two half wraps."""
    t, w = L["BeltT"], L["BeltW"]
    rm = (r0 + r1) / 2
    if axis == "y":
        runs = [Box(a - rm - t / 2, a - rm + t / 2, b - w / 2, b + w / 2, z0, z1),
                Box(a + rm - t / 2, a + rm + t / 2, b - w / 2, b + w / 2, z0, z1)]
        wraps = [Half("y", a, z0, r0 - t / 2, r0 + t / 2, b - w / 2, b + w / 2, "down"),
                 Half("y", a, z1, r1 - t / 2, r1 + t / 2, b - w / 2, b + w / 2, "up")]
    else:
        runs = [Box(a - w / 2, a + w / 2, b - rm - t / 2, b - rm + t / 2, z0, z1),
                Box(a - w / 2, a + w / 2, b + rm - t / 2, b + rm + t / 2, z0, z1)]
        wraps = [Half("x", b, z0, r0 - t / 2, r0 + t / 2, a - w / 2, a + w / 2, "down"),
                 Half("x", b, z1, r1 - t / 2, r1 + t / 2, a - w / 2, a + w / 2, "up")]
    return [Part(name, group, runs + wraps, Tol["red"], kind="belt")]


def Cartridge(pads, counts):
    out = []
    bx = C["BeltX"]
    out.append(Part("CartPosts", "CartTower", [Box(*C["PostX"], y0, y1, 0, C["BarZ"][0]) for y0, y1 in C["PostY"]],
                    Tol["purple"]))
    runD, runC = C["DriveY"] - Pul[30]["R"], C["BotIdlerY"] + Pul[20]["R"]
    slots = [Box(bx - 5.0, bx + 5.0, y - 2.2, y + 2.2, C["BarZ"][0] - 1, C["BarZ"][1] + 1) for y in (runD, runC)]
    out.append(Part("CartBaseBar", "CartTower", [Box(*C["BarX"], C["PostY"][0][0], C["PostY"][1][1], *C["BarZ"])],
                    Tol["purple"], cuts=slots))
    out.append(Part("CartSpineLower", "CartTower", [Box(*C["LowerX"], *C["SpineY"], C["BarZ"][1], C["LowerZ1"])],
                    Tol["purple"]))
    out.append(Part("CartSpine", "CartTower", [HollowBox(*C["SpineX"], *C["SpineY"], C["LowerZ1"], C["SpineTop"],
                                                         C["SpineWall"])], Tol["purple"]))
    y0, y1 = C["SpineY"]
    rail0 = C["BarZ"][1] + 2.0
    for k, (a, b) in (("D", (y0 - C["RailH"], y0)), ("C", (y1, y1 + C["RailH"]))):
        out.append(Part("CartRail" + k, "CartTower", [Box(*C["RailX"], a, b, rail0, C["SpineTop"])], Tol["cyan"]))
    out.append(Part("CartIdlerHead", "CartTower", [Box(*C["HeadX"], *C["HeadY"], C["SpineTop"], C["HeadZ1"])],
                    Tol["blue"]))
    for i, y in enumerate(C["TopIdlerY"]):
        out.append(Part("CartTopIdler%d" % (i + 1), "LoopCart", Pulley("x", bx, y, C["TopIdlerZ"], Pul[20]) +
                        [Cyl("x", y, C["TopIdlerZ"], 2.5, 236.0, C["HeadX"][1])], Tol["grey"]))
    out.append(Part("CartDrive30T", "LoopCart", Pulley("x", bx, C["DriveY"], C["DriveZ"], Pul[30]) +
                    [Cyl("x", C["DriveY"], C["DriveZ"], 8.0, bx + Pul[30]["W"] / 2 + Pul[30]["FT"], 253.5)],
                    Tol["grey"]))
    out.append(Part("CartBotIdler20T", "LoopCart", Pulley("x", bx, C["BotIdlerY"], C["DriveZ"], Pul[20]) +
                    [Cyl("x", C["BotIdlerY"], C["DriveZ"], 2.5, 236.0, 253.5)], Tol["grey"]))
    out.append(Part("CartShaft", "WormStageCart", [Cyl("x", C["DriveY"], C["DriveZ"], 4.0, 195.75, 236.0)],
                    Tol["purple"]))
    out.append(Part("CartWormHousing", "WormStageCart", [Box(*C["HousingX"], *C["HousingY"], *C["HousingZ"])],
                    Tol["yellow"], cuts=[Cyl("x", C["DriveY"], C["DriveZ"], 4.0, 190.0, 240.0)]))
    out.append(Part("CartMotor", "WormStageCart", [Box(*C["MotorX"], *C["MotorY"], *C["MotorZ"])], Tol["dark"]))
    # belt: runs from the bottom pulleys (30T drive on D's side, 20T idler on C's side) to the top idlers, both runs
    # vertical (30T pitch line at 134.60, top idler's at 134.58); the bottom path between them is drawn as a strand
    t, w = L["BeltT"], L["BeltW"]
    belt = [Box(bx - w / 2, bx + w / 2, runD - t / 2, runD + t / 2, C["DriveZ"], C["TopIdlerZ"]),
            Box(bx - w / 2, bx + w / 2, runC - t / 2, runC + t / 2, C["DriveZ"], C["TopIdlerZ"]),
            Box(bx - w / 2, bx + w / 2, C["TopIdlerY"][0], C["TopIdlerY"][1], C["TopIdlerZ"] + Pul[20]["R"] - t / 2,
                C["TopIdlerZ"] + Pul[20]["R"] + t / 2),
            Box(bx - w / 2, bx + w / 2, C["DriveY"], C["BotIdlerY"], C["DriveZ"] - Pul[20]["R"] - t / 2,
                C["DriveZ"] - Pul[20]["R"] + t / 2)]
    out.append(Part("CartBelt", "LoopCart", belt, Tol["red"], kind="belt"))
    # tubes (reference)
    for k in "CD":
        cx, cy = Ax[k]
        deg = WebDeg(k)
        out.append(Part("Tube" + k, "Ref" + k, [Cyl("z", cx, cy, C["TubeBore"] / 2 + C["TubeWall"], C["TubeZ0"][k],
                                                     C["TubeTop"][k], C["TubeBore"] / 2)], Tol["grey"], 60,
                        cuts=[OBox(cx, cy, deg, 40.0, 70.0, C["SlotW"], 0.0, 400.0)], kind="ref"))
    # moving
    for k in "CD":
        z = pads[k]
        cx, cy = Ax[k]
        c = z - (C["DropC"] if k == "C" else C["DropD"])
        bY = (y1, y1 + C["BlockH"]) if k == "C" else (y0 - C["BlockH"], y0)
        pY = (bY[1], bY[1] + C["PlateT"]) if k == "C" else (bY[0] - C["PlateT"], bY[0])
        h = C["BlockL"] + C["BlockGap"] / 2
        out.append(Part("CartBlocks" + k, "Moving" + k,
                        [Box(*C["BlockX"], *bY, c - h, c - C["BlockGap"] / 2), Box(*C["BlockX"], *bY, c + C["BlockGap"] / 2,
                                                                                  c + h)], Tol["cyan"], mover=k))
        run = runC if k == "C" else runD
        out.append(Part("CartPlate" + k, "Moving" + k, [Box(*C["BlockX"], *pY, c - C["PlateH"] / 2, c + C["PlateH"] / 2)],
                        Tol["blue"], mover=k,
                        cuts=[Box(bx - w / 2 - 0.5, bx + w / 2 + 0.5, run - t / 2 - 0.2, run + t / 2 + 0.2, 0, 400)]))
        drop = C["DropC"] if k == "C" else C["DropD"]
        out.append(Part("CartWeb" + k, "Moving" + k, WebPrims(k, z, drop), Tol["blue"], mover=k))
        out.append(Part("CartPad" + k, "Moving" + k, [Cyl("z", cx, cy, C["PadR"], z - C["PadT"], z)], Tol["green"],
                        mover=k))
        n = counts[k]
        if n:
            out.append(Part("Cartridges" + k, "Stack" + k, [Cyl("z", cx, cy, 54.5, z, z + n * PC)], Tol["green"], 55,
                            mover=k, kind="stack"))
    return out


def WebProfile(k):
    """BE CartGeom: the web's s stations (mm along it from the column axis) and its inner depth Din from the pad top."""
    cx, cy = Ax[k]
    th = math.radians(WebDeg(k))
    c, sn, h = math.cos(th), abs(math.sin(th)), C["WebT"] / 2
    blockTop = C["SpineY"][1] + C["BlockH"] if k == "C" else C["SpineY"][0] - C["BlockH"]
    sT = (238.75 - 1.0 - h * sn - cx) / c                      # 1 mm short of the top idlers' -x face (x 238.75)
    sH = (C["HousingX"][1] + 1.5 + h * sn - cx) / c            # 1.5 past the worm housing's +x face
    sEnd = (abs(blockTop - cy) - h * math.cos(th)) / sn         # up to the block's outer face
    p0 = CPadLow if k == "C" else DPadLow
    din = p0 - (C["HousingZ"][1] + C["WebHousingGap"])
    return dict(sT=sT, sH=sH, sEnd=sEnd, Din=din)


def WebPrims(k, z, drop):
    cx, cy = Ax[k]
    w, deg, t = WebProfile(k), WebDeg(k), C["WebT"]
    top2, bot2 = z - drop + C["PlateH"] / 2, z - drop - C["PlateH"] / 2
    return [OBox(cx, cy, deg, C["WebFar"], w["sT"], t, z - w["Din"], z - C["PadT"]),     # inner part, under the pad
            OBox(cx, cy, deg, w["sT"], w["sH"], t, z - w["Din"], top2),                 # neck, past the idlers
            OBox(cx, cy, deg, w["sH"], w["sEnd"], t, bot2, top2)]                       # root, on the plate


def WebDeg(k):
    """Plan direction from the column axis to the web's root on its carriage plate (BE: webs at -39.3 / +39.3 deg)."""
    cx, cy = Ax[k]
    py = C["SpineY"][1] + C["BlockH"] + C["PlateT"] / 2 if k == "C" else C["SpineY"][0] - C["BlockH"] - C["PlateT"] / 2
    return math.degrees(math.atan2(py - cy, 245.0 - cx))


def Others():
    out = [Part("StorageTie", "StorageTie", [Box(*Tie["X"], *Tie["Y"], *Tie["Z"]),
                                              Box(*Tie["ArmX"], *Tie["ArmY"], L["Ceiling"] - 0.15 - L["HeadT"],
                                                  L["Ceiling"] - 0.15)], Tol["purple"])]
    for name, b in Bands:
        out.append(Part(name, "Routes", [Box(*b)], Tol["red"], 70, kind="ref"))
    out.append(Part("ControlBoxRef", "Refs", [Box(Strip["BoxX0"], Strip["W"], 0, Strip["D"], 0, Strip["BoxTop"])],
                    Tol["grey"], 80, kind="ref"))
    return out


def Model(libPadA=LibPadLow, cartPadC=CPadLow, libCounts=None, cartCounts=None):
    """Parts at one state. Default: A full (44 masks, B empty), C full (42 cartridges, D empty)."""
    lp, cp = LibState(libPadA), CartState(cartPadC)
    if libCounts is None:
        nA = int(round((S0 - lp["A"]) / P))
        libCounts = dict(A=nA, B=NL - nA)
    if cartCounts is None:
        nCc = int(round((CPick - cp["C"]) / PC))
        cartCounts = dict(C=nCc, D=NC - nCc)
    return Library(lp, libCounts) + Cartridge(cp, cartCounts) + Others()
