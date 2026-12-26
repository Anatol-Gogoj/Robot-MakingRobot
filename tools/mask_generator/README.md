# Mask generator

Turns the P and N stencil drawings of a device (DXF) into masks to print (STEP). It checks the drawings, shows P over N as
they lie on the device, and compares them with every design made before (issue #565).

**Today it builds on a trial frame.** The mask frame in this repo carries the storage features of the X1 tower, an earlier
concept. The plan for storage, X1P (ADR-0046), also needs four holes for its fork, and no mask with them is released. Masks made with it are for trying the tool, and their files end in `_NOT_FOR_PRINT`. A PC can use
another frame, see [The frame file](#the-frame-file).

## Making masks

1. Double-click `Mask Generator.cmd`. The PC needs FreeCAD 1.1 and nothing else.
2. Choose the P drawings, then the N drawings. A device may have several of each.
3. Type the name of the design, for example `demo`. The tool makes `demo-P` and `demo-N` of it.
4. Answer the questions. **Stop** ends the run at any point before the last ID, and then nothing is saved.
5. Look at the picture on the right before you build. It shows the device from above: blue is P, hatched red is N, the label ear
   is at the bottom. A mirrored drawing is easy to see here.
6. The tool builds and checks the masks in FreeCAD. This takes about a minute.
7. Get one ID for each mask from the lab's labeling app (class MASK) and type it in. The tool never makes up an ID, and it asks
   only after the masks are built.
8. The tool shows where the STEP files are and lists what is left: print, check the marks, assemble, label, add to the library.

The top of the two left tabs carries the marks, so P and N cannot be mixed up after printing: P or N on the front one, the
design's number and its revision on the rear one.

To try it, use `example/example_P.dxf` and `example/example_N.dxf`. They are invented. After that, `example_N_wider.dxf`
in place of the N shows how a changed drawing becomes a new revision. Keep real drawings out of this repository.

## What it asks

| The tool finds | You choose |
| --- | --- |
| Nothing like it | Nothing: it is a new design, revision 1 |
| The same shapes on the same frame | Use the mask that is there, print another one with a new ID, or stop |
| The same shapes, but the frame has changed | Print it on the new frame: same revision, new ID. The tool says whether the old masks still fit |
| The same name with other shapes | New revision, one more stencil of the set, or a new design under another name. With several stencils, the most similar design is offered first |
| The same shapes under another name | Use the design that is there, or stop |
| The same shapes moved, turned or mirrored | Put it back as it was, or go on because it is intended. A mirrored copy is often an export mistake. For a symmetric drawing the tool compares the rest of the set, and says when that fits better mirrored. When another drawing of the set is in its place already, only the wrong one is put back |
| P and N swapped, by the shapes in the library or, for a new design, by file names that end in the other letter | Exchange them, go on because it is intended, or stop |
| Only P or only N changed | That one becomes a new revision. The other keeps its revision and its mask |
| An earlier print failed or broke | The old ID is marked void or retired, and a new mask gets a new ID |

Drawings are compared by their shapes, within 0.05 mm. The order of the lines does not matter, nor whether an arc was saved as
short lines. They are compared with the library only, so an N that is a turned P raises no warning.

## Drawing rules

- ASCII DXF with lines, arcs, circles, polylines, ellipses or splines. The unit is in the file. The tool asks when it is
  missing, or when the openings would come out tiny or huge.
- The drawing's zero is the center of the mask. Up is the back of the machine, and the label ear is at the bottom, as seen from
  above.
- P and N use the same zero. The tool offers to center a set, and it always moves P and N together.
- Layers:

  | Layer | Meaning |
  | --- | --- |
  | `OPENINGS` (also `0`, `CUT`, `STENCIL`) | What the stencil lets through |
  | `REGISTRATION` (also `REG`, `MARKS`, `FIDUCIAL`) | Registration marks: cut, but not counted as devices |
  | `CONTACT` (also `CONTACTS`, `TABS`) | Contact tabs that the other polarity must not cover. Not cut |
  | `NOTES`, `TEXT`, `DIMENSIONS`, `FRAME`, `CONSTRUCTION` | Left out |

  The tool asks about any other layer. One exception: when the file has a single layer, its lines are the openings, whatever the
  layer is called. A layer that is switched off is left out. Hidden objects on a layer that is cut are refused.

| Check | Warns | Refuses |
| --- | --- | --- |
| Outlines | | open, crossing, touching or doubled lines |
| Loose piece inside an opening | | always |
| Farthest opening from the center | beyond r 33.3 | beyond r 34.5 (the head's pad) or r 36.4 (the CNT area) |
| Narrowest opening | under 1.0 mm | under 0.4 mm |
| Bridge between two openings | under 2.0 mm, or more than 20 times longer than wide | under 0.9 mm |
| Tongue held at one end: area / (neck width squared) | over 2.5 | over 6 |
| P and N | an opening without a partner, no free place or a covered tab for the contact | |

All limits are in `Limits` in `stencil_checks.py`. The radii are calculated and wait for a stamp test. The opening, bridge and
tongue limits are ASSUMED: no print stands behind them yet.

## What a mask must pass

`tools/build_filter_cartridge.py` builds the mask with the new stencil, and `tools/x1_tower_model.py` adds the storage features.
Only the openings and the marks differ from today's mask. Before the tool saves a STEP file:

- FreeCAD's own DXF reader must find the same lines at the same places as the tool's reader, within 0.2 % of the drawing's size.
- The frame must have its tabs, pin notches and fork holes, and must be the one that was recorded.
- The checks of `build_filter_cartridge.py` and `build_x1_tower.py` run on the new mask. Their text must match the recorded text
  of today's mask line by line, except for the lines about the stencil itself.
- The marks must lie on a free, flat part of the frame.
- The STEP file is read back, and its openings must match the drawing within 0.01 mm.

## The library folder

Designs and masks are kept in `RMR-mask-library` in your home folder, until the library on the Pi takes over (#564). Set the
variable `RMR_MASK_LIBRARY` or use `--library` for another folder. The tool refuses a folder inside a git checkout, because real
designs stay out of the repository. **Back this folder up.** Only the class
`MaskLibrary` in `mask_library.py` reads and writes it: `Save` enters a run, `Update` changes fields of one record, and `Change`
is the general change. Each writes one change. #564 uses the same class.

    library.json                  designs, masks and the change number, replaced in one step
    history.jsonl                 one line per change, only appended
    designs/<design>/r<n>/        drawing.dxf as given, preview.svg
    masks/<mask ID>/              the STEP file, frame.json, the frame file it was built with, and with
                                  Base "step" also frame.step
    frame.json                    optional: this PC's own mask frame

Lengths are in mm and paths use `/`. `library.json` holds `Format` (`rmr-mask-library`), `FormatVersion` (1), `Change`,
`Designs`, `Masks` and `Slots`. The generator writes `Slots` as an empty list and leaves its content to #564.

A design is one stencil, P or N. Its records have the key `Design` + `Revision`:

| Field | Meaning |
| --- | --- |
| `EntryId` | Random and made once, so that sending an entry twice does no harm |
| `Design`, `Number`, `Revision`, `Polarity` | `demo-P`, 1, 1, `P`. The name ends in its polarity, plus a digit when a set has several. The number is what fits on the mask |
| `Outlines`, `Marks` | Openings and registration marks as they are used, before `Shift`: closed outlines of `[x, y, bulge]`, as in a DXF polyline |
| `Contacts` | Contact zones, same form |
| `Shift` | `[dx, dy]` added to the drawing on the mask. Two masks line up only when their shifts agree |
| `MadeWith` | The other stencils of its set, `[[design, revision], ...]` |
| `Drawing` | What was done to the DXF: scale, the role of each layer, and a turn, mirror or move |
| `Dxf`, `DxfSha256`, `Preview`, `ToolVersion`, `Created`, `SentToPi` | `SentToPi` is null until #564 |

A mask that was made without this tool can have records too. `Outlines`, `Shift`, `Drawing`, `Dxf` and `Preview` of its design are
then null, and no drawing is compared with it.

A mask record has the key `Id`:

| Field | Meaning |
| --- | --- |
| `Id` | From the lab's labeling app: `YYYYMMDD-NNN-C`, C is a Damm check digit |
| `Design`, `Revision`, `Polarity`, `FrameName`, `FrameVersion` | What it is |
| `State` | `designed`, `printed`, `void` (the print failed) or `retired` (broken or worn) |
| `Place`, `Slot` | Where it is. Only #564 writes them. A retired mask can still lie in a slot |
| `Step`, `FrameFile`, `FrameStep` (only with `Base` `step`), `Note`, `CarrierId`, `InsertId`, `EntryId`, `ToolVersion`, `Created`, `SentToPi` | The two carrier fields are room for #562. The STEP file stays on the PC that made it, so on the Pi `Step` names a file that is not there |

Rules: a saved revision never changes, except for `SentToPi`. A name belongs to one polarity, and names that differ only in upper
and lower case are the same. IDs, void masks and design numbers are never used again. A history line has its change's number and a
random `ChangeId`. It is written before `library.json`, so a line with a higher number than the library's is a change that a crash
cut off. The next start or the next change adds an `Unfinished` line about it, and its number is not used again. Fields that the tool does not know
are kept.

## The frame file

The frame is everything of a mask except its openings. The tool takes `--frame <file>`, else `frame.json` in the library folder,
else `frame_x1_concept.json` in this folder.

| Field | Meaning |
| --- | --- |
| `Name`, `Version` | Saved with every mask. Raise `Version` with every change of the frame |
| `Base` | `x1`: today's mask with the X1 features. `lobe`: today's mask alone. `step`: a mask from the STEP file in `File`, print side down |
| `Settings`, `Storage` | Values that replace those in `build_filter_cartridge.py` and `x1_tower_interface.py` |
| `Cuts` | Extra round holes: `X`, `Y`, `Z0`, `Z1` and `R`, or `R0` and `R1` for a cone |
| `StorageFeatures` | Where to look for `tabs`, `pin notches` and `fork holes`: points that must be `Solid` or `Open`. A frame without all three is refused |
| `Marks` | Places and letter sizes for the polarity and for the design's number and revision, the material needed below them (`MinUnder`) and the distance to any hole or edge (`MinToEdge`). Text that does not fit is refused, not made smaller. Keep the marks off the ring from r 55.0 to 58.3, where the ejector feet land: in the repo's frame that leaves room for a number up to 9999 and a revision up to 99 |
| `Limits` | Values that replace those in `stencil_checks.py` |
| `OlderVersions` | `{"<name>/<version>": {"Fits": true, "Why": "..."}}`: whether masks on an older frame still fit the machine |
| `NotForPrint` | Why masks on this frame are not for the machine |

After a change, record the frame. This writes `<frame>.recorded.json` with a checksum of the frame file, the
frame's measurements and the text of the checks:

    python mask_generator.py --record-frame <frame file>

The tool refuses to record a changed frame under its old version, and refuses to build on a frame that differs from its record.
`About`, `NotForPrint` and `OlderVersions` may change without a new version. The `frame.json` kept with a mask holds its record
too, so `--frame masks/<mask ID>/frame.json` builds on that frame again.
With `Base` set to `step`, the checks of the cartridge still run, but they compare the mask with the generator's own head and
cartridge. Read the recorded text once by eye.

## Without the window, and the tests

    python mask_generator.py --console --p P.dxf --n N.dxf --name demo

Any Python 3.9 or later with numpy works. The tool looks for `freecadcmd` in the usual places; `RMR_FREECADCMD` names another one.

The tests are in `tests/`. Only `test_masks` needs FreeCAD, about a minute per mask:

    cd tests
    python -m unittest test_reader test_checks test_library test_flow test_window
    python -m unittest test_masks
