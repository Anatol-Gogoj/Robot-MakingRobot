# The X1 forklift storage tower: every number of the approved concept (issue 534, ADR-0040). CONCEPT: nothing here is
# built, ordered or released for cutting. The detailed design follows in its own PR.
#
# Plain Python, no FreeCAD. tools/build_x1_tower.py builds the model and the checks from it, and
# tools/check_x1_tower_motion.py and tools/x1_tower_stiffness.py read it. docs/storage/X1_TOWER.md is the concept in
# prose. The belt towers (tools/stowage_interface.py, tools/build_belt_elevator.py) are the fallback and share nothing
# with this file.
#
# Frame: X = machine X; y from the front lower member's inner face toward the rear, so the front is -y; z = height
# above the bench. Mask frame: z 0 = the stencil's bottom face, the label ear at -y (the front), the mask's axis at
# x 0, y 0. Units mm.
#
# Tags: CAD = read from another file of this repo; MEAS = measured on the machine; VENDOR = a vendor's published figure;
# CHOSEN = this concept's choice; ASSUMED = not measured yet; ESTIMATE = calculated from assumed inputs.

import math

Version = "v20261211-A"
IN = 25.4

# ---- what the tower stands in. Boxes are (x0, x1, y0, y1, z0, z1)
Strip = dict(X0=256.99, X1=513.51, Y0=1.0, Y1=457.79)      # MEAS/CAD: usable strip between the spin coater and the box
Members = dict(                                            # CAD: tools/enclosure_interface.py Frame, 2026-12-03 tape
    FrontLower=(-101.6, 893.76, -20.0, 0.0, 0.0, 20.0),
    FrontMiddle=(-101.6, 893.76, -20.0, 0.0, 335.0, 355.0),
    BackLower=(-101.6, 893.76, 458.79, 478.79, 0.0, 20.0),
    BackCenter=(-101.6, 893.76, 458.79, 478.79, 342.0, 362.0))
MemberDrawX = (230.0, 540.0)                               # the stretch of the members the model draws
LidSlab = (256.0, 420.0, 269.0, 458.79, 295.25, 338.11)    # MEAS: the parked spin coater lid, as built
                                                           # (enclosure_interface.py LidStowed, LidD, LidStackT)
SpinCoater = dict(X=114.3, Y=270.7, R=126.0, Top=276.2)    # ASSUMED place (the enclosure interface's envelope)
Press = dict(                                              # the head pressing a mask on the chuck
    X=116.0, Y=251.0,                                      # CHOSEN: the chuck's planned axis
    ChuckTop=227.7,                                        # read from a 3D scan of the machine, not measured
    MaskBelowPad=1.662,                                    # CAD: a held mask's bottom hangs this far under the press pad
    MaskR=80.75,                                           # the tabbed mask's farthest corner, 78.75, with 2 of margin
    Reach=67.5, MostReach=120.0)                           # owner, 2026-12-11: stamp a 210 mm substrate, so sites go this far
                                                           # off the axis; no direction is followed past MostReach
SyringeRight = 160.0                                       # the syringe block's right side
ArmedTransitZ = 367.14                                     # an armed mask in transit hangs to 369.14; less 2

# ---- the tower's own base frame, 2020 extrusion on the bench between the gantry's lower members
Base = dict(
    RailL=(260.0, 280.0, 2.0, 456.79, 0.0, 20.0), RailR=(488.0, 508.0, 2.0, 456.79, 0.0, 20.0),
    CrossFront=(280.0, 488.0, 2.0, 22.0, 0.0, 20.0), CrossMid=(280.0, 488.0, 140.0, 160.0, 0.0, 20.0),
    CrossPlate=(280.0, 488.0, 225.0, 245.0, 0.0, 20.0), CrossRear=(280.0, 488.0, 380.0, 400.0, 0.0, 20.0))

# ---- fresh stack F and spent stack S: reference only, each on its own lead screw lift (not modelled here)
Lifts = dict(
    Axis=dict(F=(451.0, 96.0), S=(453.0, 216.0)),
    Count=41, CartR=54.5,                                  # CAD: the cartridge's plate, build_filter_cartridge.py PlateOD
    SeatTop=134.3, RodPitchR=58.0, RodR=3.0, RodZ=(134.0, 337.0),
    RodAngles=dict(F=(90, 210, 330), S=(40, 160, 280)),
    Collar=dict(R=(54.7, 57.7), Z=(331.0, 337.0), Opening=(160.0, 200.0)),    # F's collar, open toward cassette B
    WestX=395.3, LegBossX=395.8,                           # the lifts' own parts stay right of these
    FPickFace=342.0, SReleaseFace=346.0, SStackTop=339.0, FStackTop=334.0)

