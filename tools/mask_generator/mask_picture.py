# P over N as they lie on the device, as a drawing list that the window and the SVG file share (issue 565). Seen from above
# on the substrate: right is right, up is the back of the machine, the label ear is at the bottom. Colors: Paul Tol,
# Bright, safe for color-blind readers; N is hatched as well, so the picture also works without color.

import math

import numpy as np

import outline_geometry as G

Blue, Red, Green, Yellow, Purple, Grey = "#4477AA", "#EE6677", "#228833", "#CCBB44", "#AA3377", "#BBBBBB"
Ink, Paper = "#222222", "#FFFFFF"
Colors = {"P": Blue, "N": Red}
R = 80.0                    # half the drawing's width, mm
Ears = (60.0, 180.0, 300.0)


def Scene(sets, limits, contacts=None, findings=(), title="", lines=()):
    """A list of shapes: ("circle", x, y, r, stroke, dash), ("area", points, fill, pattern, stroke), ("line", points, stroke,
    width), ("text", x, y, text, size, color, anchor). sets: {"P": [(name, outlines, marks)], "N": ...} after the shift."""
    s = []
    # the frame, only as a sketch: rim, three ball ears, label ear
    for a in Ears:
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        s.append(("area", np.array([(c * r - d * w, d * r + c * w) for r, w in ((55, -4.5), (66.5, -4.5), (66.5, 4.5), (55, 4.5))]),
                  "#F2F2F2", None, Grey))
    s.append(("area", np.array([(-7.25, -55), (-7.25, -72.5), (7.25, -72.5), (7.25, -55)]), "#F2F2F2", None, Ink))
    s.append(("circle", 0, 0, 56.0, Grey, None))
    s.append(("circle", 0, 0, 37.5, Ink, None))
    s.append(("circle", 0, 0, limits["RefuseR"], Purple, "4 2"))
    s.append(("circle", 0, 0, limits["WarnR"], Grey, "2 2"))
    s.append(("line", [(-3, 0), (3, 0)], Ink, 0.2))
    s.append(("line", [(0, -3), (0, 3)], Ink, 0.2))
    s.append(("text", 0, -64.5, "label", 3.6, Ink, "middle"))
    s.append(("text", 0, -68.8, "ear", 3.6, Ink, "middle"))
    s.append(("text", 0, 74.5, "back of the machine", 3.6, Ink, "middle"))
    s.append(("text", 0, -78.5, "front", 3.6, Ink, "middle"))
    for pol in ("P", "N"):
        for name, outlines, marks in sets.get(pol, []):
            for o in outlines:
                s.append(("area", G.Flatten(o, 0.02), Colors[pol], pol, Colors[pol]))
            for o in marks:
                s.append(("area", G.Flatten(o, 0.02), Colors[pol], None, Colors[pol]))
    for pol, zones in (contacts or {}).items():
        for name, outlines in zones:
            for o in outlines:
                s.append(("line", [tuple(q) for q in np.vstack([G.Flatten(o, 0.02), G.Flatten(o, 0.02)[:1]])], Ink, 0.3))
    for f in findings:
        if f.X is not None and f.Level != "note":
            s.append(("circle", f.X, f.Y, 2.5, Purple, None))
    y = 74.5
    if title:
        s.append(("text", -R + 2, y, title, 4.2, Ink, "start"))
    for pol in ("P", "N"):
        for name, _, _ in sets.get(pol, []):
            y -= 6.5
            s.append(("area", np.array([(-R + 2, y - 0.5), (-R + 7, y - 0.5), (-R + 7, y + 3.5), (-R + 2, y + 3.5)]), Colors[pol],
                      pol, Colors[pol]))
            s.append(("text", -R + 9, y, name, 3.6, Ink, "start"))
    for k, text in enumerate(lines):
        s.append(("text", -R + 2, -R + 3 + 5 * (len(lines) - 1 - k), text, 3.2, Ink, "start"))
    return s


def Escaped(text):
    return "".join({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}.get(c, c if ord(c) < 128 else "&#%d;" % ord(c))
                   for c in text)


def Svg(scene):
    """The scene as an SVG file's text."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="960" viewBox="%g %g %g %g">' % (-R, -R, 2 * R, 2 * R),
           '<defs><pattern id="N" width="2" height="2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<rect width="2" height="2" fill="%s" fill-opacity="0.25"/><line x1="0" y1="0" x2="0" y2="2" stroke="%s" '
           'stroke-width="0.8"/></pattern></defs>' % (Red, Red),
           '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (-R, -R, 2 * R, 2 * R, Paper)]
    for q in scene:
        if q[0] == "circle":
            out.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="none" stroke="%s" stroke-width="0.35"%s/>' % (
                q[1], -q[2], q[3], q[4], ' stroke-dasharray="%s"' % q[5] if q[5] else ""))
        elif q[0] == "area":
            fill = 'fill="url(#N)"' if q[3] == "N" else 'fill="%s"%s' % (q[2], ' fill-opacity="0.45"' if q[3] == "P" else "")
            out.append('<polygon points="%s" %s stroke="%s" stroke-width="0.35"/>' % (
                " ".join("%.3f,%.3f" % (x, -y) for x, y in q[1]), fill, q[4]))
        elif q[0] == "line":
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%g"/>' % (
                " ".join("%.3f,%.3f" % (x, -y) for x, y in q[1]), q[2], q[3]))
        else:
            out.append('<text x="%.3f" y="%.3f" font-family="Segoe UI, Arial, sans-serif" font-size="%g" fill="%s" '
                       'text-anchor="%s">%s</text>' % (q[1], -q[2], q[4], q[5], q[6], Escaped(q[3])))
    return "\n".join(out + ["</svg>"]) + "\n"


def Paint(canvas, scene):
    """Draw the scene on a Tk canvas, as large as it fits."""
    canvas.delete("all")
    w, h = max(canvas.winfo_width(), 50), max(canvas.winfo_height(), 50)
    k = min(w, h) / (2 * R)
    X, Y = (lambda x: w / 2 + x * k), (lambda y: h / 2 - y * k)
    for q in scene:
        if q[0] == "circle":
            canvas.create_oval(X(q[1] - q[3]), Y(q[2] + q[3]), X(q[1] + q[3]), Y(q[2] - q[3]), outline=q[4],
                               dash=(4, 3) if q[5] else None)
        elif q[0] == "area":
            pts = [v for x, y in q[1] for v in (X(x), Y(y))]
            canvas.create_polygon(pts, fill=q[2], outline=q[4], stipple={"P": "gray50", "N": "gray25"}.get(q[3], ""))
        elif q[0] == "line":
            canvas.create_line([v for x, y in q[1] for v in (X(x), Y(y))], fill=q[2])
        else:
            canvas.create_text(X(q[1]), Y(q[2]), text=q[3], fill=q[5], font=("Segoe UI", -max(9, int(q[4] * k))),
                               anchor={"middle": "s", "start": "sw", "end": "se"}[q[6]])
