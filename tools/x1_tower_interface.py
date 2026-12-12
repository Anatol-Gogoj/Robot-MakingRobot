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

Version = "v20261212-D"     # B: the elevator between the cartridge stacks, the lifts as real solids, one press pose.
                            # C: every slot 1.8 lower for the fresh pick, the carried mask 3 to the rear, room for homing
                            # D: the lifts' solids with one-piece seat rings and a lower fresh rail and beam
IN = 25.4

# ---- what the tower stands in. Boxes are (x0, x1, y0, y1, z0, z1)
Strip = dict(X0=256.99, X1=513.51, Y0=1.0, Y1=457.79)      # MEAS/CAD: usable strip between the spin coater and the box
Members = dict(                                            # CAD: tools/enclosure_interface.py Frame, 2026-12-03 tape
    FrontLower=(-101.6, 893.76, -20.0, 0.0, 0.0, 20.0),
    FrontMiddle=(-101.6, 893.76, -20.0, 0.0, 335.0, 355.0),
    BackLower=(-101.6, 893.76, 458.79, 478.79, 0.0, 20.0),
    BackCenter=(-101.6, 893.76, 458.79, 478.79, 342.0, 362.0))
FrontTopMember = (400.0, 420.0)                            # its height band, h: tools/enclosure_interface.py MemberBands
MagazineLiftOut = 310.0                                    # a magazine's feet stand at h 122.3: 12 over the front top
CassetteLiftOut = 360.0                                    # member after this lift; cassette B's lowest part clears it too
MemberDrawX = (230.0, 540.0)                               # the stretch of the members the model draws
SpinCoater = dict(X=116.0, Y=251.0, R=126.0, Top=276.2)    # planned place, not measured; the envelope of the enclosure
                                                           # interface
Press = dict(                                              # the head pressing a mask on the chuck
    # planned poses of the head's axis, from the head lead, 2026-12-11: the outer press, its way along y to the rear, and
    # the center press. The outer one waits on a tape reading. The chuck turns the substrate (owner, 2026-12-11; issue
    # 339), so the head never presses toward the tower
    Outer=(166.1, 208.8), RearY=293.7, Center=(116.0, 251.0),
    ChuckTop=227.7,                                        # read from a 3D scan of the machine, not measured
    MaskBelowPad=1.662,                                    # CAD: a held mask's bottom hangs this far under the press pad
    MaskR=78.8, RingR=74.2,                                # CAD: the tabbed mask's farthest corner; the head's ring
    BodyR=87.7, BodyFrom=250.0, Top=430.0)                 # CAD: the body from this height up, camera and light inside it
SyringeRight = 160.0                                       # the syringe block's right side
ArmedTransitZ = 367.14                                     # an armed mask in transit hangs to 369.14; less 2

# ---- the tower's own base frame, 2020 extrusion on the bench between the gantry's lower members
Base = dict(
    RailL=(260.0, 280.0, 2.0, 456.79, 0.0, 20.0), RailR=(488.0, 508.0, 2.0, 456.79, 0.0, 20.0),
    CrossFront=(280.0, 488.0, 2.0, 22.0, 0.0, 20.0), CrossMid=(280.0, 488.0, 140.0, 160.0, 0.0, 20.0),
    CrossPlate=(280.0, 488.0, 225.0, 245.0, 0.0, 20.0), CrossRear=(280.0, 488.0, 380.0, 400.0, 0.0, 20.0))

# ---- fresh stack F and spent stack S, each on its own lead screw lift. The lifts' solids are a reference model,
# CAD/19_x1_tower/19-60_Cartridge_lifts_v01_ref.FCStd
Lifts = dict(
    Axis=dict(F=(451.0, 96.0), S=(453.0, 216.0)),
    Count=41, CartR=54.5,                                  # CAD: the cartridge's plate, build_filter_cartridge.py PlateOD
    StackZ=dict(F=(134.3, 342.0), S=(134.3, 339.0)),       # both stacks full, on their seats at h 134.3
    WestX=395.3, LegBossX=395.8,                           # the lifts' lowest plate and its leg boss start here
    FollowerHome=128.0,                                    # a follower's top at its home switch
    CarriageTop=340.0,                                     # no carriage's follower stands higher
    FPickFace=342.0, SReleaseFace=346.0,                   # the head's ring face when it takes or drops a cartridge
    VisitDeckBelow=12.0)                                   # RULE: the deck stands this far under the presentation, or
                                                           # lower, during either visit, and the head brings no mask
# Gaps the concept misses today, with the least value measured: (visited stack, part): mm. They are reported as OPEN, and
# one that shrinks or grows past its need fails the check, so this list cannot go stale
OpenGaps = {("F", "cartridge lifts"): 1.79}

# ---- Gripper-B over the presented mask: (name, radius, from, offset, to, offset); P = the press pad's bottom,
# R = the ring face, RingOverPad above P when a mask is seated. CAD: tools/build_head_interface.py EnvB. HeadMargin grows
# every radius
HeadTiers = (("FootR", 40.0, "P", 0.0, "R", 0.0), ("BallPairs", 60.5, "R", -1.5, "R", 0.0),
             ("Ring", 74.2, "R", 0.0, "R", 21.9), ("Body", 87.7, "P", 25.7, "P", 67.2),
             ("Camera", 87.7, "P", 67.2, "P", 117.2), ("ZSlide", 50.0, "P", 117.2, "P", 169.2))
HeadMargin = 2.0
RingOverPad = 3.8
RingOverPadRaised = 5.9                                    # CAD: the same with the ring raised, as when it meets a cartridge
RingPickR = 76.2                                           # the ring and legs with 2 of margin

