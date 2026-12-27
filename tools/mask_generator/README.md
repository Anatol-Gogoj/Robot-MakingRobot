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
8. The tool shows where the STEP files are and lists what is left: print, check the marks, assemble, label, put into a slot.
9. If this PC knows the Pi's address, the tool offers to send the new designs and masks to
   [the library on the Pi](#the-library-on-the-pi). Send them before you put a mask into a slot.

The top of the two left tabs carries the marks, so P and N cannot be mixed up after printing: P or N on the front one, the
design's number and its revision on the rear one.

To try it, use `example/example_P.dxf` and `example/example_N.dxf`. They are invented. Use a scratch library for that, with
`--library <empty folder>`, because names and numbers in the real one are never free again. After that, `example_N_wider.dxf`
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

## The library on the Pi

The Pi at the machine keeps the machine's own library ([its guide](../../pi-panel/README.md#the-mask-library)). The tool sends it the
designs, with their drawings and pictures, and the masks. It was tried with the bridge on a PC, not on a Pi yet.

**Never enter a mask by hand on the Masks tab if this tool made it.** The Pi then refuses the tool's design later, and its drawing
never gets there.

- **Set the address once.** Click **Send to the Pi** at the end of a set, or run `python mask_generator.py --send`. The tool asks for the
  Pi's name or number in the network: the control page's address without `http://`, and without the `:` and what comes after it. Only if the
  bridge's port is not 8765, add `:` and that port. The address is saved when a library has
  answered there. It is kept in `pi.json` in the library folder, never in this repository. `--pi <address>` uses another one for one run. To
  change it, delete `pi.json`.
- **When to send.** The tool asks after every set. The window also asks before a set, when something is not on the Pi yet. **Say "Send" only
  while no run is under way**, because the Pi's bridge does nothing else while it reads a drawing. "Not now" loses nothing, and the tool
  asks again. But until the records are there, another PC can take the same name, number or ID, so do not wait for days.
- **Before a set**, the tool copies what the Pi has and this PC lacks. So it also compares your drawings with designs from other PCs, and
  it does not give a name, a number or an ID out twice. It looks again right before it builds. When another design has arrived by then, it
  compares again and repeats its questions. When the Pi is away, the tool still holds back the names, numbers and IDs that it knew to clash.
- **Masks on a trial frame** are not sent unless you choose it, because their IDs and the numbers of their designs can never be used again.
  When nothing else is left to send, the window only names them at its start and does not ask.
- **Names** of new designs have up to 22 letters, or 20 when a set has several P or several N, because the Pi takes 24 with the polarity.

| What you see | What it means |
| --- | --- |
| "The library on the Pi does not answer" | You can go on. Everything stays on this PC, and the tool offers it again. A name or a number that you give now may be taken on the Pi |
| "... are two records that cannot stand side by side" | Two PCs gave the same name or number to different designs, usually while the Pi was away. The tool shows both and changes neither. The Pi keeps its own. The design on this PC and its masks cannot go there, and **the tool cannot repair this**: the number is in the plastic, and the same drawing does not get a second name. Keep these masks out of the machine, and report it with the text that the tool shows. Other drawings of that name need a new name, and the tool asks for it |
| "Two different masks have the ID ..." | The same for an ID. Give the drawings to the tool again, choose "An earlier print failed", and print the mask with a new ID. The void one then stays on this PC only |
| "The Pi asks before it takes this", and "That is this design itself" | A new revision has the same openings at another place on the mask, for example after a set was centered again. Send it |
| "The Pi asks before it takes this" without that, or "The Pi has the shapes ... already" | The same drawing is there under another name. Leave it on this PC, unless you want both |
| "The Pi refused ..." | The reason follows. Nothing was changed, and the record stays on this PC |
| "... its frame file is missing" | `frame.json` is gone from the mask's folder in the library. Put it back, from your backup for example |
| "... its drawing file was changed after the masks were built" | Somebody edited `drawing.dxf` in the library folder. Put the old file back |
| "... larger than the Pi takes" | The drawing has too many points for one message, 4 MB. It stays on this PC |
| "... one of them needs an update" | The tool and the Pi's software do not fit together. Update both from this repository |
| "What the Pi has could not be taken over" | A record on the Pi is damaged. You can go on as if the Pi was away. Report the text |
| "... is not here. It must come from the PC that made it" | This PC has only a copy of the design. Open the tool on the other PC and send it from there |
| "... were on the Pi before and are missing there now" | The Pi was restored from an older backup. Send them again |
| "Mask ... is void on this PC, but not on the Pi" | Mark it on the Masks tab too. The tool never changes a mask that the Pi has |

After sending, the Pi knows the mask but not where it lies. Print and assemble it, put it into a slot and say so on the Masks tab.

## The library folder

Designs and masks are kept in `RMR-mask-library` in your home folder. This is the PC's own library. The machine uses the one on the Pi. Set the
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
    pi.json                       the address of the Pi, once it is set
    pi_held.json                  names, numbers and IDs that clash with the Pi, for runs without it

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
| `Dxf`, `DxfSha256`, `Preview`, `ToolVersion`, `Created`, `SentToPi` | `SentToPi` is when the record arrived on the Pi, the same on both sides, or null. In a copy from the Pi, `Dxf` and `Preview` are null, because the files are not on this PC |

A mask that was made without this tool can have records too. `Outlines`, `Shift`, `Drawing`, `Dxf`, `DxfSha256` and `Preview` of its design
are then null, and no drawing is compared with it.

A mask record has the key `Id`:

| Field | Meaning |
| --- | --- |
| `Id` | From the lab's labeling app: `YYYYMMDD-NNN-C`, C is a Damm check digit |
| `Design`, `Revision`, `Polarity`, `FrameName`, `FrameVersion` | What it is |
| `State` | `designed`, `printed`, `void` (the print failed) or `retired` (broken or worn) |
| `Place`, `Slot` | Where it is. Only the Pi decides that, and the tool copies it, as it does `State`. A retired mask can still lie in a slot |
| `Step`, `FrameFile`, `FrameStep` (only with `Base` `step`), `Note`, `CarrierId`, `InsertId`, `EntryId`, `ToolVersion`, `Created`, `SentToPi` | The two carrier fields are room for #562. The STEP file stays on the PC that made it, so on the Pi `Step` names a file that is not there. In a copy from the Pi, `Step`, `FrameFile` and `FrameStep` are null |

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

With `--console`, the tool sends only after a set. `--send` sends what is not on the Pi yet and stops; it ends with 0 when nothing is left,
with 1 when something is, and with 2 or 3 after a problem. `--pi <address>` is the Pi's address for this run.

Any Python 3.9 or later with numpy works. The tool looks for `freecadcmd` in the usual places; `RMR_FREECADCMD` names another one.

The tests are in `tests/`. Only `test_masks` needs FreeCAD, about a minute per mask. `test_bridge` sends to the real bridge on this PC,
without a serial port. It takes a minute and is skipped without the packages in `pi-panel/requirements.txt`:

    cd tests
    python -m unittest test_reader test_checks test_library test_flow test_window test_pi
    python -m unittest test_bridge
    python -m unittest test_masks
