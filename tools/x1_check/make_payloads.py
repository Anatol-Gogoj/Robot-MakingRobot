# Builds the checker's payload solids from the repo's own generator, tools/build_filter_cartridge.py (read, not run: its
# Main() is cut off, so no committed file is touched).
# Run: freecadcmd make_payloads.py   (from this folder). x1_check_lib.py calls Make() by itself when a file is missing or
# the generator has changed since (payloads/source.sha256).
# Writes payloads/Mask.brep       the lobe-hold mask with a SOLID stencil disc, fused with its balls, ear magnets and tag.
#                                 The real stencil only removes material inside the bore, so a gap to this solid is never
#                                 larger than to the real mask. Axis at the origin, bottom z 0, label ear at 270 deg.
#        payloads/Cartridge.brep  one cartridge (collar, body, plate), axis at the origin, bottom z 0.
import os, sys, hashlib
sys.dont_write_bytecode = True
import FreeCAD as App
import Part

Here = os.path.dirname(os.path.abspath(__file__))


def FindRepo(start=Here):
    """The repository root: the first folder above 'start' that holds tools/build_filter_cartridge.py."""
    d = start
    while not os.path.exists(os.path.join(d, "tools", "build_filter_cartridge.py")):
        up = os.path.dirname(d)
        if up == d:
            raise RuntimeError("no tools/build_filter_cartridge.py above %s: keep this folder inside the repository" % start)
        d = up
    return d


def Generator():
    """(path, text, fingerprint) of the mask and cartridge generator; line endings do not count."""
    gen = os.path.join(FindRepo(), "tools", "build_filter_cartridge.py")
    src = open(gen, encoding="utf-8").read()
    return gen, src, hashlib.sha256(src.encode("utf-8")).hexdigest()


def Fresh(out=None):
    out = out or os.path.join(Here, "payloads")
    if not all(os.path.exists(os.path.join(out, f)) for f in ("Mask.brep", "Cartridge.brep", "source.sha256")):
        return False
    return open(os.path.join(out, "source.sha256")).read().strip() == Generator()[2]


def Make(out=None):
    out = out or os.path.join(Here, "payloads")
    gen, src, mark = Generator()
    ns = {"__file__": gen, "__name__": "bfc"}
    exec(compile(src[:src.rfind("\nMain()")], gen, "exec"), ns)
    q = dict(ns["P"])
    q.update(ns["LobeVariant"])
    q.update(StencilPattern=None, OpenW=0.001, OpenH=0.001)
    parts, levels = ns["Build"](q)
    disc = Part.makeCylinder(q["FrameID"] / 2 + 0.2, q["StencilT"], App.Vector(0, 0, 0))
    mask = parts["Mask"].fuse([disc] + [parts[k] for k in parts if k.startswith(("MaskBall", "EarMagnet")) or k == "LabelTag"])
    mask = mask.removeSplitter()
    cart = parts["Collar"].fuse([parts["Body"], parts["Plate"]]).removeSplitter()
    cart.translate(App.Vector(0, 0, -levels["CartridgeBottom"]))
    os.makedirs(out, exist_ok=True)
    mask.exportBrep(os.path.join(out, "Mask.brep"))
    cart.exportBrep(os.path.join(out, "Cartridge.brep"))
    open(os.path.join(out, "source.sha256"), "w").write(mark + "\n")
    return mask, cart


if os.path.basename(sys.argv[-1]) == "make_payloads.py":
    M, C = Make()
    print("Mask %.2f mm3, Cartridge %.2f mm3 written to payloads/" % (M.Volume, C.Volume))
    sys.stdout.flush()
    os._exit(0)
