---
name: printable-parts
description: >
  This skill should be used when the user wants 3D-printable parts for a build: "make the STL files", "printable
  parts", "3D print the bracket", "servo mount", "I have a 3D printer", "give me the mounts", or after an install
  guide when the person asks how to hold the servos, speaker or electronics in place. It generates checked STL
  files sized for the build, and a print sheet page.
metadata:
  version: "0.4.0"
---

# Printable parts

Generate STL files for the parts that hold a body install together, sized from the build, and a print sheet that shows each outline.

## Ground rules

- The parts are designed and checked by a script, not printed or test-fitted. Say so every time.
- Hole and slot sizes are for typical parts. Tell the person to measure their own servo, rod and speaker, and to print one servo plate as a test first.
- Only the four parts below exist. Do not describe or promise other printable parts. For anything else, say it is not available yet.
- Legs, arms, grippers and servo joints are not made here: the mechanical-build skill designs those, with their own STL files and assembly guide.
- Where a bought part does the same job (a servo bracket, a speaker grille, a project-box tray), name it with a real listing as the alternative for people without a 3D printer.
- STL only. STEP files need a CAD engine this plugin does not include.

## The parts

| File | Print | What it does |
|---|---|---|
| `servo_plate.stl` | one per servo held flat | The servo drops through a slot and screws down by its ears. Corner holes bolt the plate to a lid, wall or frame. Servos on a toy's spine rod use the rod bracket from mechanical-build instead. |
| `rod_flange.stl` | 2 | Clamp the box lid from both sides where the threaded spine rod passes through, under its two nuts. |
| `speaker_ring.stl` | 1 | Holds the speaker against the fabric. Not needed when the install guide put the speaker in the base box: tell the person to skip it. |
| `electronics_tray.stl` | 1 | Screw-down points for the Pi Zero and the servo driver, strap slots for the power bank (the base-box design is Pi only). |

Every part is a flat plate with cut-outs, so it prints flat without supports.

## Workflow

### 1. Write the spec

```json
{"title": "Talking parrot: printable parts", "servos": 3, "rod_mm": 6, "speaker_mm": 28,
 "box_inner_mm": [180, 120], "bed_mm": 180, "clearance_mm": 0.3}
```

- `servos`: the number in the install guide.
- `rod_mm`, `speaker_mm`, `box_inner_mm`: from the install guide's parts list, or the person's own measurements.
- `bed_mm`: the shorter side of the person's printer bed. Ask if unknown. Use 180 as a cautious default and say so.
- `clearance_mm`: extra room added to holes and slots. 0.3 suits most printers.
- `only` (optional): the parts to make, for example `["servo_plate", "speaker_ring"]`. Use it for on-board builds (`build_onboard.py`): the electronics tray is laid out for the base-box design (Pi Zero, servo driver, power bank) and does not match the on-board deck plate, so leave it out there. Make the rod flange only when a rod or tube of 3 to 12 mm needs fixing to a plate.
- If none of the four parts suits the build (for example a plant waterer with no servo or speaker), say so instead of making parts that will not be used.

### 2. Generate

```bash
python3 scripts/make_parts.py spec.json parts_out
```

It needs numpy and scipy. For each part it prints the size, volume and two checks: the mesh is closed, and its volume matches the outline. A part that fails a check is not written.

- `TOO BIG FOR A ... BED`: tell the person, and suggest printing it in two halves or cutting it from thin plywood using the print sheet as a template.

### 3. Deliver

- Send the STL files to the person.
- Publish `parts_out/parts.html` as an artifact or web page when the session offers that, or send it as a file. It shows each outline, its dimensions, how many to print and starting print settings.
- In a full build the parts sheet becomes the "3D parts" tab of the all-in-one page. In the reply, call it a reference for whoever has a 3D printer.
- In the reply give: the part list with counts, anything too big for the bed, and the reminder to test-print one servo plate first.

## Part of a full build

When this page is one part of a full build, do not publish it on its own: build-anything puts all the pages into one all-in-one page and publishes that once.

## Additional resources

- `examples/amazon-parrot.json`: an example spec.
- `scripts/make_parts.py`: part generator and mesh checker.
