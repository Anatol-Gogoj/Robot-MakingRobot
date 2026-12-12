# X1 storage tower: the BoM library. Run under freecadcmd (it reads the subs' solids).
# Data contract: CONTRACT.md section 9. ASCII only. Nothing here signs in, carts or orders anything.
#
# Lines come from the contract: every part (bought, cut, machined, laser, bend, print), every fastener with the nut,
# washer, insert, PEM or T-nut it ends in, and each sub's bom_extra lines. Prices, in order:
#   1. vendor pages read on 2026-12-11, each named in its line's source
#   2. the repo purchase BoM, docs/BOM_PURCHASE_2026-12-08_lines.csv (by vendor part number)
#   3. a few named ESTIMATEs (SendCutSend area model, PEM insertion), each marked
# Where 1 and 2 disagree, the higher price is used and the line is flagged PRICE_CONFLICT. A line with no price is
# UNPRICED, never zero. Every line carries an orderable part number or the flag NO_PN with its reason.
# Rules:
#   - HIWIN MGN12: one block per rail ("MGN12HZ0C-<len>-1"); a length the store does not list gets a cut-length
#     QUOTE line, priced as an ESTIMATE at the next listed length
#   - 8 mm collars 6056N16; Adafruit 2167 bought as Mouser 485-2167 (the 2167-ND and "Adafruit 2167" part numbers
#     are rewritten); lead screws must be single-start Tr8x2 listings (a 2-start part number is flagged)
#   - SendCutSend ships free over $39; M2 and M5 screws, M2 inserts and the pushrod wire have read prices
import os, sys, csv, json, math, re
from collections import OrderedDict

Here = os.path.dirname(os.path.abspath(__file__))
Repo = Here
while not os.path.exists(os.path.join(Repo, "tools", "build_belt_elevator.py")) and os.path.dirname(Repo) != Repo:
    Repo = os.path.dirname(Repo)                              # the repository root above this folder
RepoCsv = os.path.join(Repo, "docs", "BOM_PURCHASE_2026-12-08_lines.csv")
# the vendor pages the prices were read on, by topic; a McMaster price cites the part's own page instead (end of VfBook)
Pages = {3: "https://sendcutsend.com/services/hardware/", 4: "https://sendcutsend.com/shipping/",
         5: "https://www.adafruit.com/product/2167", 6: "https://vxb.com/products/two-300mm-tr8x2-lead-screws-with-t8-brass-nuts-for",
         7: "https://www.omc-stepperonline.com/nema-17-bipolar-1-8deg-16ncm-22-6oz-in-1a-3-7v-42x42x20mm-4-wires-17hs08-1004s",
         8: "https://motionconstrained.com/store/hiwin-linear-guides/mgn-series/mgn-linear-guide-sets/hiwin-mgn12hz0c-long-block-linear-guides/",
         9: "https://www.fruugo.us/mgn12h-300mm-linear-rail-guideway-rail-with-block-for-3d-printer-cnc-machine/p-415377025",
         17: "https://www.adafruit.com/product/2168", 19: "https://anaheimautomation.com/cpc-mr12m-ms.html"}
VxbPage = {"VXB 1134-4264": "https://vxb.com/products/beefy-8mm-lead-screw-200mm-long-with-brass-nut-for",
           "VXB 1132-4527": "https://vxb.com/products/1000mm-tr8x2-lead-screw-with-brass-nut-acme-thread",
           "VXB 1141-2625": "https://vxb.com/products/8mm-stainless-lead-screw-250mm-with-brass-nut-for"}


# ====================================================================== the price book
class Price(object):
    """One orderable item. pack: units per orderable item; price: per orderable item; tiers: [(min units, price per
    unit)] for items priced each with breaks; length_mm: for stock sold by length."""

    def __init__(self, pn, vendor, desc, price, pack=1, unit="pcs", tiers=None, basis="VENDOR", source="",
                 length_mm=None, cheaper=None, flags=()):
        self.Pn, self.Vendor, self.Desc, self.PriceV, self.Pack, self.Unit = pn, vendor, desc, price, pack, unit
        self.Tiers, self.Basis, self.Source, self.Len, self.Cheaper, self.Flags = tiers, basis, source, length_mm, \
            cheaper, list(flags)


def _vf(sec):
    return "%s (read 2026-12-11)" % Pages.get(sec, "https://www.mcmaster.com/")