# ---- Gripper-B over the presented mask: (name, radius, from, offset, to, offset); P = the press pad's bottom,
# R = the ring face, RingOverPad above P when a mask is seated. CAD: tools/build_head_interface.py EnvB. HeadMargin grows
# every radius
HeadTiers = (("FootR", 40.0, "P", 0.0, "R", 0.0), ("BallPairs", 60.5, "R", -1.5, "R", 0.0),
             ("Ring", 74.2, "R", 0.0, "R", 21.9), ("Body", 87.7, "P", 25.7, "P", 67.2),
             ("Camera", 87.7, "P", 67.2, "P", 117.2), ("ZSlide", 50.0, "P", 117.2, "P", 169.2))
HeadMargin = 2.0
RingOverPad = 3.8
RingPickR = 76.2                                           # the ring and legs with 2 of margin

# ---- the concept's own numbers
X1 = dict(
    BuildX=320.0,          # the axis the handed parts are drawn on before the mirror (Handed() in x1_tower_model.py)
    MaskX=330.78,          # mask axis: puts the long tabs' outer edge at X 257.18, 0.19 inside the strip
    CassetteY=74.5, RackY=341.0, PassY=205.6,              # mask axes: cassette B, rack A, the deck (and the head)
    PresentZ=343.05,       # mask bottom when the deck presents it to the head
    # mask change: one print, four tabs standing on the bed
    TabBottom=0.0,
    TabY=(6.0, 28.0), TabYLobe=13.0,                       # |y| of the tabs; on the lobe side they start at 13, beside
                                                           # the head ring's lead-in fingers
    TabXPlain=-62.70, TabXLobe=73.6, TabRin=51.3,          # outer edges before the mirror; clear of the frame's bore
    EarTopAtEdge=4.884,                                    # CAD: lobe ear height at its outer edge
    # fork blade, 304 stainless .060 in, one per side
    BladeT=1.524, BladeXPlain=-58.0, BladeXLobe=68.5, BladeH=3.13, BladeY=(-71.5, 61.4),
    LedgeW=0.635, LedgeH=0.635,                            # .025 in stainless wire bonded along the blade's foot
    ToothY=(-66.0, 56.0), ToothPitch=5.0, ToothDepth=1.2, ToothGap=(2.65, 1.8),      # T5 rack cut into the blade's foot
    NubY=(-20.0, 9.6, 20.0, 49.6), NubH=1.0, NubStraight=0.8, NubTop=2.2, NubBase=2.6,
    SeatPitch=29.6,                                        # the rack A seat sits this far behind the cassette B seat
    SnapY=(-58.5, -3.5, 31.5), SnapW=1.0, SnapRecess=(2.8, 0.4),    # tabs that hold a blade in its laser cut carrier
    # hole and slot in the lobe side tabs
    Fit=0.15, HoleY=-20.0, SlotY=20.0, SlotHalfY=2.3, HoleChamfer=0.5,
    # rack combs, 304 stainless .060 in
    CombT=1.524, CombXPlain=-61.0, CombXLobe=71.5, CombToothH=3.5, PinY=24.0, PinH=0.4, PinTop=1.0, PinBase=1.8,
    NotchHalfY=1.3, NotchPlayX=0.3, CombMargin=8.0,
    FirstSlotZ=88.0,
    CassetteSpineY=(2.0, 30.0), CassetteToothTip=103.0, RackSpineY=(380.0, 404.0), RackToothTip=312.5,
    # deck stations
    PinionY=(120.0, 190.0, 255.0), PinionR=11.94, StationY=(110.0, 130.0, 244.0, 262.0), ShoeTop=1.13,
    DeckY=(104.5, 267.0), DeckLimitX=393.5, RibH=15.0, RibT=3.175,
    # elevator: Tr8x2 lead screw, MGN12H on a 1515 post
    ScrewAxis=(399.6, 184.0), ScrewZ=(55.0, 335.0), CouplingR=12.5, CouplingZ=(25.0, 55.0),
    BlockX=(395.6, 408.6), RailX=(408.6, 416.6), PostX=(416.6, 431.6), BlockY=(138.0, 165.0), RailY=(145.5, 157.5),
    PostY=(144.0, 159.0), PostTop=337.0, RailZ=(32.0, 337.0), BlockRelZ=(-49.7, -4.3),
    # far side guide: an 8 mm smooth rod and one LM8LUU ball bushing (15 x 45) on the deck's far edge
    RodAxis=(251.18, 151.5), RodR=4.0, RodFootZ=8.0, BushingR=7.5, BushingRelZ=(-58.0, -13.0),
    # the rod's top tie: 304 stainless .250 in on the front middle member's top face, at whose height the rod ends; one M5
    # down into the rod's tapped end, so the tie comes off with the rod standing
    TieT=6.35, TieArmX=(240.98, 255.18), TieFootX1=320.0, TieY=(-19.0, -1.0), TieEyeR=8.0, TieHoleR=2.75,
)

