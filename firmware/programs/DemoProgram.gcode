; ============================================
; RMR Demo Program
;
; DO NOT RUN until the syringe stands at its new place (issue #583) and the
; press heights below are set again from a taped height (issue #572): the Z
; column meets the syringe's shelf, and the press goes below the chuck.
;
; The syringe hangs over the chuck, so Y goes in and out under it at Z75 and Z
; rises to 0 only with Y at the rear (#539), as in the Stamp block of the pages.
; G28 homes the syringe up (B0) and nothing here lowers it.
;
; Pick-and-place cycle: left filters → spincoater → dispose,
;                       right filters → spincoater → dispose
;
; M400 is used before every servo/dwell command to drain
; the motion planner queue — ensures moves complete before
; the servo fires. Without M400, M280 executes immediately
; when parsed, not when the planner finishes preceding G1s.
; ============================================

; --- PreDemo: Home all axes ---
G28                       ; home X Y Z B (Z → lid → Y → B → gripper → X); not the towers or C (#393)

; --- Hover over left filters ---
G1 Z0 F3000
G1 X607 F24000
G1 Y143 F24000
M400                      ; wait for XY move to complete
M280 P0 S170              ; gripper open
; (no filter feed advance: A is the cartridge tower since #393 and moves only after G28 A and M758 A)

; --- Grab left filter ---
G1 Z41 F3000
M400                      ; wait for Z descent to complete
M280 P0 S90               ; gripper close

; --- Raise grippers & move to safe area ---
G1 Z0 F3000
G1 Y0 F24000

; --- Go to the spincoater, under the raised syringe ---
G1 Y0 F24000
G1 X117 F24000
G1 Z75 F3000              ; below the raised syringe, above the spincoater
G1 Y24 F24000

; --- Press filter onto spincoater ---
G1 Z150 F3000             ; fast approach
G1 Z180 F300              ; slow press
M400                      ; wait for press to complete
G4 P2000                  ; hold 2s for filter to adhere

; --- Release & dispose used filter ---
G1 Z75 F3000              ; up, still below the raised syringe
G1 Y0 F24000              ; out from under the syringe
G1 Z0 F3000               ; only now up to the safe height
G1 X674 F24000
G1 Z15 F3000
M400                      ; wait for Z to settle
M280 P0 S170              ; gripper open
G1 Z0 F3000

; --- Hover over right filters ---
M400                      ; ensure Z raise complete
M280 P0 S170              ; gripper open (confirm)
G1 Z0 F3000
G1 X747 F24000
G1 Y143 F24000
; (no filter feed advance: A is the cartridge tower since #393 and moves only after G28 A and M758 A)

; --- Grab right filter ---
G1 Z43 F3000
M400                      ; wait for Z descent to complete
M280 P0 S90               ; gripper close

; --- Raise grippers & move to safe area ---
G1 Z0 F3000
G1 Y0 F24000

; --- Go to the spincoater, under the raised syringe ---
G1 Y0 F24000
G1 X117 F24000
G1 Z75 F3000              ; below the raised syringe, above the spincoater
G1 Y24 F24000

; --- Press filter onto spincoater ---
G1 Z150 F3000             ; fast approach
G1 Z180 F300              ; slow press
M400                      ; wait for press to complete
G4 P2000                  ; hold 2s for filter to adhere

; --- Release & dispose used filter ---
G1 Z75 F3000              ; up, still below the raised syringe
G1 Y0 F24000              ; out from under the syringe
G1 Z0 F3000               ; only now up to the safe height
G1 X674 F24000
G1 Z15 F3000
M400                      ; wait for Z to settle
M280 P0 S170              ; gripper open
G4 P500                   ; hold for servo travel
G1 Z0 F3000

; --- Return to pseudo home ---
G1 Z0 F3000
G1 Y0 F24000
G1 X650 F24000

; ============================================
; Program complete
; ============================================