VfBook = [
    # HIWIN MGN12HZ0C, 1 rail + 1 block, Motion Constrained (8): listed lengths only
    Price("MGN12HZ0C-295-1", "Motion Constrained", "HIWIN MGN12HZ0C, 295 mm rail, 1 block", 79.64, source=_vf(8),
          length_mm=295, cheaper=("clone MGN12 300 + MGN12H block (Fruugo listing)", "NO_PN", 28.95 + 2.99,
                                  _vf(9) + ": search snippet $28.95 + $2.99 shipping, UNCONFIRMED")),
    Price("MGN12HZ0C-320-1", "Motion Constrained", "HIWIN MGN12HZ0C, 320 mm rail, 1 block", 82.87, source=_vf(8),
          length_mm=320, cheaper=("clone MGN12 300 + MGN12H block (Fruugo listing)", "NO_PN", 28.95 + 2.99,
                                  _vf(9) + ": search snippet $28.95 + $2.99 shipping, UNCONFIRMED")),
    Price("MGN12HZ0C-block", "Motion Constrained", "HIWIN MGN12HZ0C block only", 31.61, source=_vf(8)),
    # lead screws (6): single start Tr8x2, brass nut; VXB's display shows two prices, the higher is used
    Price("VXB 1134-4807", "VXB", "Tr8x2 lead screw, 1 start, 2 mm lead, 300 mm, brass nut, 2-pack", 80.00, pack=2, unit="pack",
          source=_vf(6) + ": 'Sale price $80.00', 'Regular price $49.98'; cart price not read",
          cheaper=("the same at VXB's lower displayed price", "VXB 1134-4807", 49.98, _vf(6) + ", cart not read"),
          flags=("SINGLE_START",)),
    Price("VXB 1134-4264", "VXB", "Tr8x2 lead screw, 1 start, 200 mm, brass nut", 80.00, source=_vf(6) +
          ": $80.00 sale / $39.99 regular", cheaper=("VXB's lower displayed price", "VXB 1134-4264", 39.99, _vf(6)),
          flags=("SINGLE_START",)),
    Price("VXB 1132-4527", "VXB", "Tr8x2 lead screw, 1 start, 1000 mm, brass nut (cut to length)", 150.00,
          source=_vf(6) + ": $150.00 sale / $88.88 regular", length_mm=1000,
          cheaper=("VXB's lower displayed price", "VXB 1132-4527", 88.88, _vf(6)), flags=("SINGLE_START",)),
    Price("VXB 1141-2625", "VXB", "Tr8 250 mm, 2 START 4 mm lead (NOT self-locking)", None, source=_vf(6),
          flags=("NOT_SINGLE_START",)),
    Price("97783A170", "McMaster-Carr", "M8 x 2 lead screw 200 mm, 2-start 4 mm lead", None, source=_vf(6),
          flags=("NOT_SINGLE_START",)),
    Price("97783A180", "McMaster-Carr", "M8 x 2 lead screw 300 mm, 2-start 4 mm lead", None, source=_vf(6),
          flags=("NOT_SINGLE_START",)),
    # motor (7): StepperOnline breaks
    Price("17HS08-1004S", "StepperOnline", "Stepper 17HS08-1004S", None, tiers=[(1, 7.99), (5, 7.61), (10, 7.27)],
          source=_vf(7)),
    # shafts (10), each, by length
    Price("4143N17", "McMaster-Carr", "8 mm 303 shaft 100 mm", 10.67, length_mm=100, source=_vf(10)),
    Price("4143N18", "McMaster-Carr", "8 mm 303 shaft 200 mm", 14.95, length_mm=200, source=_vf(10)),
    Price("4143N19", "McMaster-Carr", "8 mm 303 shaft 400 mm", 25.47, length_mm=400, source=_vf(10)),
    Price("4143N21", "McMaster-Carr", "8 mm 303 shaft 600 mm", 34.35, length_mm=600, source=_vf(10)),
    Price("4143N22", "McMaster-Carr", "8 mm 303 shaft 800 mm", 50.52, length_mm=800, source=_vf(10)),
    Price("4143N23", "McMaster-Carr", "8 mm 303 shaft 1000 mm", 74.22, length_mm=1000, source=_vf(10)),
    Price("4143N11", "McMaster-Carr", "6 mm 303 shaft 100 mm", 9.57, length_mm=100, source=_vf(10)),
    Price("4143N12", "McMaster-Carr", "6 mm 303 shaft 200 mm", 15.02, length_mm=200, source=_vf(10)),
    Price("4143N13", "McMaster-Carr", "6 mm 303 shaft 400 mm", 23.97, length_mm=400, source=_vf(10)),
    Price("4143N14", "McMaster-Carr", "6 mm 303 shaft 600 mm", 32.25, length_mm=600, source=_vf(10)),
    Price("4143N15", "McMaster-Carr", "6 mm 303 shaft 800 mm", 50.52, length_mm=800, source=_vf(10)),
    Price("4143N16", "McMaster-Carr", "6 mm 303 shaft 1000 mm", 63.48, length_mm=1000, source=_vf(10)),
    Price("1274T45-6ft", "McMaster-Carr", "6 mm 303 rod, -0.03/0, 6 ft", 36.88, length_mm=1828.8, basis="REPO",
          source="read 2026-12-09 for issue #482; the repo BoM dropped the line on 2026-12-11"),
    Price("1335T26-3ft", "McMaster-Carr", "6 mm 316 rod, 3 ft", 44.44, length_mm=914.4, source=_vf(10)),
    # collars (10, 14)
    Price("6056N16", "McMaster-Carr", "Shaft collar 8 mm, set screw, carbon steel, DIN 705", 1.93, source=_vf(10)),
    Price("6057N16", "McMaster-Carr", "Shaft collar 8 mm, zinc-plated steel", 2.76, source=_vf(10)),
    Price("6058N16", "McMaster-Carr", "Shaft collar 8 mm, 303 stainless", 6.28, source=_vf(10)),
    Price("57485K61", "McMaster-Carr", "Shaft collar 2 mm, black-oxide steel", 2.32, source=_vf(14)),
    Price("57485K11", "McMaster-Carr", "Shaft collar 2 mm, 303 stainless", 10.83, source=_vf(14)),
    # pins (10, 21)
    Price("91585A214", "McMaster-Carr", "Dowel pin 2 x 8, 18-8, pack 100", 16.58, pack=100, source=_vf(10)),
    Price("91595A023", "McMaster-Carr", "Dowel pin 2 x 8, alloy steel, pack 50", 11.62, pack=50, source=_vf(10)),
    Price("91595A100", "McMaster-Carr", "Dowel pin 3 x 6, alloy steel, pack 100", 16.46, pack=100, source=_vf(21)),
    Price("91595A104", "McMaster-Carr", "Dowel pin 3 x 8, alloy steel, pack 100", 18.73, pack=100, source=_vf(21)),
    Price("98380A124", "McMaster-Carr", "Dowel pin 3 x 6, 416 SS, pack 5", 8.12, pack=5, source=_vf(21)),
    # screws (10): M2 flat head, M5 button head
    Price("92125A052", "McMaster-Carr", "M2 x 6 flat head, 18-8, hex, pack 50", 12.00, pack=50, source=_vf(10)),
    Price("92125A054", "McMaster-Carr", "M2 x 8 flat head, 18-8, hex, pack 25", 6.25, pack=25, source=_vf(10)),
    Price("92010A003", "McMaster-Carr", "M2 x 6 flat head, 18-8, Phillips, pack 100", 6.08, pack=100, source=_vf(10)),
    Price("92010A004", "McMaster-Carr", "M2 x 8 flat head, 18-8, Phillips, pack 100", 6.30, pack=100, source=_vf(10)),
    Price("92095A206", "McMaster-Carr", "M5 x 6 button head, ISO 7380, pack 25", 7.50, pack=25, source=_vf(10)),
    Price("92095A207", "McMaster-Carr", "M5 x 8 button head, ISO 7380, pack 100", 17.80, pack=100, source=_vf(10)),
    Price("92095A208", "McMaster-Carr", "M5 x 10 button head, ISO 7380, pack 100", 17.80, pack=100, source=_vf(10)),
    Price("92095A481", "McMaster-Carr", "M5 x 18 button head, ISO 7380, pack 50", 10.97, pack=50, source=_vf(10)),
    Price("92095A214", "McMaster-Carr", "M5 x 20 button head, ISO 7380, pack 50", 13.49, pack=50, source=_vf(10)),
    # inserts (10)
    Price("94180A307", "McMaster-Carr", "M2 heat-set insert, tapered brass, 2.9 long, pack 100", 22.63, pack=100,
          source=_vf(10)),
    Price("94180A312", "McMaster-Carr", "M2 heat-set insert, tapered brass, 4.8 long, pack 100", 25.21, pack=100,
          source=_vf(10)),
    Price("94459A110", "McMaster-Carr", "M2 heat-set insert, straight brass, 2.5 long, pack 50", 9.73, pack=50,
          source=_vf(10)),
    Price("92160A311", "McMaster-Carr", "Heat-set insert tip, M2 tapered", 10.81, source=_vf(10)),
    # wire and rod (10, 14): the pushrods
    Price("1272T32-1ft", "McMaster-Carr", "304 rod 2.0 mm, 1 ft", 3.11, length_mm=304.8, source=_vf(14)),
    Price("1272T32-3ft", "McMaster-Carr", "304 rod 2.0 mm, 3 ft", 7.23, length_mm=914.4, source=_vf(14)),
    Price("9666K69", "McMaster-Carr", "Music wire 1.5 mm (0.059 in), coil 27 ft", 6.16, length_mm=8229.6, source=_vf(10)),
    Price("8907K62", "McMaster-Carr", "Music wire 1.5 mm, 1 ft straight lengths, pack 100", 16.96, pack=100,
          source=_vf(10)),
    Price("9495K92", "McMaster-Carr", "304 spring wire 1.5 mm, coil 27 ft", 8.59, length_mm=8229.6, source=_vf(10)),
    # springs, plungers, retaining rings (10, 14, 15)
    Price("8969T333", "McMaster-Carr", "Compression spring 316, OD 4.6, 8 free, 0.62 N/mm", 4.60, source=_vf(15)),
    Price("8969T345", "McMaster-Carr", "Compression spring 316, OD 4.6, 8 free, 1.56 N/mm", 4.60, source=_vf(15)),
    Price("8969T462", "McMaster-Carr", "Compression spring 316, OD 3.71, 8 free", 4.60, source=_vf(10)),
    Price("85015A46", "McMaster-Carr", "Ball-nose spring plunger M4, 18-8 body", 7.25, source=_vf(10)),
    Price("3391A31", "McMaster-Carr", "Ball-nose spring plunger M4, steel body", 5.08, source=_vf(10)),
    Price("98317A202", "McMaster-Carr", "E-clip for 1.4..2 shaft, pack 50", 8.40, pack=50, source=_vf(14)),
    Price("98317A203", "McMaster-Carr", "E-clip for 2..2.5 shaft, pack 50", 9.90, pack=50, source=_vf(14)),
    # bearings, balls, magnets (12, 13, 20, 22)
    Price("57155K579", "McMaster-Carr", "F625ZZ flanged bearing, steel, shielded", 11.74, source=_vf(12)),
    Price("57155K468", "McMaster-Carr", "F625 flanged bearing, steel, open", 10.00, source=_vf(12)),
    Price("57155K435", "McMaster-Carr", "Flanged 623 bearing, steel, open", 13.34, source=_vf(22)),
    Price("57155K549", "McMaster-Carr", "Flanged 623-2Z bearing, 440C", 16.29, source=_vf(22)),
    Price("96415K57", "McMaster-Carr", "Ball 4 mm 316, nonmagnetic, pack 50", 6.38, pack=50, source=_vf(13)),
    Price("5862K139", "McMaster-Carr", "N52 disc 3/16 x 1/16 in", None, tiers=[(1, 1.10), (50, 0.77)], source=_vf(20)),
    Price("5862K102", "McMaster-Carr", "N52 disc 3/16 x 1/8 in", None, tiers=[(1, 1.00), (50, 0.70)], source=_vf(20)),
    Price("5862K141", "McMaster-Carr", "N52 disc 1/4 x 1/16 in", None, tiers=[(1, 1.24), (50, 0.87)], source=_vf(20)),
    Price("5862K402", "McMaster-Carr", "N52 disc 5/32 x 0.04 in", None, tiers=[(1, 1.00), (50, 0.70)], source=_vf(20)),
    # sensors (5, 17, 23): bought from Adafruit or as Mouser 485-2167
    Price("485-2167", "Mouser", "IR break beam 3 mm LEDs (Adafruit 2167)", None, tiers=[(1, 2.95), (10, 2.66), (100, 2.36)],
          source=_vf(5) + ": Adafruit's page; the Mouser part number is from a search snippet, UNCONFIRMED"),
    Price("Adafruit 2168", "Adafruit", "IR break beam 5 mm LEDs", None, tiers=[(1, 5.95), (10, 5.36), (100, 4.76)],
          source=_vf(17)),
    # adhesives, rail stops (18, 19)
    Price("7605A11", "McMaster-Carr", "J-B Weld 8265-S Original, 2 fl oz", 7.02, source=_vf(18)),
    Price("7467A25", "McMaster-Carr", "3M DP420 off-white, 1.69 fl oz (needs gun 7467A41)", 54.37, source=_vf(18)),
    Price("CPC-MR12M-MS", "Anaheim Automation", "Metal stopper for 12 mm rail (fit on MGN12 not stated)", 3.00,
          source=_vf(19)),
    # filament: read through a search index; the live page did not load
    Price("B0FZV15GYR", "Amazon", "PETG-CF filament 1 kg (ELEGOO)", 18.99, unit="kg", basis="UNCONFIRMED",
          source="https://www.amazon.com/dp/B0FZV15GYR: $18.99 in a search index on 2026-12-10; the live page did not load"),
]

