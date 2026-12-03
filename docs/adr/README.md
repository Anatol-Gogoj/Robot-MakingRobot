# ADR index

Durable design decisions for this repo, one file each. ADRs 0001 to 0006 carry handoff decisions 1, 3,
4, 5, 6, 7, 9, 10 and 11, first recorded in the session handoffs of August 2026. Those handoffs left the
repo in issue #129; each ADR gives the handoff decision number it came from, so older comments and notes
can still be traced. Decision 2 (`M112` needs a board reset) is `claude.md` gotcha 6. Decision 8 was a
one-off status note, 12 and 15 are bench-access and process rules kept outside the repo, and 13 and 14
belong to the unmerged PR #78 and travel with its redo.

ID | title | status | scope
---|---|---|---
0001 | Spin coater E-stop disarms the ODrive to IDLE; no commanded braking | Accepted | spincoater firmware, `kill()`
0002 | An existing spin-coater datum is never moved silently | Accepted | `spincoater.cpp` datum and homing
0003 | An unreadable `procedure_result` means unverified, not failed | Accepted | `spincoater.cpp` index search
0004 | No write passthrough to the ODrive from G-code | Accepted | M75x commands
0005 | The two HTML pages are the only UIs, and process parameters live in them | Accepted | `RMR_Controller.html`, `RMR_Touch.html`, G-code programs
0006 | Over Web Serial the Touch UI reconnects by itself and the Controller does not | Accepted | both UIs, serial transport
0008 | The control box is a 2020 frame in two modules, not off-the-shelf enclosures | Accepted; materials and sourcing superseded by 0009, width by 0018 | `docs/wiring` sheets 3 and 4, plate DXFs, `bom_frame.csv`
0009 | The control box is built from Amazon parts: shop-cut 6 mm-slot 2020, 1/16 in aluminum decks, acrylic walls, every metal part home-run to PE | Accepted; ground bar sourcing superseded by 0014 | `docs/wiring` sheets 3 and 4, `bom_frame.csv`
0010 | The control box layout lays the 24 V PSU flat and follows the CP-SAT packing study | Accepted, on the PSU mounting flat; PSU size and position superseded by 0018 | `docs/wiring` sheets 3 and 4, plate and panel DXFs
0011 | The lower bay is set by the lower wall's grommet, not by the tallest lower part | Accepted | `tools/draw_wiring.py` frame stack, `docs/wiring` sheets 3 and 4, plate and panel DXFs
0012 | A bent 5052 wall closes the 110 VAC compartment, and the 110 V door cable leaves through the back panel | Rejected by the owner; see 0013 | `tools/draw_wiring.py`, `docs/wiring` sheets 3 to 5, base plate, back panel and wall DXFs
0013 | No wall around the 110 VAC parts: the compartment is a zone of the lower deck | Accepted | `tools/draw_wiring.py`, `docs/wiring` sheets 3 and 4, base plate DXF, `bom_frame.csv`
0014 | The control box is drawn and bought for the parts actually ordered: a 12-way FB1, aluminum DIN rail, and the ground bars, PE blocks and copper power wire bought | Accepted (owner, 2026-11-28; #158 closed) | `tools/draw_wiring.py`, `tools/layout_study/`, `docs/wiring` sheets 1 to 3, the lower left panel DXF, `bom_frame.csv`
0015 | The box is held to the gantry by four spare cast brackets on its lower posts, and it comes out by lifting 38 mm and sliding forward under a raised middle member | Accepted (owner, 2026-11-28; #158 closed) | `tools/draw_wiring.py`, `tools/build_box_model.py`, `docs/wiring` sheets 4 and 5, the lower front and back panel DXFs, `bom_frame.csv`
0016 | The Pi sits at the operator panel on a 5 V PSU in the box, and the Mega runs on the Pi's USB | Accepted (issue #164); the screen's supply: proposed amendment 0020 | `tools/draw_wiring.py` sheets 1, 2A and 2B
0017 | The lid is closed before the spin coater spins above 120 RPM, and homing and index searches may run with it open | Accepted (owner rule, issue #191) | both UIs: the Spin Coater block, Start Spin, the Syringe block, lid tracking
0018 | The control box is 13.5 in wide, for the measured 24 V PSU (240 x 126 x 65) | Accepted (owner, issue #202) | `tools/draw_wiring.py`, `tools/layout_study/`, `docs/wiring` sheets 2A, 2B and 3 to 5, plate and panel DXFs, `bom_frame.csv`, `CAD/Control Box`
0019 | Lab-grade power wiring now: copper on every power branch and trunk fuses F3 at the PSU, with an NFPA 79 version on record | Accepted (owner, issue #205) | `tools/draw_wiring.py`, `tools/layout_study/`, `docs/wiring` sheets 1, 2A to 2C and 3, `bom_frame.csv`, `CAD/Control Box`
0020 | The operator panel's screen runs on 12 V from an isolated DC-DC on F1-3, standing on the upper deck behind cable slot 2 | Proposed (issue #220); amends 0016 | `tools/draw_wiring.py` sheets 1, 2A to 2D, 3 and 4, `tools/layout_study/`, `bom_frame.csv`, `CAD/Control Box`
0021 | The Pi's 5 V and the servos' supply are two isolated Mean Well DDR-30G-5 DIN-rail converters at the back of the 24 V row, the servos' set to 5.4 V, with 0V-S tied to star S | Proposed (issue #244); amends 0016 | `tools/draw_wiring.py` sheets 1, 2A to 2E, 3 and 4, `tools/layout_study/`, `bom_frame.csv`, `CAD/Control Box`
0022 | The eighth TB6600, for the U axis of the mask library elevator, stands on the drivers' rail with the other seven; a shield bar beside the motor duct replaces the shield clamp, and cable slot 1 moves behind the drivers' rail | Proposed (issue #264); U's cable route amended by #276 | `tools/draw_wiring.py` sheets 1, 2A to 2C, 2E, 3 and 4, the upper plate (revision B), `tools/layout_study/`, `tools/check_wiring_pins.py`, `tools/build_box_model.py`, `bom_frame.csv`, `CAD/Control Box`
0023 | A firmware gate in G0_G1 refuses any linear move whose straight path enters a keep-out zone (X, Y, Z and B in one slab test), and a bare G28 no longer homes C | Proposed (issue #274) | `docs/head/INTERFACE.md`, `tools/build_head_interface.py`, `CAD/16_head_interface/`; later `G0_G1.cpp`, `G28.cpp`, `Configuration.h`, `Configuration_adv.h`, both UIs
0024 | The storage towers are the S3 layout (library columns A and B coupled on a new U axis, C and D coupled on the I axis, prep towers on the box lid) with the K1 belt and 50:1 dry worm drive; bench test B1 gates printing any tower part | Accepted (owner, issue #275) | `tools/stowage_interface.py`, `tools/build_stowage_interface.py`, `docs/storage/INTERFACE.md`, `tools/build_belt_elevator.py`, `tools/build_mask_stowage.py`
0025 | The syringe stays tip-down and is not flipped; drip and air ingestion are stopped at the tip | Proposed (issue #265) | today's dispenser and D1+, the #243 tip cap (`tools/build_tip_cap.py`, `CAD/10_dispense/` (10-10)), both UIs' Syringe block, `G28.cpp`'s homing order, issues #102 and #34
0026 | The spin coater tracks its encoder frame apart from its datum: only an index search references the frame, the frame restarts below one turn after each search, and the datum is a sub-turn offset kept in EEPROM | Accepted (owner, issue #289); built in #45, #132, #80, #54 | `spincoater.{h,cpp}`, `M750.cpp`, `M751_M752.cpp`, `motor_power.cpp`, `settings.cpp`, the spin coater serial tokens both UIs parse
0027 | Logged sensors connect to a USB sensor hub; the Mega keeps only the signals the firmware acts on, and instruments with vendor software wait for the Pi | Proposed (issue #234) | `docs/sensors/SENSOR_HUB.md`, `pi-panel/99-rmr-serial.rules`; later the hub firmware, both UIs' Run Log, `pi-panel/rmr_bridge.py`; issues #235, #236, #238, #239, #240, #250
0028 | Each storage elevator pair is one rigid belt tower (one loop, one metal spine on profile rails), the towers are tied at their tops by a steel StorageTie, and rigid storage parts stay at x <= 253.5 over the control box's slide band | Proposed (issue #282); superseded in part by ADR-0030 | `tools/build_belt_elevator.py`, `CAD/15_storage_towers/`, `tools/stowage_interface.py` revision B, `tools/build_stowage_interface.py`, `docs/storage/INTERFACE.md`
0029 | Every cable that leaves the control box ends in an inline connector on a pigtail of about 300 mm, the lid keeps 4.4 mm over its screw heads for the lift-out, the sensor hub has a provisional slot on the logic rail, and Mega pins are granted through the control box lead | Proposed (issue #276) | `tools/draw_wiring.py`, `docs/wiring/interface.md`, `tools/check_wiring_pins.py`, `PIN_MAP.md`; later the sheets and the BoM (connectors, pigtails, the hub's block)
0030 | The storage towers take 44 masks and 42 cartridges (layout D1): 30T drive pulleys and a 20T library top idler shorten the turnarounds, the U and I drivers run at 0.5 A, and the towers' moves are capped at 20 mm/s | Proposed (issue #300); supersedes ADR-0028's capacities, pulleys and stall decision in part | `tools/build_belt_elevator.py`, `CAD/15_storage_towers/`, `tools/stowage_interface.py` revision C, `tools/build_stowage_interface.py`, `docs/storage/INTERFACE.md`
0031 | The control box's left wall keeps only the storage strip's cables (UL, ULM); the gantry, syringe block and spin coater cables leave by the right wall (UR) and the back (UB, LB), the operator panel's by the front (UF, LF), and the strip's beam cables land on pluggable blocks (P-UL) by UL | Proposed (issue #277); amends ADR-0010, ADR-0011, ADR-0016 and ADR-0022 where they place entries | `tools/draw_wiring.py`, `docs/wiring/` (every sheet, DXF and the BoM), `docs/wiring/interface.md`, `tools/layout_study/layout3b_build.json`, `tools/stowage_interface.py`, `tools/build_stowage_interface.py`, `docs/storage/INTERFACE.md`

Numbers: 0007 was skipped, and no ADR carries it. The next number is 0032.

Paths: the scope column gives each file's path today, so it follows the moves of issue #271 (owner,
2026-11-29). The ADR texts are dated records and keep the paths of their date.

Format: a title line, then `Status; Date; Scope`, then `Context`, `Decision`, `Rejected`,
`Consequences` and `Revisit if`, one line each. Add a new file for a new decision; do not edit an
accepted one except to mark it superseded.