# ---- tolerances. Chains add linearly. PayNominal and PayWorst: a mask keeps 2.0 to everything by the drawing and 1.0
# with every tolerance against it; an engagement keeps ApproachMin beyond its chain
PayNominal, PayWorst, ApproachMin = 2.0, 1.0, 0.10
TolCases = dict(
    Assumed=dict(Laser=0.13, Mask=0.20, Deck=0.20, Fork=0.20, Cassette=0.20),    # ASSUMED; the laser's +-0.005 in is
                                                                                 # SendCutSend's figure for 304
    Measured=dict(Laser=0.13, Mask=0.10, Deck=0.05, Fork=0.10, Cassette=0.10))   # targets to measure, not results
ActiveCase = "Assumed"


def Need(chain):
    """Nominal gap a mask needs against a part whose tolerance chain is given."""
    return max(PayNominal, PayWorst + chain)


def Chains(case):
    """Worst tolerance chain of each kind of gap, over both racks (cassette B rides a lift-out cassette, rack A does
    not)."""
    t = TolCases[case]
    blade = comb = 2 * t["Laser"]
    rest, carried = t["Mask"] + comb, t["Mask"] + blade
    movers = t["Deck"] + t["Fork"] + t["Cassette"]
    return dict(Approach=blade + rest + movers, BladeToMaskBelow=blade + rest + movers,
                LiftedToMaskAbove=carried + rest + movers, LiftedToComb=carried + comb + movers)


def RoundUp(value, step):
    return round(math.ceil(value / step - 1e-9) * step, 4)


def Design(case, levels, x=None):
    """Insertion gap, lift, pitch and capacity from the tolerance chains. levels: FrameTop and MaskTop of the mask."""
    x = x or X1
    c = Chains(case)
    gap = RoundUp(c["Approach"] + ApproachMin, 0.05)                               # nub tops to the tab undersides
    lift = RoundUp(x["PinH"] + c["LiftedToComb"] + ApproachMin, 0.05)              # tab undersides over the comb teeth
    top, b = levels["FrameTop"], x["TabBottom"]
    stack = x["BladeH"] + x["NubH"] + gap - b
    below = Need(c["BladeToMaskBelow"])
    terms = dict(
        LiftedMaskUnderMask=levels["MaskTop"] + lift + Need(c["LiftedToMaskAbove"]),
        ForkOverTab=top + below + stack,
        LiftedTabUnderTooth=top + lift + Need(c["LiftedToComb"]) + x["CombToothH"] - b,
        ForkBesideEar=x["EarTopAtEdge"] + math.sqrt(max(below ** 2 - 2.0 ** 2, 0.0)) + stack)
    pitch = RoundUp(max(terms.values()), 0.1)
    cassetteTop = x["PresentZ"] + b - x["BladeH"] - top - below                    # under the fork at the presentation
    t = TolCases[case]
    rackTop = LidSlab[4] - Need(t["Mask"] + 2 * t["Laser"] + t["Deck"] + t["Fork"]) - levels["MaskTop"] - lift
    count = lambda z: int((z - x["FirstSlotZ"]) // pitch) + 1
    return dict(Case=case, Gap=gap, Lift=lift, Pitch=pitch, Cassette=count(cassetteTop), Rack=count(rackTop),
                Step=round(gap + x["NubH"] + lift, 4), Terms={k: round(v, 3) for k, v in terms.items()},
                Need=dict(BladeToMaskBelow=below, LiftedToMaskAbove=Need(c["LiftedToMaskAbove"]),
                          LiftedToComb=Need(c["LiftedToComb"]), Approach=c["Approach"] + ApproachMin,
                          OwnPins=c["LiftedToComb"] + ApproachMin))


# ---- what the concept does not solve yet. The checks report each of these as OPEN, not as ok. They fail on any other
# clash or missed gap, on one of these that grows past the value here, and on one that no longer shows, so the list
# cannot hide anything or go stale. Names are those of x1_tower_model.py; the deck's parts start with Deck, and a name
# matches by its start.
OpenClashes = {                                            # (what, most shared volume in mm3)
    ("ElevatorPost", "StackF"): ("the elevator's post stands inside the fresh cartridge stack", 1985.0),
    ("ElevatorPost", "LiftFCollar"): ("the elevator's post cuts the fresh stack's collar", 197.0),
    ("DeckNutYoke", "StackS"): ("the screw's nut yoke passes through a full spent stack", 162.0),
    ("DeckScrewNut", "StackS"): ("the screw's nut passes through a full spent stack", 130.0),
    ("DeckNutYoke", "ElevatorCoupling"): ("the nut's yoke meets the screw's coupling at the two lowest slots", 2268.0),
    ("DeckScrewNut", "ElevatorCoupling"): ("the nut meets the screw's coupling at the two lowest slots", 2339.0),
    ("DeckSidePlain", "ElevatorCoupling"): ("the deck's right side frame meets the screw's coupling at the lowest slot",
                                            626.0)}
OpenGaps = {                                               # (what, least gap)
    ("Mask", "CassetteTieTop"): ("the lifted top mask passes cassette B's top tie", 1.01),
    ("Mask", "RackTieTop"): ("the lifted top mask passes rack A's top tie", 1.01),
    ("LobeBlade", "Comb"): ("the left blade's wire ledge passes the combs", 0.84),
    ("PlainBlade", "Comb"): ("the right blade's wire ledge passes the combs", 0.84)}


def OpenItem(items, a, b):
    """The key in items that names this pair, in either order, or None."""
    for x, y in items:
        if (a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)):
            return x, y
    return None