for _p in VfBook:
    if _p.Vendor == "McMaster-Carr":
        _u = "https://www.mcmaster.com/%s/ (read 2026-12-11)" % re.sub(r"-\d+ft$", "", _p.Pn)
        _p.Source = _p.Source if _p.Basis == "REPO" else _u
    if _p.Pn in VxbPage:
        _p.Source = _p.Source.replace(Pages[6], VxbPage[_p.Pn])
        if _p.Cheaper:
            _p.Cheaper = _p.Cheaper[:3] + (_p.Cheaper[3].replace(Pages[6], VxbPage[_p.Pn]),)

# pn rewrites: (pattern, replacement pn, why)
Rewrites = [(r"^(Adafruit\s*2167|2167-ND|2167)$", "485-2167", "Adafruit 2167 is bought as Mouser 485-2167"),
            (r"^1528-1084-ND.*", "1528-1084-ND", "")]

# SendCutSend area model (ESTIMATE, +-30 to 50 %), $/cm2 of bounding box by gauge, as of 2026-12-11.
# .040, .080 and .090 are interpolated.
ScsRate = {".040 in": 0.05, ".063 in": 0.07, ".060 in": 0.05, ".080 in": 0.08, ".090 in": 0.09, ".125 in": 0.13,
           ".187 in": 0.16, ".250 in": 0.30}
