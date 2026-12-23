# Enclosure: acrylic skin and tent (CAD group 17)

**State:** paused, not built. **Do not cut anything yet:** some measurements of the machine are missing ([`docs/enclosure/INTERFACE.md`](../../docs/enclosure/INTERFACE.md), section 14). **Open first:** `17-10_Enclosure_skin_v01_assembly.step` and `17-30_Tent_v01_assembly.step`.

| Files | What they are |
|---|---|
| `17-00` | the space the enclosure may use, and a check report |
| `17-10` | the skin: hard acrylic panels around the lower part of the machine |
| `17-10..._nest_sheet1` to `_nest_sheet8` | all panels laid out on eight sheets |
| `17-11` to `17-26` | the same panels, one file each. Cut the sheets or the single files, not both |
| `17-30` | the tent: soft film above the skin, with its cut patterns (`_patterns.pdf`) |
| `17-41`, `17-42` | the tent's printed air outlet |
| `17-43` | the tent's film panels. **PVC film: cut it with a knife, never on the laser.** Burning PVC gives off hydrogen chloride |

Panel names say where a panel sits: `F` front, `R` rear, `L` left, `C` center. The second letter is the place along that side, so `FR` is front right. `RL0` and `RL` are both rear left. A panel named `L` or `R` alone is the left or the right side.

Made by `tools/build_enclosure_interface.py`, `build_enclosure_skin.py` and `build_enclosure_tent.py`. Do not edit the files by hand.
