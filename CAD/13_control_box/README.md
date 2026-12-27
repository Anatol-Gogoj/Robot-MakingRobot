# Control box and operator panel (CAD group 13)

**State:** the operator panel is built. The control box is in assembly. **Open first:** `13-00_Control_box_blocks_v01.step` (box), `13-10_Operator_panel_v01.step` (panel).

These are block models. They show the space each part takes, not the wiring.

| You want | Open |
|---|---|
| the wiring diagrams, the plates and the cut files | [`docs/wiring/`](../../docs/wiring/README.md) |
| how the box goes together | [`docs/wiring/box_assembly_letter.pdf`](../../docs/wiring/box_assembly_letter.pdf) |
| how the operator panel goes together | [`docs/wiring/operator_panel_assembly_letter.pdf`](../../docs/wiring/operator_panel_assembly_letter.pdf) |
| the panel's prints | `13-11` (bracket), `13-12` and `13-13` (the two halves of the cradle) |
| the panel's sliding mount, **not for cutting yet** | `13-30_Operator_panel_mount_v01.step`; its plug carrier, a print, is `13-31`; what is assumed: `13-30_Operator_panel_mount_v01_checks.txt` (#438) |

- **Print `13-11` to `13-13` in PETG**, although their names say PLA (#444).
- The box model is older than the mains inlet and the five ground bars (#548). The drawings in `docs/wiring/` have them.

Made by `tools/build_box_model.py`, `tools/build_operator_panel.py` and `tools/build_panel_mount.py`. Do not edit the files by hand.