ScsFreeShip = 39.0
PemEach = 0.75                      # ESTIMATE: SendCutSend's per-insert price is not published (https://sendcutsend.com/services/hardware/)
TapEach = 0.50                      # ESTIMATE: per tapped hole, not published (https://sendcutsend.com/services/tapping/)

# kits that cover screws (repo purchase BoM): size -> (pn, kinds, lengths covered)
Kits = {"M2": ("B0FG2CC91J", ("shcs",), (4, 20)), "M3": ("B0FG2BRXL3", ("shcs",), (6, 30)),
        "M5": ("B0FGV561HZ", ("shcs",), (8, 35))}
# screw part numbers by (size, kind, length), read prices only
ScrewPn = {("M2", "fhcs", 6): "92125A052", ("M2", "fhcs", 8): "92125A054", ("M5", "bhcs", 6): "92095A206",
           ("M5", "bhcs", 8): "92095A207", ("M5", "bhcs", 10): "92095A208", ("M5", "bhcs", 18): "92095A481",
           ("M5", "bhcs", 20): "92095A214", ("M3", "bhcs", 6): "91239A111", ("M3", "fhcs", 10): "91294A130",
           ("M3", "fhcs", 14): "91294A133", ("M3", "fhcs", 18): "91294A135", ("M3", "fhcs", 25): "91294A138",
           ("M5", "fhcs", 18): "91294A213", ("M5", "shcs", 16): "91290A232", ("M4", "shcs", 6): "91290A139",
           ("M3", "lowhead", 10): "93070A067"}


def _RepoBook():
    """(by first token, by the full part-number text, tokens with more than one price) of the repo purchase BoM."""
    out, full, multi = {}, {}, {}
    if not os.path.exists(RepoCsv):
        return out, full, multi
    for r in csv.DictReader(open(RepoCsv, encoding="utf-8")):
        pn = r["Vendor part number"].strip()
        if not pn or pn == "-" or not r["Unit price"]:
            continue
        key = re.split(r"[ ,]", pn)[0]
        u = r["Unit"].strip()
        m = re.match(r"(pack|kit) of (\d+)", u)
        pack, unit = (int(m.group(2)), "pack") if m else (1, u or "pcs")
        m2 = re.match(r"(\d+) ft roll", u)
        if m2:
            pack, unit = int(m2.group(1)), "ft"
        p = Price(key, r["Vendor"], r["Part"][:70], float(r["Unit price"]), pack=pack, unit=unit, basis="REPO",
                  source="repo purchase BoM (%s, %s)" % (r["Price date"], r["Source"][:50]))
        full.setdefault(pn, p)
        if key in out and abs(out[key].PriceV - p.PriceV) > 0.005:
            multi.setdefault(key, {out[key].PriceV}).add(p.PriceV)
            if p.PriceV > out[key].PriceV:
                out[key] = p                               # several prices (lengths, sizes): the highest, flagged
        out.setdefault(key, p)
    return out, full, multi


class Book(object):
    def __init__(self):
        self.Vf = OrderedDict((p.Pn, p) for p in VfBook)
        self.Repo, self.RepoFull, self.RepoMulti = _RepoBook()

    def Norm(self, pn):
        for pat, rep, why in Rewrites:
            if re.match(pat, pn or "", re.I):
                return rep, why
        return pn, ""

    def Get(self, pn):
        """(Price or None, notes)."""
        pn2, why = self.Norm(pn)
        notes = [why] if why else []
        a, b = self.Vf.get(pn2), self.Repo.get(pn2)
        key = pn2
        if a is None and b is None and pn2:
            # '6133N11, 5 mm bore (...)': the repo's own text, or a base number with a variant in words
            key = re.split(r"[ ,(]", pn2)[0]
            b = self.RepoFull.get(pn2)
            if b is None and len(key) >= 5 and re.search(r"\d", key):
                a, b = self.Vf.get(key), self.Repo.get(key)
                if a or b:
                    notes.append("PN_VARIANT: priced as %s; the variant '%s' is not read" % (key, pn2[len(key):].strip(" ,")))
        if b is not None and a is None and key in self.RepoMulti and (pn2 == key or pn2 not in self.RepoFull):
            notes.append("PRICE_AMBIGUOUS: the repo lists %s at %s; the highest is used" % (
                key, ", ".join("$%.2f" % v for v in sorted(self.RepoMulti[key]))))
        if a and b:
            pa = a.PriceV if a.PriceV is not None else (a.Tiers[0][1] if a.Tiers else None)
            if pa is not None and b.PriceV is not None and b.Pack == a.Pack and abs(pa - b.PriceV) > 0.01 * max(pa, b.PriceV):
                notes.append("PRICE_CONFLICT: vendor page $%.2f vs repo $%.2f; the higher is used" % (pa, b.PriceV))
                if b.PriceV > pa:
                    return b, notes
        return (a or b), notes