class Motion:
    """Slot heights and deck heights for one design. D is the deck's datum, the fork blades' lower edge; a fork position
    S is the y of its cassette B seat."""

    def __init__(self, design):
        self.D = design
        self.Counts = dict(B=design["Cassette"], A=design["Rack"])
        self.MaskY = dict(B=X1["CassetteY"], A=X1["RackY"])
        self.Present = X1["PresentZ"] - self.Seat()

    @staticmethod
    def Seat():
        """Mask bottom over the deck's datum when the mask lies on the blades."""
        return X1["BladeH"] - X1["TabBottom"]

    def SlotZ(self, rack, i):
        """Mask bottom at rest in a slot."""
        return X1["FirstSlotZ"] + self.D["Pitch"] * i

    def Insert(self, z):
        return z + X1["TabBottom"] - self.D["Gap"] - X1["NubH"] - X1["BladeH"]

    def Lifted(self, z):
        return z + self.D["Lift"] - self.Seat()

    @staticmethod
    def ForkAt(y, seat):
        """Fork position that puts the given seat ("B" or "A") under a mask axis at y."""
        return y - (X1["SeatPitch"] if seat == "A" else 0.0)

    def States(self, slots=(("B", 16), ("A", 13))):
        """The pick, step by step, from one slot of each rack. Carried: (mask axis y, mask bottom z) or None."""
        out = []
        for rack, i in slots:
            z, yRack, yPass = self.SlotZ(rack, i), self.MaskY[rack], X1["PassY"]
            home, reach = self.ForkAt(yPass, rack), self.ForkAt(yRack, rack)
            low, high = self.Insert(z), self.Lifted(z)
            name = "cassette B" if rack == "B" else "rack A"
            steps = (
                ("Deck at %s slot %d, fork home" % (name, i + 1), low, home, None, False),
                ("Fork in under the mask, %.1f mm" % abs(reach - home), low, reach, None, False),
                ("Deck up %.1f mm: the mask lifts off its pins" % self.D["Step"], high, reach,
                 (yRack, z + self.D["Lift"]), False),
                ("Fork out: the mask is over the deck", high, home, (yPass, z + self.D["Lift"]), False),
                ("Deck up to the presentation", self.Present, home, (yPass, X1["PresentZ"]), False),
                ("The head comes down on the mask", self.Present, home, (yPass, X1["PresentZ"]), True))
            for k, (title, deck, fork, carried, head) in enumerate(steps):
                out.append(dict(Key="%s%d" % (rack, k + 1), Title=title, Deck=deck, Fork=fork, Carried=carried,
                                Picked=(rack, i), Head=head))
        return out
