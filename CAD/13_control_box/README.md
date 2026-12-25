# Control box and operator panel (CAD group 13)

**State:** the operator panel is built. The control box is in assembly. **Open first:** `13-00_Control_box_blocks_v01.step` (box), `13-10_Operator_panel_v01.step` (panel).

These are block models. They show the space each part takes, not the wiring.

| You want | Open |
|---|---|
| the wiring diagrams, the plates and the cut files | [`docs/wiring/`](../../docs/wiring/README.md) |
| how the box goes together | [`docs/wiring/box_assembly_letter.pdf`](../../docs/wiring/box_assembly_letter.pdf) |
| how the operator panel goes together | [`docs/wiring/operator_panel_assembly_letter.pdf`](../../docs/wiring/operator_panel_assembly_letter.pdf) |
| the panel's prints | `13-11` (bracket), `13-12` and `13-13` (the two halves of the cradle) |
| the cover for the bare 24 V supply board | `13-20_PSU_cover_v01_FIT_ONLY_NOT_FOR_USE_assembly.step`. Prints: `13-21` (hood), `13-22` (terminal cover), `13-23` (hatch) |

- **The 24 V supply board can hold about 340 V DC, also for a time after unplugging. It stays unpowered until the final cover is screwed on, printed solid in a UL 94 V-0 material.** That cover does not exist yet: the board is not measured. `13-20` to `13-23` are a trial set for assumed sizes, to look at the fit with the cord out.
- Do not drill from `13-20`'s template yet: the holes move with the board's sizes. After measuring, edit `tools/psu_board.py` and run `tools/build_psu_cover.py` again.
- **Print `13-11` to `13-13` in PETG**, although their names say PLA (#444).
- The box model is older than the mains inlet and the five ground bars (#548). The drawings in `docs/wiring/` have them.

Made by `tools/build_box_model.py`, `tools/build_operator_panel.py` and `tools/build_psu_cover.py`. Do not edit the files by hand.