# ====================================================================== lines
class Line(object):
    Fields = ["line", "group", "part", "part_number", "vendor", "need", "unit", "pack", "order_qty", "unit_price",
              "line_total", "price_basis", "source", "flags", "model_keys", "cheap_option", "cheap_part_number",
              "cheap_line_total", "cheap_source"]

    def __init__(self, **kw):
        self.d = OrderedDict((k, "") for k in self.Fields)
        self.d.update(kw)


class Bom(object):
    def __init__(self, subs):
        self.Subs = subs
        self.B = Book()
        self.L = []

    def Add(self, group, part, pn, vendor, need, unit="pcs", keys="", price=None, flags=(), cheap=None, note=""):
        """price: a Price, or None to look pn up. cheap: (option, pn, line total, source) or None (same as designed)."""
        fl = list(flags)
        m = re.match(r"^with\s+(.+)$", pn or "")
        if m and price is None:
            # bought inside another line ('with <pn>'): $0 here, checked against that line in Bundles()
            base = self.B.Norm(m.group(1).strip())[0]
            price = Price("with " + base, vendor, part, 0.0, basis="INCLUDED", source="inside the line for " + base)
            cheap = ("same", "with " + base, 0.0, "") if cheap is None else cheap
            pn = "with " + base
        pnN, why = self.B.Norm(pn)
        if why:
            fl.append("PN_REWRITTEN: %s -> %s (%s)" % (pn, pnN, why))
        notes = []
        if price is None and pnN and pnN != "NO_PN":
            price, notes = self.B.Get(pnN)
        if pnN in ("", "NO_PN", None):
            fl.append("NO_PN" + ((": " + note) if note else ""))
        fl += notes
        total, order, unit_price, basis, src = None, "", "", "UNPRICED", "no price basis"
        if price is not None:
            fl += price.Flags
            if price.Vendor and vendor not in ("in house",) and price.Vendor != vendor:
                if why or not vendor:
                    vendor = price.Vendor
                else:
                    fl.append("VENDOR_MISMATCH: the model says %s, the price is %s's" % (vendor, price.Vendor))
            basis, src = price.Basis, price.Source
            if price.Tiers:
                up = [p_ for q_, p_ in price.Tiers if need >= q_][-1]
                order, unit_price, total = need, up, round(up * need, 2)
            elif price.PriceV is not None:
                order = int(math.ceil(need / float(price.Pack) - 1e-9)) if price.Pack else need
                unit_price, total = price.PriceV, round(price.PriceV * order, 2)
            else:
                basis = "UNPRICED"
            if price.Cheaper and cheap is None:
                cheap = (price.Cheaper[0], price.Cheaper[1], round(price.Cheaper[2] * (order or need), 2), price.Cheaper[3])
        if "NOT_SINGLE_START" in fl:
            fl.append("FAIL: a lead screw must be single start (self-locking): pick a SINGLE_START listing")
        cheapOpt, cheapPn, cheapTot, cheapSrc = ("same", pnN, total, "") if cheap is None else cheap
        self.L.append(Line(group=group, part=part, part_number=pnN or "NO_PN", vendor=vendor, need=need, unit=unit,
                           pack=price.Pack if price is not None else "", order_qty=order,
                           unit_price="" if unit_price == "" else round(unit_price, 2),
                           line_total="" if total is None else total, price_basis=basis, source=src,
                           flags="; ".join(f for f in fl if f), model_keys=keys, cheap_option=cheapOpt,
                           cheap_part_number=cheapPn, cheap_line_total="" if cheapTot is None else cheapTot,
                           cheap_source=cheapSrc))

    # ------------------------------------------------------------------ from the contract
    def Build(self):
        parts = OrderedDict()
        holes, fasts, extra = OrderedDict(), OrderedDict(), []
        for S in self.Subs:
            parts.update(S.Parts)
            holes.update(S.Holes)
            fasts.update(S.Fasts)
            extra += S.BomExtra
        self.Parts, self.Holes, self.Fasts = parts, holes, fasts
        self.Bought(parts)
        self.Cut(parts)
        self.Sheet(parts, holes)
        self.Printed(parts)
        self.Fasteners(fasts, holes)
        for e in extra:
            self.Add(e.Group, e.Part, e.Pn, e.Vendor, e.Qty, e.Unit, keys=e.Sub, note=e.Note)
        self.Bundles()
        self.Shipping()
        return self

    def Bundles(self):
        """Every 'with <pn>' line needs its carrier line, with at least as many units ordered as members used."""
        have, used = {}, {}
        for l_ in self.L:
            d = l_.d
            if d["order_qty"] != "":
                have[d["part_number"]] = have.get(d["part_number"], 0) + int(d["order_qty"]) * int(d["pack"] or 1)
        for l_ in self.L:
            d = l_.d
            if d["price_basis"] != "INCLUDED":
                continue
            base = d["part_number"][5:]
            k = (base, d["part"])
            used[k] = used.get(k, 0) + float(d["need"])
            if base not in have:
                d["flags"] = "; ".join(x for x in (d["flags"], "FAIL: BUNDLE_MISSING: no line orders %s" % base) if x)
            elif used[k] > have[base]:
                d["flags"] = "; ".join(x for x in (d["flags"], "FAIL: BUNDLE_SHORT: %g used, %s brings %d" % (
                    used[k], base, have[base])) if x)

    def Bought(self, parts):
        groups = OrderedDict()
        for k, p in parts.items():
            if p.Proc not in ("bought", "machined"):
                continue
            groups.setdefault((p.Vendor, p.Pn or "NO_PN", p.Label if (p.Pn or "NO_PN") == "NO_PN" else ""), []).append(p)
        for (ven, pn, lab), ps in groups.items():
            need = sum(getattr(p, "Qty", 1) for p in ps)
            keys = " ".join(p.Id for p in ps)
            m = re.match(r"^MGN12HZ0C-(\d+)-1$", pn)
            if m:
                self.Rail(int(m.group(1)), need, keys)
                continue
            if re.match(r"^MGN12", pn) or "HIWIN" in (ps[0].Label or ""):
                self.Add("bought", ps[0].Label, pn, ven, need, keys=keys,
                         flags=("RAIL_PN: give HIWIN rails as MGN12HZ0C-<length>-1 (one block per rail)",))
                continue
            self.Add("bought", ps[0].Label, pn, ven or "", need, keys=keys, note=ps[0].Note)

    def Rail(self, length, n, keys):
        listed = sorted((p.Len, p) for p in self.B.Vf.values() if p.Pn.startswith("MGN12HZ0C-") and p.Len)
        exact = [p for L_, p in listed if abs(L_ - length) < 1e-6]
        if exact:
            self.Add("motion", "HIWIN MGN12HZ0C, %d mm rail + 1 block (listed length, no quote)" % length, exact[0].Pn,
                     "Motion Constrained", n, keys=keys)
            return
        longer = [p for L_, p in listed if L_ > length]
        if longer:
            p = longer[0]
            est = Price(p.Pn, p.Vendor, p.Desc, p.PriceV, basis="ESTIMATE", source="ESTIMATE: the next listed length "
                        "(%d mm) %s" % (p.Len, p.Source), cheaper=p.Cheaper)
            self.Add("motion", "HIWIN MGN12HZ0C, %d mm rail + 1 block: NOT a listed length" % length,
                     "MGN12HZ0C-%d-1" % length, "Motion Constrained", n, keys=keys, price=est,
                     flags=("QUOTE: cut length %d not in the read list (295, 320); quote it or cut a %d" % (length, p.Len),))
        else:
            self.Add("motion", "HIWIN MGN12HZ0C, %d mm rail + 1 block" % length, "MGN12HZ0C-%d-1" % length,
                     "Motion Constrained", n, keys=keys, flags=("QUOTE: no listed length at or over %d read" % length,))
        self.Add("motion", "Cut-length quote request, MGN12 %d mm (Motion Constrained cuts to order)" % length,
                 "NO_PN", "Motion Constrained", 1, "quote", keys=keys,
                 note="a quote, not a part: ask before ordering; its page says the rails can be custom cut",
                 flags=("QUOTE",))

    def Cut(self, parts):
        """Stock cut in house: pack the cut lengths into the stock length (first fit decreasing, 2 mm kerf). As
        designed: the part's stock pn. Cheaper: the cheapest stock of the same family that fits."""
        fam = OrderedDict()
        for k, p in parts.items():
            if p.Proc != "cut":
                continue
            bb = p.Solid.BoundBox
            fam.setdefault(p.Pn or "NO_PN", []).append((max(bb.XLength, bb.YLength, bb.ZLength), p))
        for pn, items in fam.items():
            pr, notes = self.B.Get(pn)
            keys = " ".join(p.Id for _, p in items)
            lens = [L_ for L_, _ in items]
            if pr is None or not pr.Len:
                self.Add("cut", "%s, %d cut pieces (%s)" % (items[0][1].Label, len(items), ", ".join("%.0f" % x for x in lens)),
                         pn, items[0][1].Vendor, len(items), keys=keys,
                         flags=("STOCK_LENGTH_UNKNOWN: give the stock pn of a length-priced item",), note=items[0][1].Note)
                continue
            n = Pack(lens, pr.Len)
            fams = [p_ for p_ in self.B.Vf.values() if p_.Len and p_.PriceV and Family(p_) == Family(pr)]
            best = None
            for alt in fams:
                if max(lens) > alt.Len:
                    continue
                c = Pack(lens, alt.Len) * alt.PriceV
                if best is None or c < best[0]:
                    best = (c, alt)
            cheap = None
            if best and best[1].Pn != pn:
                cheap = ("cut from %d x %s (%d mm)" % (Pack(lens, best[1].Len), best[1].Pn, best[1].Len), best[1].Pn,
                         round(best[0], 2), best[1].Source)
            self.Add("cut", "%s: %d pieces (%s) from %d x %d mm" % (items[0][1].Label, len(items),
                                                                     ", ".join("%.1f" % x for x in lens), n, pr.Len),
                     pn, pr.Vendor, n * pr.Pack, keys=keys, cheap=cheap)

    def Sheet(self, parts, holes):
        pem, taps = {}, {}
        for h in holes.values():
            if h.Op == "pem":
                pem.setdefault(h.Part, []).append(h.Pem[0] if h.Pem else "?")
            if h.Op == "tap":
                taps[h.Part] = taps.get(h.Part, 0) + 1
        sub = 0.0
        same = OrderedDict()
        for k, p in parts.items():
            if p.Proc not in ("laser", "bend"):
                continue
            same.setdefault((p.Pn or k, p.Stock, p.Mat), []).append(p)
        for (pn, stock, mat), ps in same.items():
            p = ps[0]
            t = {".040 in": 1.016, ".063 in": 1.6, ".060 in": 1.524, ".080 in": 2.032, ".090 in": 2.286,
                 ".125 in": 3.175, ".187 in": 4.75, ".250 in": 6.35}.get(stock)
            if t is None:
                self.Add("laser", p.Label, pn, "SendCutSend", len(ps), keys=" ".join(q.Id for q in ps),
                         flags=("STOCK_UNKNOWN: %s" % stock,))
                continue
            area = p.Solid.Volume / t / 100.0
            np_, nt = len(pem.get(p.Id, [])), taps.get(p.Id, 0)
            each = max(2.0, ScsRate.get(stock, 0.2) * area) + (3.0 if p.Proc == "bend" else 0.0) + PemEach * np_ + TapEach * nt
            est = Price(pn, "SendCutSend", p.Label, round(each, 2), basis="ESTIMATE",
                        source="ESTIMATE: SCS area model %.0f cm2 at $%.3f/cm2%s%s%s, not quoted (+-30 to 50 %%)" % (
                            area, ScsRate.get(stock, 0.2), ", bent +$3" if p.Proc == "bend" else "",
                            ", %d PEM at $%.2f" % (np_, PemEach) if np_ else "", ", %d taps at $%.2f" % (nt, TapEach) if nt else ""))
            self.Add("laser", "%s (%s %s)" % (p.Label, mat, stock), pn, "SendCutSend", len(ps), keys=" ".join(q.Id for q in ps),
                     price=est, flags=("QUOTE: upload the part file to SendCutSend (ask first)",))

    def Printed(self, parts):
        dens = {"PETG": 1.27, "PETG-CF": 1.30, "PLA": 1.24, "ASA": 1.07}
        fill, waste = 0.7, 1.08
        kg = OrderedDict()
        for k, p in parts.items():
            if p.Proc != "print":
                continue
            gr = p.Solid.Volume / 1000.0 * dens.get(p.Mat, 1.3) * fill * waste * getattr(p, "Qty", 1)
            kg[p.Mat] = kg.get(p.Mat, 0.0) + gr / 1000.0
            self.Add("printed", "%s (%.0f g)" % (p.Label, gr), p.Pn or p.Id, "in house", getattr(p, "Qty", 1),
                     keys=p.Id, price=Price(p.Pn, "in house", p.Label, 0.0, basis="IN_SPOOL",
                                            source="filament priced in the spool lines"))
        for mat, w in kg.items():
            pn = "B0FZV15GYR" if mat == "PETG-CF" else "NO_PN"
            self.Add("filament", "%s filament, 1 kg spools (%.2f kg at 70 %% fill and 8 %% waste)" % (mat, w), pn,
                     "Amazon", int(math.ceil(w - 1e-9)), "kg", note="no read listing for %s" % mat)

    def Fasteners(self, fasts, holes):
        use = OrderedDict()
        for f in fasts.values():
            key = (f.Size, f.Kind, int(round(f.L)), f.Pn or "")
            use.setdefault(key, []).append(f.Id)
        kitUsed = {}
        for (size, kind, L_, pn), ids in use.items():
            n = len(ids)
            lab = "%s %s x %d" % (size, kind.upper(), L_)
            kit = Kits.get(size)
            if pn:
                self.Add("fasteners", lab, pn, "", n, keys=" ".join(ids))
                continue
            pn2 = ScrewPn.get((size, kind, L_))
            inKit = kit and kind in kit[1] and kit[2][0] <= L_ <= kit[2][1]
            if pn2:
                cheap = ("from the %s kit %s (stock first)" % (size, kit[0]), kit[0], 0.0, "repo kit") if inKit else None
                self.Add("fasteners", lab, pn2, "McMaster-Carr", n, keys=" ".join(ids), cheap=cheap)
            elif inKit:
                kitUsed.setdefault(size, []).append("%d x %d" % (n, L_))
            else:
                self.Add("fasteners", lab + " (part number for this length not read)", "NO_PN", "McMaster-Carr", n,
                         keys=" ".join(ids), note="no read part number for %s %s x %d" % (size, kind, L_))
        ends = OrderedDict()
        for f in fasts.values():
            e = f.End[0] if f.End else ""
            if e in ("nut", "nylock"):
                ends[(f.Size, e, "")] = ends.get((f.Size, e, ""), 0) + 1
            elif e in ("insert", "pem"):
                h = holes.get(f.End[2])
                pn = (h.Insert[0] if e == "insert" and h and h.Insert else (h.Pem[0] if h and h.Pem else "?"))
                ends[(f.Size, e, pn)] = ends.get((f.Size, e, pn), 0) + 1
            elif e == "tnut":
                nut = f.End[3] if len(f.End) == 4 else ""
                ends[(f.Size, e, nut)] = ends.get((f.Size, e, nut), 0) + 1
            for w in f.Washers:
                ends[(f.Size, "washer", "")] = ends.get((f.Size, "washer", ""), 0) + 1
        for (size, e, pn), n in ends.items():
            if e in ("nut", "nylock", "washer"):
                kit = Kits.get(size)
                if e == "nylock":
                    self.Add("fasteners", "%s nylock nuts ISO 7040 (%d)" % (size, n), "NO_PN", "McMaster-Carr", n,
                             note="nylock part number not read")
                elif kit:
                    kitUsed.setdefault(size, []).append("%d %ss" % (n, e))
                else:
                    self.Add("fasteners", "%s %ss (%d)" % (size, e, n), "NO_PN", "", n, note="no kit read for %s" % size)
            elif e == "insert":
                self.Add("fasteners", "%s heat-set inserts %s (%d used)" % (size, pn, n), pn, "McMaster-Carr", n)
            elif e == "pem":
                self.Add("fasteners", "%s self-clinching nut %s pressed by SendCutSend (%d)" % (size, pn, n), pn,
                         "SendCutSend", n, price=Price(pn, "SendCutSend", pn, PemEach, basis="ESTIMATE",
                                                       source="ESTIMATE: per-insert price not published (https://sendcutsend.com/services/hardware/)"))
            elif e == "tnut":
                # M5 hammer-head only: roll-in and ball-spring nuts are loose in this rail
                self.Add("fasteners", "%s hammer-head T-nuts for the 2020 rail on hand (%d used)" % (size, n), pn or "NO_PN",
                         "Misumi" if pn.startswith("HNTAP") else "", n, note="no T-nut named in the joint",
                         flags=("candidate: thread length OWED (measure the kit nut)",) if pn.startswith("HNTAP") else ())
        for size, used in kitUsed.items():
            self.Add("fasteners", "%s socket head kit with nuts and washers (used: %s)" % (size, ", ".join(used)),
                     Kits[size][0], "Amazon", 1, "kit")

    def Shipping(self):
        tot = OrderedDict()
        for l_ in self.L:
            v = l_.d["vendor"]
            if l_.d["line_total"] != "" and v not in ("in house", ""):
                tot[v] = tot.get(v, 0.0) + float(l_.d["line_total"])
        for v, t in tot.items():
            if v == "SendCutSend":
                free = t >= ScsFreeShip
                self.Add("shipping", "Shipping, SendCutSend (free on orders of $39 or more; this order $%.2f)" % t, "NO_PN", v,
                         1, "order", price=Price("", v, "", 0.0 if free else None, basis="VENDOR" if free else "UNPRICED",
                                                 source=_vf(4)), note="shipping")
            elif v == "Motion Constrained":
                self.Add("shipping", "Shipping, Motion Constrained (free in the US)", "NO_PN", v, 1, "order",
                         price=Price("", v, "", 0.0, source=_vf(8)), note="shipping")
            else:
                self.Add("shipping", "Shipping, %s (order $%.2f): not read" % (v, t), "NO_PN", v, 1, "order",
                         note="shipping")

    # ------------------------------------------------------------------ output
    def Totals(self):
        tot = sum(float(l_.d["line_total"]) for l_ in self.L if l_.d["line_total"] != "")
        ch = sum(float(l_.d["cheap_line_total"]) for l_ in self.L if l_.d["cheap_line_total"] != "")
        unp = [l_.d["part"] for l_ in self.L if l_.d["price_basis"] == "UNPRICED"]
        nopn = [l_.d["part"] for l_ in self.L if "NO_PN" in l_.d["flags"] and l_.d["group"] != "shipping"]
        byb = OrderedDict()
        for l_ in self.L:
            if l_.d["line_total"] != "":
                byb[l_.d["price_basis"]] = byb.get(l_.d["price_basis"], 0.0) + float(l_.d["line_total"])
        fails = [l_.d["part"] + ": " + l_.d["flags"] for l_ in self.L if "FAIL:" in l_.d["flags"]]
        return dict(total=round(tot, 2), cheap=round(ch, 2), unpriced=unp, no_pn=nopn, by_basis=byb, fails=fails,
                    lines=len(self.L))

    def Write(self, csv_path, txt_path=None, json_path=None):
        with open(csv_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=Line.Fields)
            w.writeheader()
            for i, l_ in enumerate(self.L):
                l_.d["line"] = i + 1
                w.writerow(l_.d)
        T = self.Totals()
        if txt_path:
            L = ["X1 v2 BoM (x1_bom_lib): %d lines" % T["lines"],
                 "As designed $%.2f; cheaper options $%.2f (priced lines only)" % (T["total"], T["cheap"]),
                 "By price basis: " + ", ".join("%s $%.2f" % kv for kv in T["by_basis"].items()),
                 "UNPRICED lines: %d" % len(T["unpriced"])] + ["  - " + x for x in T["unpriced"]] + \
                ["Lines with no orderable part number (NO_PN): %d" % len(T["no_pn"])] + ["  - " + x for x in T["no_pn"]] + \
                ["BoM FAIL flags: %d" % len(T["fails"])] + ["  - " + x for x in T["fails"]]
            flagged = [l_ for l_ in self.L if l_.d["flags"]]
            L.append("Flagged lines: %d" % len(flagged))
            for l_ in flagged:
                L.append("  %3s %-60s %s" % (l_.d["line"], l_.d["part"][:60], l_.d["flags"][:160]))
            open(txt_path, "w", encoding="ascii", errors="replace").write("\n".join(L) + "\n")
        if json_path:
            json.dump(T, open(json_path, "w"), indent=1)
        return T


