# Head camera reader

`pi-panel/head_camera.py` turns pictures from the camera on the gantry head into two answers (issue #592):

- which mask tag is in the picture, and which way the mask lies
- whether the mask's stencil has debris or a moved edge

It sends no G-code, moves nothing and decides nothing about a mask. `pi-panel/mask_service.py` (#564) decides what a tag means.
The rules for a wrong tag or a dirty stencil are in #240.

**No real camera, tag, tape or light has been tried.** Everything here was tested on drawn pictures. The camera is not bought and the
Pi is not in service (#91).

## Reading the tag

`FindTag(picture, settings)` reads one picture. `HeadCamera(camera, settings, light).ReadTag()` takes up to `TagPictures` pictures.
Both give one of three results, with the fields of `Read` in `mask_service.py`:

| `Kind` | Meaning | `Text` | `Angle` |
|---|---|---|---|
| `tag` | One tag was read | What the code says, unchanged | Where the label ear points, 0 to 360 degrees |
| `no tag` | Every picture was good, but no tag can be read | Why | None |
| `no picture` | Error, timeout, wrong size, black, overexposed, one even gray, a part missing, or more than one tag in it. **Says nothing about the mask** | Why | None |

- **Angle:** counted counter-clockwise as seen from above, with 0 to the machine's right and 90 to its back. An ear that points to the front is
  at 270, as in the mask drawing.
- Each picture is read at full, half and a third of its size. If two sizes read different texts, or the picture shows two tags, the
  result is `no picture` at once. It is not `no tag`, because after that a person may type an ID.
- A code that is not 16 x 16 or does not have the lab's size is not taken as the tag. That also catches a wrong `MmPerPixel`.
- The reader does not check the ID or its check digit. The library does.
- A label that was pressed into its pocket turned by 90 degrees looks like a turned mask, and the library holds it. The angle tells the two apart: a
  turned mask is off by 120 or 240 degrees, a turned label by 90, 180 or 270.
- `Place` is where the tag was seen, in mm from the mask's center. The reader does not judge it. The caller can compare it with the ear's place.
- The code still reads when the camera's driver mirrors the picture, and the decoder does not say so. The angle is then 90 degrees off, so
  the library refuses every mask. Check this once on the desk with a printed word.

## Checking the stencil

`CheckStencil(shots, outlines, shift, settings, reference)`:

- `shots`: pictures of one mask, each with the place of the head axis on the machine, `(picture, [X, Y])`. One picture shows about 48 x 30 mm, so
  openings out to a radius of 36 mm need at least six. Neighbors must overlap by 2 mm, and each picture must show some of the stencil.
- `outlines`, `shift`: `Outlines` and `Marks` of the design record together, and its `Shift`.
- `reference`: pictures of the same mask when it was clean, taken from the same places. None for a mask that has none yet. Check a mask against
  its design alone before its pictures are kept as the clean ones, because debris in them is never reported later.

How it works:
1. All pictures together are lined up on the drawing by their edges. So a mask that lies up to `MaxShift` beside its place does not look like
   one with moved edges.
2. Each edge is measured against all the other edges, and each opening against the other openings. The lining up therefore does not
   hide an edge that has moved by itself. If the whole stencil has moved in its frame, only `Shift` shows it.
3. Cell by cell, each picture is compared with the clean picture from the same place, or with the drawing if there is none. This is done in the
   openings and in a band of `EdgeBand` around them. The gray of an opening comes from the clean picture too, so a film across a whole
   opening shows.

| `Kind` | Meaning |
|---|---|
| `hold` | Debris of 0.5 mm or more, or an edge that has moved by 0.3 mm or more |
| `log` | Only smaller findings, from 0.2 mm |
| `nothing seen` | No finding in the part that was checked. **Look at `Checked` too** |
| `not compared` | Nobody has checked this stencil: another stencil, too far from its place, too little contrast, no drawing, or no usable clean picture |
| `no picture` | A picture is missing or unusable. Says nothing about the mask |

`Checked` is the part of the stencil that was checked, 0 to 1, and `NotChecked` lists what is missing. `Text` is a sentence for the operator.

What it cannot see:
- **It never says that a mask is clean.** It sees only the top, and nothing below 0.2 mm. A particle of 70 um can already spoil a layer (#240).
- Debris that is as dark as the opening does not show, because the opening is a dark hole. Debris that is almost as dark is measured too
  small, above all in a blurred picture. Black residue shows only where it lies on the stencil.
- Without a clean picture, a film that covers every opening evenly does not show.
- When a picture shows only one edge, nothing tells a moved edge from a moved mask. `NotChecked` then lists it as `edge as a whole`.
- The place of an edge shorter than about 0.4 mm is not measured, but the pictures are still compared there.

What looks like debris or a moved edge and is not:
- something new below the mask that shows through an opening
- glare on the stencil, if there is no clean picture with the same glare
- a picture that is out of focus by about 0.2 mm, or a frame that is torn in the middle
- wrong gantry steps between two pictures. The limits assume that they stay well below 0.2 mm

## The camera and the light

`HeadCamera` needs an object with `Open()`, `Frame()` (waits for the next frame and returns 1280 x 800 gray levels) and `Close()`, and a function for the
light that is called with True and False. It drops the first `DropFrames` frames after the light goes on. If no picture has come after `Timeout`
seconds, the result is `no picture`, the light is switched off, and no new picture is started while the old one still hangs.
`LightFault` says why the light may still be on. The caller should show it, because it does not change the result.

`UsbCamera` is that object for a UVC camera on Linux: YUY2, manual exposure, fixed gain. It reads the settings back and gives `no picture` if
the camera did not take one. It has only been tested with a stand-in for the driver.

The head must stand still for each picture. The caller sees to that.

## Settings

Copy `pi-panel/head_camera_settings.example.json` and enter what was measured. **Every value in it is ASSUMED**, and `MaskCenter` is invented.
`CameraOffset` and `MmPerPixel` are the plan for a camera that is not drawn yet. Section 13 of `docs/head/INTERFACE.md` still describes the earlier one.
Machine X grows to the right and machine Y to the front. Lengths are in mm.

| Field | Meaning |
|---|---|
| `PictureSize`, `MmPerPixel`, `OpticalCenter` | Width and height in pixels, the scale at the mask, and the pixel on the lens axis |
| `PictureTurn` | Where the picture's right side points, in degrees as for `Angle` |
| `CameraOffset` | Machine X and Y from the head axis to the lens axis |
| `MaskCenter`, `MaskAngle` | Where the mask's center lies when it is photographed, and where its ear points. `MaskAngle` must be the `TagAngle` of the library's settings |
| `CodeToEar` | Degrees from the top of the code to the label ear. 180: the code stands upright for a person in front of the machine |
| `CodeSize`, `CodeSizeTolerance`, `TagPictures` | Width of the code, the allowed difference as a part of it, and pictures per reading |
| `Exposure`, `Gain`, `DropFrames`, `Timeout` | Exposure in 0.1 ms and gain as the driver counts them, frames to drop, and seconds per picture |
| `MinBright`, `MinSpread`, `MaxOverexposed` | What counts as a picture: gray level of its bright parts, distance between dark and bright, and the overexposed part |
| `OpeningsDark` | Whether an opening looks darker than the stencil |
| `MaxShift`, `MaxTurn` | How far the mask may lie from its place, in mm and degrees |
| `DebrisLog`, `DebrisHold`, `EdgeLog`, `EdgeHold` | The limits of #240 |
| `EdgeRun` | An edge counts as moved when more than this length of it has moved, or more than half of a shorter edge. Anything shorter is debris |
| `EdgeBand` | How far from an opening debris on the stencil still counts |
| `MinContrast`, `MinLikeness`, `MinLevels` | A difference that counts, as a part of the contrast between stencil and opening; how well the picture must fit the drawing, 0 to 1; and the least contrast, in gray levels |

## Packages

`pip install -r pi-panel/requirements-camera.txt`. The bridge does not need them. pip finds ready builds of all three for a 64-bit
Raspberry Pi OS with Python 3.11; none was run on a Pi.

| Package | License | Used for |
|---|---|---|
| `zxing-cpp` | Apache-2.0 | Reads the Data Matrix code |
| `opencv-python-headless` | Apache-2.0; its build also carries FFmpeg under the LGPL | Picture arithmetic and the USB camera |
| `numpy` | BSD-3-Clause | Arithmetic |

## Trying it

```bash
python -m unittest pi-panel/test_head_camera.py
```
```bash
python pi-panel/head_camera.py --settings <file> <picture> [<picture> ...]
```
The second command reads the tag in saved pictures. It is meant for the desk test of #240: a real tag on real tape under the amber light.
