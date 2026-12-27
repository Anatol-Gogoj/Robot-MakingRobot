#!/usr/bin/env python3
"""Paste the shared panels (the Masks tab, issue #564) into both browser UIs.

The sources are ui/src/panels.css and ui/src/panels.js. Each page carries a copy of them between the markers
    <!-- RMR-PANELS:BEGIN -->  ...  <!-- RMR-PANELS:END -->
because a page must also work as a single file, opened from disk.

    python tools/sync_panels.py            write the sources into both pages
    python tools/sync_panels.py --check    exit 1 if a page does not carry them (used by the tests)

Edit the sources, never the text between the markers: the next run replaces it. A page that has no block yet gets it
just before its closing </body> tag. Each page keeps its own line endings, and --check ignores them, as
sync_runlog.py does.
"""
import argparse
import pathlib
import re
import sys

Root = pathlib.Path(__file__).resolve().parent.parent
Sources = Root / "ui" / "src"
Pages = [Root / "ui" / "RMR_Controller.html", Root / "ui" / "RMR_Touch.html"]
Begin, End = "<!-- RMR-PANELS:BEGIN -->", "<!-- RMR-PANELS:END -->"
BlockRe = re.compile(re.escape(Begin) + r".*?" + re.escape(End), re.S)


def Read(path):
    with path.open(encoding="utf-8", newline="") as f:      # newline="" keeps \r\n as \r\n
        return f.read()


def ToLf(text):
    return text.replace("\r\n", "\n")


def Block():
    """The text between the markers, with them, on LF."""
    css, js = (ToLf(Read(Sources / name)).strip("\n") for name in ("panels.css", "panels.js"))
    for name, text, tag in (("panels.css", css, "</style"), ("panels.js", js, "</script")):
        if tag in text.lower() or Begin in text or End in text:
            sys.exit(f"{name}: it contains {tag}> or a marker, which would end the block")
    return "\n".join([Begin, "<!-- Pasted by tools/sync_panels.py from ui/src/panels.css and ui/src/panels.js. Edit those files, not this copy. -->",
                      "<style>", css, "</style>", '<div id="pnDialog"></div>', "<script>", js, "</script>", End])


def Paste(html, block, name):
    """html with the block in it, in html's own line endings."""
    crlf = html.count("\r\n")
    eol = "\r\n" if crlf > html.count("\n") - crlf else "\n"
    block = block.replace("\n", eol)
    found = BlockRe.findall(html)
    if len(found) > 1:
        sys.exit(f"{name}: more than one RMR-PANELS block")
    if found:
        return html.replace(found[0], block)
    at = html.rfind("</body>")
    if at < 0:
        sys.exit(f"{name}: no RMR-PANELS block and no </body> to insert before")
    return html[:at] + block + eol + html[at:]


def Main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify only; exit 1 when a page differs from the sources")
    check = ap.parse_args().check
    block, bad = Block(), 0
    for page in Pages:
        html = Read(page)
        new = Paste(html, block, page.name)
        if ToLf(new) == ToLf(html):
            print(f"OK: {page.name} carries the panels of ui/src ({block.count(chr(10)) + 1} lines)")
        elif check:
            bad = 1
            print(f"DRIFT: {page.name} does not carry the panels of ui/src. Run python tools/sync_panels.py")
        else:
            with page.open("w", encoding="utf-8", newline="") as f:      # no platform translation
                f.write(new)
            print(f"{page.name}: panels written ({block.count(chr(10)) + 1} lines)")
    return bad


if __name__ == "__main__":
    sys.exit(Main())