def Family(p):
    """Stock of one kind sold in several lengths: the description up to its length ('8 mm 303 shaft')."""
    m = re.match(r"^(.*?)[,\s]*\d+(\.\d+)?\s*(mm|ft|in)\s*$", p.Desc or "")
    return (p.Vendor, (m.group(1) if m else p.Desc or "").strip().lower())


def Pack(lengths, stock, kerf=2.0):
    """Stock pieces of length 'stock' to cut 'lengths' (first fit decreasing, kerf per cut)."""
    bins = []
    for L_ in sorted(lengths, reverse=True):
        if L_ > stock + 1e-9:
            return 10 ** 6
        for i, b in enumerate(bins):
            if b + kerf + L_ <= stock + 1e-9:
                bins[i] = b + kerf + L_
                break
        else:
            bins.append(L_)
    return len(bins)


def Diff(csv_path, ref_csv, out_txt=None):
    """Line-by-line difference against a reference BoM (this lib's CSV format). Lines match on
    the normalized part number, else on the part text; totals of both sides."""
    def Rows(p):
        out = []
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r.get("line") in ("TOTAL", "BYKIND", "UNPRICED"):
                continue
            tot = r.get("line_total") or ""
            out.append(dict(pn=(r.get("part_number") or "").strip(), part=(r.get("part") or "").strip(),
                            qty=r.get("order_qty") or r.get("qty") or "", total=float(tot) if tot not in ("", None) else None,
                            cheap=float(r["cheap_line_total"]) if r.get("cheap_line_total") not in ("", None) else None))
        return out

    def Key(r):
        pn = r["pn"]
        if pn and pn not in ("NO_PN", "generic", "kit", "generic kit", "in house"):
            return "pn:" + re.sub(r"\s+", "", pn.lower())
        return "part:" + re.sub(r"[^a-z0-9]+", " ", r["part"].lower()).strip()[:40]

    A, B = Rows(csv_path), Rows(ref_csv)
    ga, gb = OrderedDict(), OrderedDict()
    for r in A:
        ga.setdefault(Key(r), []).append(r)
    for r in B:
        gb.setdefault(Key(r), []).append(r)

    def S(rs):
        return sum(r["total"] for r in rs if r["total"] is not None)

    L = ["BoM diff: %s against %s" % (os.path.basename(csv_path), os.path.basename(ref_csv)),
         "Totals: this $%.2f, reference $%.2f, change $%+.2f" % (S(A), S(B), S(A) - S(B))]
    added = [k for k in ga if k not in gb]
    removed = [k for k in gb if k not in ga]
    changed = [k for k in ga if k in gb and abs(S(ga[k]) - S(gb[k])) > 0.005]
    L.append("Added (%d):" % len(added))
    for k in added:
        L.append("  + $%8.2f  %s  (%s)" % (S(ga[k]), ga[k][0]["part"][:70], k))
    L.append("Removed (%d):" % len(removed))
    for k in removed:
        L.append("  - $%8.2f  %s  (%s)" % (S(gb[k]), gb[k][0]["part"][:70], k))
    L.append("Changed price (%d):" % len(changed))
    for k in changed:
        L.append("  ~ $%8.2f -> $%8.2f  %s" % (S(gb[k]), S(ga[k]), ga[k][0]["part"][:70]))
    txt = "\n".join(L) + "\n"
    if out_txt:
        open(out_txt, "w", encoding="ascii", errors="replace").write(txt)
    return dict(this=S(A), ref=S(B), added=len(added), removed=len(removed), changed=len(changed))