# ---- the concept's own numbers
X1 = dict(
    BuildX=320.0,          # the axis the handed parts are drawn on before the mirror (Handed() in x1_tower_model.py)
    MaskX=330.78,          # mask axis: puts the long tabs' outer edge at X 257.18, 0.19 inside the strip
    CassetteY=74.5, RackY=341.0, PassY=208.6,              # mask axes: cassette B, rack A, the deck (and the head)
    PresentZ=343.05,       # mask bottom when the deck presents it to the head
    # mask change: one print, four tabs standing on the bed
    TabBottom=0.0,
    TabY=(6.0, 28.0), TabYLobe=13.0,                       # |y| of the tabs; on the lobe side they start at 13, beside
                                                           # the head ring's lead-in fingers
    TabXPlain=-62.70, TabXLobe=73.6, TabRin=51.3,          # outer edges before the mirror; clear of the frame's bore
    EarTopAtEdge=4.884,                                    # CAD: lobe ear height at its outer edge
    # fork blade, 304 stainless .060 in, one per side
    BladeT=1.524, BladeXPlain=-58.0, BladeXLobe=68.5, BladeH=3.13, BladeY=(-71.5, 61.4),
    LedgeW=0.508, LedgeH=0.508,                            # .020 in stainless wire bonded along the blade's foot
    ToothY=(-66.0, 56.0), ToothPitch=5.0, ToothDepth=1.2, ToothGap=(2.65, 1.8),      # T5 rack cut into the blade's foot
    NubY=(-20.0, 9.6, 20.0, 49.6), NubH=1.0, NubStraight=0.8, NubTop=2.2, NubBase=2.6,
    SeatPitch=29.6,                                        # the rack A seat sits this far behind the cassette B seat
    SnapY=(-58.5, -3.5, 31.5), SnapW=1.0, SnapRecess=(2.8, 0.4),    # tabs that hold a blade in its laser cut carrier
    # hole and slot in the lobe side tabs
    Fit=0.15, HoleY=-20.0, SlotY=20.0, SlotHalfY=2.3, HoleChamfer=0.5,
    # rack combs, 304 stainless .060 in
    CombT=1.524, CombXPlain=-61.04, CombXLobe=71.54, CombToothH=3.5, PinY=24.0, PinH=0.4, PinTop=1.0, PinBase=1.8,
    NotchHalfY=1.3, NotchPlayX=0.3, CombMargin=8.0, TieUp=9.2,       # TieUp: a rack's top tie above its top slot
    FirstSlotZ=86.2, RackTopSlotMax=280.0,                 # owner: 17 slots in rack A; the strip has room for more
    CassetteSpineY=(2.0, 30.0), CassetteToothTip=103.0, RackSpineY=(380.0, 404.0), RackToothTip=312.5,
    # deck stations
    PinionY=(120.0, 190.0, 255.0), PinionR=11.94, StationY=(110.0, 130.0, 244.0, 262.0), ShoeTop=1.13,
    DeckY=(104.5, 267.0), DeckLimitX=393.5, RibH=15.0, RibT=3.175,
    # elevator, between the two cartridge stacks: a Tr8x2 lead screw 300 long with a belt pulley at its foot, and an MGN12H
    # on a 1515 post. The nut hangs under its yoke, below the rail block, so it stays under the spent lift's collar
    ScrewAxis=(399.6, 174.7), ScrewZ=(2.0, 302.0), PulleyR=9.0, PulleyZ=(4.0, 13.0),
    BlockX=(398.0, 411.0), RailX=(403.0, 411.0), PostX=(411.0, 426.0), BlockY=(142.5, 169.5), RailY=(150.0, 162.0),
    PostY=(148.5, 163.5), PostTop=337.0, RailZ=(22.0, 337.0), BlockRelZ=(-51.7, -6.3),
    HomeTrip=1.5, HardStop=2.5,                            # the home switch and the hard stop, below the lowest slot's deck
    NutFlangeRelZ=(-60.0, -56.5), NutBodyRelZ=(-60.0, -45.0), YokeRelZ=(-56.5, -52.5),
    # far side guide: an 8 mm smooth rod and one LM8LUU ball bushing (15 x 45) on the deck's far edge
    RodAxis=(251.18, 151.5), RodR=4.0, RodFootZ=6.0, FootTop=19.0, BushingR=7.5, HousingR=11.2, BushingRelZ=(-56.0, -11.0),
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
    count = lambda z: int((z - x["FirstSlotZ"]) // pitch) + 1
    return dict(Case=case, Gap=gap, Lift=lift, Pitch=pitch, Cassette=count(cassetteTop), Rack=count(x["RackTopSlotMax"]),
                Step=round(gap + x["NubH"] + lift, 4), Terms={k: round(v, 3) for k, v in terms.items()},
                Need=dict(BladeToMaskBelow=below, LiftedToMaskAbove=Need(c["LiftedToMaskAbove"]),
                          LiftedToComb=Need(c["LiftedToComb"]), Approach=c["Approach"] + ApproachMin,
                          OwnPins=c["LiftedToComb"] + ApproachMin))


class Motion:
    """Slot heights and deck heights for one design. D is the deck's datum, the fork blades' lower edge; a fork position
    S is the y of its cassette B seat."""

    def __init__(self, design):
        self.D = design
        self.Counts = dict(B=design["Cassette"], A=design["Rack"])
        self.MaskY = dict(B=X1["CassetteY"], A=X1["RackY"])
        self.Present = X1["PresentZ"] - self.Seat()
        self.Lowest = self.Insert(self.SlotZ("B", 0)) - X1["HomeTrip"]       # at its home switch
        self.Stop = self.Insert(self.SlotZ("B", 0)) - X1["HardStop"]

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
