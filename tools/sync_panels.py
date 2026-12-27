#!/usr/bin/env python3
"""Paste the shared panels (the Masks tab, issue #564, and the Plan tab, issue #566) into both browser UIs.

The sources are in ui/src. Each page carries a copy of them in two blocks:
    <!-- RMR-RUNPLAN:BEGIN -->  ...  <!-- RMR-RUNPLAN:END -->     run_plan.js
    <!-- RMR-PANELS:BEGIN -->  ...  <!-- RMR-PANELS:END -->       panels.css and panels.js
The first one stands in front of the Run Log's block: the Run Log draws an open device while the page loads, and takes its
P and N order from run_plan.js. Both are copies, because a page must also work as a single file, opened from disk.

    python tools/sync_panels.py            write the sources into both pages
    python tools/sync_panels.py --check    exit 1 if a page does not carry them (used by the tests)

Edit the sources, never the text between the markers: the next run replaces it. A page that has no block yet gets
the first one in front of the Run Log and the second one just before its closing </body> tag. Each page keeps its own line endings, and --check ignores them, as
sync_runlog.py does.
"""
import argparse
import pathlib
import re
import sys

Root = pathlib.Path(__file__).resolve().parent.parent
Sources = Root / "ui" / "src"
Pages = [Root / "ui" / "RMR_Controller.html", Root / "ui" / "RMR_Touch.html"]
RunLog = "<!-- RMR-RUNLOG:BEGIN -->"


def Markers(name):
    return f"<!-- {name}:BEGIN -->", f"<!-- {name}:END -->"


def Read(path):
    with path.open(encoding="utf-8", newline="") as f:      # newline="" keeps \r\n as \r\n
        return f.read()


def ToLf(text):
    return text.replace("\r\n", "\n")


def Source(name, tag):
    """A source file on LF. It must not hold anything that would end its block."""
    text = ToLf(Read(Sources / name)).strip("\n")
    if tag in text.lower() or re.search(r"<!-- RMR-[A-Z]+:(BEGIN|END) -->", text):
        sys.exit(f"{name}: it contains {tag}> or a marker, which would end the block")
    return text


def RunPlanBlock():
    """The text between the markers, with them, on LF."""
    begin, end = Markers("RMR-RUNPLAN")
    return "\n".join([begin, "<!-- Pasted by tools/sync_panels.py from ui/src/run_plan.js. Edit that file, not this copy. It must run before the Run Log. -->",
                      "<script>", Source("run_plan.js", "</script"), "</script>", end])


def PanelsBlock():
    begin, end = Markers("RMR-PANELS")
    return "\n".join([begin, "<!-- Pasted by tools/sync_panels.py from ui/src/panels.css and ui/src/panels.js. Edit those files, not this copy. -->",
                      "<style>", Source("panels.css", "</style"), "</style>", '<div id="pnDialog"></div>', "<script>", Source("panels.js", "</script"), "</script>", end])


def Paste(html, marker, block, before, name):
    """html with the block in it, in html's own line endings. before: the text that a new block goes in front of."""
    begin, end = Markers(marker)
    crlf = html.count("\r\n")
    eol = "\r\n" if crlf > html.count("\n") - crlf else "\n"
    block = block.replace("\n", eol)
    found = re.findall(re.escape(begin) + r".*?" + re.escape(end), html, re.S)
    if len(found) > 1:
        sys.exit(f"{name}: more than one {marker} block")
    if found:
        return html.replace(found[0], block)
    at = html.rfind(before)
    if at < 0:
        sys.exit(f"{name}: no {marker} block and no {before} to insert before")
    return html[:at] + block + eol + html[at:]


def Main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify only; exit 1 when a page differs from the sources")
    check = ap.parse_args().check
    plan, panels, bad = RunPlanBlock(), PanelsBlock(), 0
    for page in Pages:
        html = Read(page)
        new = Paste(Paste(html, "RMR-RUNPLAN", plan, RunLog, page.name), "RMR-PANELS", panels, "</body>", page.name)
        if ToLf(new).find("<!-- RMR-RUNPLAN:BEGIN -->") > ToLf(new).find(RunLog):
            sys.exit(f"{page.name}: the RMR-RUNPLAN block stands behind the Run Log. Move it in front of it.")
        size = plan.count("\n") + panels.count("\n") + 2
        if ToLf(new) == ToLf(html):
            print(f"OK: {page.name} carries the panels of ui/src ({size} lines)")
        elif check:
            bad = 1
            print(f"DRIFT: {page.name} does not carry the panels of ui/src. Run python tools/sync_panels.py")
        else:
            with page.open("w", encoding="utf-8", newline="") as f:      # no platform translation
                f.write(new)
            print(f"{page.name}: panels written ({size} lines)")
    return bad


if __name__ == "__main__":
    sys.exit(Main())
