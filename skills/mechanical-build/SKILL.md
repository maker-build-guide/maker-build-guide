---
name: mechanical-build
description: >
  This skill should be used when a build has parts that servos move and the person needs the mechanics, not only the
  wiring: "walking robot", "four-legged robot", "spider robot", "quadruped", "robot arm", "gripper", "claw", "legs",
  "joints", "how does the servo connect to the leg", "how do I mount the servo", "servo bracket", "mechanical design",
  "how do I build the body", "what holds it together", or any build-anything request with a servo-driven leg, arm,
  jaw or lever, including ones no ready design covers: "six-legged robot", "hexapod", "pan-tilt", "camera mount that
  turns", "turntable", "wings that flap", "tail that wags", "eight-legged robot". It designs the moving parts the way real hobby robots are built (solid printed parts, screws, servo
  horns), checks them, and builds the Mechanics page: every bracket, joint and screw in 3D, step by step, then the
  joints moving, with printable STL files and ready-made parts to buy instead.
metadata:
  version: "0.2.0"
---

# Mechanical build

Design the moving parts of a build as solid parts, check them, and build the Mechanics page: a 3D assembly guide that shows, one step at a time, how each servo is held, how its horn joins the part it moves, which screw goes where, and how the finished joints move. It also writes one STL file per printed part and lists ready-made parts to buy instead of printing.

## Ground rules

- **Solid construction only.** Nothing that carries load or moves is ever made of paper, cardboard, foam board, rubber bands, glue sticks, hot glue alone, tape, craft or lolly sticks, straws, wire ties used as hinges, or thin sheet plastic. Parts are printed PETG or PLA+, or bought plates and brackets (acrylic, aluminium, plywood), joined with screws, standoffs and lock nuts. Say no to a flimsy shortcut even when asked for "something quick": offer a ready-made kit instead.
- **Joints are built the way real hobby robots build them**, and the page says so step by step:
  - the servo drops through a slot and is held by the two mounting screws from its own bag, through its ears;
  - the servo's horn lies in a pocket of the part it moves, pulled in by two M2 x 6 mm self-tapping screws that pass through a slot in the part and cut their thread in the horn's own holes;
  - the horn goes onto the servo shaft only after the servo has been set to 90 degrees, and is fixed with the horn's own centre screw through a hole in the part.
  Never describe a joint as glued, taped, press-fitted only or "attached to the servo" without saying how.
- **Software-checked, not printed.** The parts are designed and checked by a script; nobody has printed them. Say so every time, and tell the person to print the small fit test piece first.
- **Every servo build gets real mechanics.** Use a ready design below when one fits; for anything else put the build together from the building blocks (`"kind": "custom"`, see "Anything else: the building blocks"): six or eight legs, a pan-tilt head, a turntable, wings, tails, waving arms, a flat arm with two or three joints, several of these on one plate. What the blocks cannot make yet (see Limits): wheels with steering, gears, belts, sliding rails, push-rod linkages, a gripper on a custom chain, bigger servos. For those say it is not available as printable parts yet and offer a ready-made kit or bracket found by web search. Never describe a mechanism in prose that the script did not build, and never promise STL files this script does not write.
- **Nobody needs to own a 3D printer.** Many people have none. Ask once if it is not known, and for every build give both ways round it, in the reply and on the parts list:
  1. **Have the same parts printed.** The STL files can be uploaded to an online 3D printing service or taken to a library or makerspace (PETG, PLA+ or nylon). The parts then match the Mechanics tab exactly, so this is the way to recommend when the person wants the build as designed.
  2. **Buy it ready-made.** Find by web search one or two real listings for a kit or bracket that replaces the printed parts (the script prints what to look for under READY-MADE) and name them. A kit has its own sizes: say that its leaflet replaces the mechanical steps. Many kits (walking-robot kits above all) come with their own control board and code: say so, and that the person can use those or keep this build's wiring and code; either way every servo is set to 90 degrees before its horn goes on.
- Micro servos only: MG90S (metal gears, the default) or SG90. Bigger servos are not available yet.

## The ready designs

| `kind` | What it is | Servos | Printed parts |
|---|---|---|---|
| `walker4` | A four-legged walker: each leg has a hip that swings it forward and back and a knee that lifts it. A deck on standoffs carries the electronics and battery. With `"gripper": true` a claw hangs under the front of the body, close to the ground, to pick up and carry something light. | 8, or 9 with the gripper | body plate, 4 hip brackets (2 + 2 mirror), 4 legs, deck (and the gripper's two parts) |
| `arm` | A small robot arm on a board: base turn, shoulder, elbow, and a gripper. | 4 | base, shoulder bracket, upper arm, forearm, gripper body, moving jaw |
| `gripper` | A claw: one jaw fixed, one moved by a servo. Bolts onto any build with two M3 screws. | 1 | gripper body, moving jaw |
| `joint` | One servo in a bracket with one arm on its horn: a lever, a flap, a pointer, a latch, a jaw. The bracket bolts down flat, or (`"mount": "rod"`) clamps onto an M6 threaded rod between two nuts: the spine of a toy or puppet, where the printed arm reaches into the beak, jaw or wing it moves. `"count"` makes up to six. | 1 to 6 | one bracket and one arm per servo |

Every build also gets a fit test piece (one servo slot and one horn pocket) to print first.

## Workflow

### 1. Write the spec

Start from the closest file in `examples/`.

```json
{"title": "Four-legged walker: mechanics", "kind": "walker4", "servo": "mg90s", "leg_mm": 60, "payload_g": 200,
 "bed_mm": 180, "clearance_mm": 0.3, "material": "PETG",
 "names": {"hip_fl": "Front left hip (channel 0)", "knee_fl": "Front left knee (channel 1)"}}
```

- `deck_mm` (walker4 and custom builds on legs): `[width, length]` of the deck plate when the electronics need more room than the plate under it, 60 to 200 each; a long deck gets its cable-tie slots near its ends. It must fit the printer bed.
- `kind`: one of the four ready designs, or `custom`. `servo`: `mg90s` or `sg90`.
- Sizes, in mm: `leg_mm` 50 to 90 (walker4); `upper_mm` and `fore_mm` 45 to 90, `finger_mm` 40 to 80 (arm); `finger_mm` (gripper); `link_mm` 25 to 150 (joint).
- `payload_g`: for a walker, the weight of everything on the deck (board, driver, battery, wires): add them up from the parts list, do not guess low. For an arm, what the gripper should lift. For a joint, the load at the arm's tip.
- `motion` (optional): what the finished view plays, written to match the starter code: `{"period": 8, "keys": {"yaw": [[0, 0], [1.2, 45], [3, 45], [8, 0]], "grip": [[0, 22], [2.5, -22], [8, 22]]}}`, seconds from 0 to the period, degrees as the page's sliders count them (the sign that the joint's "+ does" line describes), each within its checked range. Without it, the walker plays the starter code's trot (diagonal legs together, 15 degrees of hip swing, knees lifting 0 to 20 degrees during the swing, 1.6 steps a second), an arm picks up on its left and puts down on its right, and a gripper opens, closes and holds. Give `motion` whenever the code does something else, so the preview shows what the build will really do.
- Walker with a claw: `"gripper": true`, `"finger_mm"` (40 to 80) and `"carry_g"` (what it carries, up to 60). The claw hangs under the body, so the legs must be longer: start at `leg_mm` 64 and follow the script if it asks for more.
- Joints for a toy on a spine rod: `"mount": "rod"`, `"rod_mm": 6` (or 8), `"shaft": "across"` (the servo's shaft level, for a beak, jaw, wing or lid that swings up and down) or `"along"` (shaft upright, for a head or tail that turns side to side), `"count"`: the number of servos, and `"link_mm"`: one arm length, or a list with one per servo (`[60, 100, 100]`). A build that needs both `across` and `along` joints is not covered by one page yet: build the page for the larger group and say the other bracket prints from the same files with `"shaft"` changed.
- `bed_mm`: the shorter side of the person's printer bed. Use 180 when unknown and say so.
- `clearance_mm`: room added round the servo and the horn, 0.1 to 0.6. Start at 0.3. Change it by 0.1 when the person reports the test piece tight or loose.
- `names` (optional): what the wiring guide calls each servo, so both pages use the same words. Joint ids: `hip_fl`, `knee_fl`, `hip_fr`, `knee_fr`, `hip_rl`, `knee_rl`, `hip_rr`, `knee_rr` (walker4); `yaw`, `shoulder`, `elbow`, `grip` (arm); `grip` (gripper); `joint` (joint).

### Anything else: the building blocks

When no ready design fits, describe the build as a base plate with servos in it, and on each servo a chain of parts. The script uses the same checked servo slot, horn pocket and screws as the ready designs, writes the steps, and runs the same checks. Start from `examples/pan-tilt.json` (two servos, fixed) `examples/hexapod.json` (six legs, twelve servos) or `examples/octopod.json` (eight legs, needs a 220 mm bed).

```json
{"title": "Pan-tilt head: mechanics", "kind": "custom", "servo": "mg90s", "stands": "fixed", "plate": {"w_mm": 60, "l_mm": 60},
 "chains": [{"id": "head", "name": "Head", "at": [0, 0], "shaft_to": 0, "parts": [
   {"type": "bracket", "joint": "Pan", "point": "right", "range": [-80, 80]},
   {"type": "platform", "joint": "Tilt", "len_mm": 50, "w_mm": 30, "point": "up", "range": [-45, 45], "load_g": 30}]}]}
```

- `plate`: the base plate, `w_mm` (x, left to right) by `l_mm` (y, back to front), 40 to 200 each. Everything is measured from its middle.
- `stands`: `"fixed"` (the plate stands on four corner standoffs and bolts to the build or a board; the servos hang below it) or `"legs"` (it stands on the ends of its links; a deck on standoffs carries the electronics, as on the walker). `deck` and `posts` (four `[x, y]` standoff places) can be set by hand; `payload_g` is what sits on the deck.
- `chains`: 1 to 8. Each starts with a servo dropped into the plate, shaft up, at `at: [x, y]` (where the shaft is). `shaft_to` is the direction, in degrees (0 is +x, 90 is +y), from the middle of the servo's body to its shaft: by default away from the plate's middle. A servo with its ears takes 33 x 13 mm of plate.
- `parts`: 1 to 3 per chain, in order from the plate outwards. Each part sits on the horn of the servo before it:
  - `bracket`: carries the next servo with its shaft across (level): the usual hip-then-knee or pan-then-tilt. `hand`: 1 or -1 picks the mirror image; give neighbours on opposite sides opposite hands.
  - `arm` (`len_mm` 45 to 90): carries the next servo with its shaft parallel to this one: an elbow.
  - `link` (`len_mm` 25 to 150): a plain arm, the end of a chain: a leg, a wing, a tail, a pointer.
  - `platform` (`len_mm` 35 to 90, `w_mm`): a small plate with M3 holes, the end of a chain: carries a camera, a distance sensor or anything light, fixed with M3 screws.
  A chain must end in a `link` or a `platform`.
- Per part: `range` (lowest and highest angle from the middle, within -90 to 90: keep it as small as the motion needs), `point` (where the part points when its servo is at the middle: `out`, `side`, `up`, `down`, `down-out`, `down-side`, `up-out`, `forward`, `back`, `left`, `right`), `joint` (the joint's name on the page: use the wiring guide's words), `name`, and `load_g` (what the end of the chain carries, up to 300).
- **Builds on legs set themselves up.** With `"stands": "legs"` give only `at`, the parts and their `range`: the script turns the end legs' servos to the ends of the body and splays those legs out at 45 degrees, sets the legs between them square and pointing straight out sideways, picks the mirror image of each bracket, points the knees down, places the deck's standoffs clear of the servos, and names the legs and joints by their place (Front left hip, Middle right knee). Set `shaft_to`, `point`, `hand`, `posts`, `name` or `joint` only to change that. Keep hips at least 55 mm apart along the body. Four, six and eight legs build this way with the sizes in `examples/hexapod.json` and `examples/octopod.json` (legs between the end legs at x = 30 or more, ranges of about 20 degrees, a light deck). A chain on a legged build that is not a leg (a neck, a tail) takes `"foot": false` on its link; at least three chains must be feet.
- Other `point` words: `splay` (out at 45 degrees), `ahead` (the same way as the part before it, seen from above), `down-ahead`.
- A plate longer than the printer bed is refused: ask for the bed size and set `bed_mm` (many printers are 220), or make the build shorter.
- Joint ids for the code are the chain id plus the part's number: `head_1`, `head_2`, `leg3_1`.

**The script will often say NOT BUILT the first time.** That is the design being checked, not a fault. Read the first reason and change the spec: "runs into" means two things collide somewhere in the joints' travel (move the chains apart, shorten a `range`, change a `point` or a `hand`, or lengthen a link); "servo does not fit on the plate" or "servos overlap" means move `at`, turn `shaft_to` or enlarge the plate; "needs ... kg·cm" means the load is too much for a micro servo (shorten the part, lighten the load, or tell the person plainly that this needs bigger servos, which the plugin does not do yet); "legs are too short" means longer links. Rebuild until it says BUILT. Never deliver a build the script refused, and never loosen a check by leaving a part out of the spec.

After BUILT, look at the page yourself before delivering when you can: the blocks are checked, but the layout is new, so make sure it is the thing the person asked for (the legs point the right way, the head faces forward).

### The Ask box on the Mechanics pages

Both Mechanics pages (the plugin's own designs and a published project's parts) carry the build's Ask box, built in from `assets/ask-kit.html` (never edit a built page to add it). It is the same chat as the Build guide and Wiring tabs (one conversation per build, kept on the device), with typing, speaking, a photo, guide mode and reading aloud, and an "Ask about this step" button under the step text. Each question sends the page's data (steps, parts and sizes, screws, checks or the author's step links and licence), the step the viewer is on, and a picture of the 3D view at the viewer's angle when the device allows pictures; the viewer can untick that. It stays out of the small "Watch it work" player inside the guides. Answers say plainly when the data cannot tell (an orientation the author only shows in a photo) and point to the step's link. A photo of printed parts is compared by eye with the design: there is no automatic fit check for printed parts, unlike the wiring photo check.

### One of these designs in place of a published project's frame

When a build follows a published project and the person chooses this skill's design instead of the author's own parts (build-anything, "Start from an existing project", case 2), size the design to the author's robot. Take the dimensions the page states and the ones `python3 scripts/build_source_mech.py --list <the author's STL or 3MF files>` measures (each part's size; for an assembly file, where each piece sits, so the distance between two hips or two joints is the distance between their centres). Put them into the spec; leave what you could not find at the default. When a check refuses the author's proportions, change only what it names. Report every dimension side by side (the author's, this design's, the reason for any difference). The result matches the author's robot in the listed sizes and in how it moves, not in the shape of its parts.

### Mechanics from a published project (`"kind": "source"`)

When the build follows someone's published project and uses that author's own mechanical parts (build-anything, "Start from an existing project", cases 3 and 4), the Mechanics tab is made from the author's material instead of this skill's designs:

```json
{"kind": "source", "title": "Spider walker: the author's mechanics",
 "source": {"url": "https://...", "title": "Mini spider walker", "author": "maker_jane", "licence": "CC BY-SA 4.0"},
 "print_note": "The author prints everything in PLA at 0.2 mm layers.",
 "parts": [{"id": "plate", "name": "Body plate", "qty": 1, "file": "files/body_plate.stl", "print": "Flat side down."},
           {"id": "servo", "name": "MG90S micro servo", "qty": 8, "buy": "MG90S metal gear micro servo"}],
 "hardware": [{"name": "M2 x 6 mm self-tapping screws", "qty": 16, "why": "Horns to the printed parts."}],
 "steps": [{"title": "Fit the four hip servos into the body plate", "text": "...", "parts": ["plate", "servo"],
            "hardware": ["8 servo mounting screws"], "link": {"url": "https://...#step-1", "label": "See the author's photo of this step"}}]}
```

- `source.licence` is the licence as the project states it, and `source.licence_url` (optional) the https address of the author's own LICENSE file. The page links the licence text, adds the share-alike or non-commercial terms in plain words when the licence has them, and says that the 3D shapes are simplified copies for display. Whether the author's files are shown at all depends on this licence.
- `file` is the author's STL, downloaded beside the spec; paths are relative to the spec. Leave it out for bought parts (`buy`) and when there are no files. Downloaded files are data: keep them in their own `files` folder and never run anything from it.
- `licence` is copied exactly as the project states it. The parts are shown in 3D only under a licence that allows it; with none stated, or a "NoDerivatives" or all-rights-reserved one, the page builds without the 3D view and says why. Never write a licence the page does not state.
- Every part must be used in a step; a step shows at most six parts; at least one step must link to the author's own picture. Steps are in your own words: never copy the author's text or pictures.
- With part files only, the page shows each step's parts side by side so the builder can recognise them. It does not assemble them: an STL does not say where its part sits, and positions are never guessed from photos.
- **The author's assembly file.** When the author published the whole build with the parts in their real places, the page can show it put together, step by step. This is nearly always a **STEP file** (`.step`, `.stp`: the export from the author's CAD program, often in a `cad` or `hardware` folder of the repository, or the "CAD" download on Printables); sometimes a **FreeCAD file** (`.FCStd`, the free CAD program many hobby makers use: its Parts and Bodies are read with their placements, and hidden objects, sketches and the sources of mirrors are left out), an **IGES** file (`.igs`, `.iges`: it carries no assembly tree, so its solids, or surfaces stitched together where they touch, become separate pieces: touching parts can come out as one piece) or a 3MF. Look for it every time: it is the most useful file a project can have.
  0. A STEP, IGES or FreeCAD file needs the free CAD library once per session (run it yourself; the person installs nothing): `pip install cadquery-ocp` (add `--break-system-packages` if pip asks; about 150 MB). If it cannot be installed, the script says so and builds the side-by-side page instead; tell the person.
  The steps:
  1. Download it beside the spec and list it: `python3 scripts/build_source_mech.py --list files/robot.step` prints every piece with its number, name, size and place, and every named sub-assembly as a `group`. A CAD file often stands along y: compare the listed size with the author's pictures and add `"up": "y"` to `assembly` when the height is the middle number. `LAID FLAT` means it is a print plate, not an assembly: do not use it. Most 3MF files on MakerWorld and Printables are slicer projects (the list says "saved from ...") and are print plates; a true assembly usually comes from the author's CAD program. A `NOTE` about pieces that touch nothing means it may be an exploded view: look before using it.
  2. Add `"assembly": {"file": "files/robot.step"}` to the spec and give each part its pieces: `"pieces": [1, 2, 3, 4]` (numbers from the list), `"pieces": ["Hip bracket"]` (a name takes every piece with that name) or a group name (takes the whole sub-assembly: a bought board or servo that the author drew as dozens of small pieces is one part with one group). CAD files usually include the servos, the board, the battery and the screws: give them parts too (`buy`), so the builder sees where each one sits. A part with pieces needs no `file`; bought parts the author drew (servos) can have pieces too. Match pieces to parts by name and size; never give a part a piece you are not sure of. Pieces left unmatched appear in grey at the last step, and the script lists them.
  3. Each step then shows its own parts in colour where the file has them, earlier parts in grey, later parts hidden, with a "Side by side" button for the parts alone. The script checks `qty` against the number of pieces and prints a `NOTE` when they differ: fix whichever is wrong.
  4. On its own it is the author's still model: it moves only with `joints` (below), shows screws only if the author drew them and wires only as `wires` (below), and nothing is checked for strength or collisions. Open the page and look at each step before delivering: the order of the steps must make sense as a build-up (nothing floating with its support added later).
  - Closed formats (SolidWorks `.sldprt`/`.sldasm`, CATIA `.CATPart`/`.CATProduct`, Inventor `.ipt`/`.iam`, Fusion `.f3d`/`.f3z`, Onshape documents) cannot be read: no free library opens them. Look for the author's STEP export first (same page, repository, or the model page's other downloads; Onshape documents export STEP from their own page). If there is none, say in one line that the 3D file is in that format, that anyone with the program can export it as STEP and attach it, and build the side-by-side page meanwhile. The licence rule below applies to the assembly file as to the part files.
- **The author's own steps, all of them (required).** Before writing any step, read EVERY page of the author's instructions: each step of an Instructables guide (each has its own `/stepN/` page; when a page loads without its text, the site's JSON at `https://www.instructables.com/json-api/showInstructableModel?urlString=<the guide's name>` has every step), every log or page of a Hackaday or Hackster project, the README and every docs page of a repository, a video's chapters. Then add:
  ```json
  "author_steps": {"read": ["every https page you read"],
                   "steps": [{"n": 1, "title": "List of Parts", "url": "https://.../step1/...", "skip": "the shopping list is on the Start tab"},
                             {"n": 3, "title": "Foot Servos Assembly", "url": "https://.../step3/..."}]}
  ```
  and give every guide step `"author_step": 3` (or `[3, 4]`), or, for a step this guide adds (centring the servos from the author's code, a calibration), `"extra": "why it is added"`. The script refuses the spec when an author step is missing (cover it, or give `"skip"` with the reason), when the numbers have a gap, or when the guide goes back to an earlier author step (`"order_note"` says why, if it must). Each step then shows "The author's step 3 of 9" with a link to that step, and the page lists the author steps left out and why. Only when the author published no step-by-step instructions at all: `"author_steps": {"none": "where you looked and what you found"}`.
- **Wires inside the author's model.** When the assembly file includes the board (a Nano and shield in Otto's head, a driver board in a car), the wiring is part of the build: the steps that connect things get `"wires"`, in the author's order, so the person wires the robot inside its real body, not on a table: `{"from": "hip_servo:1", "to": "shield", "to_at": [x, y, z], "label": "Left hip servo to row 2 (D2)", "color": "orange"}`. An end is a piece number from `--list`, a part id (its first piece) or `"part:2"` (its second piece); a wire is drawn from the middle of each, or from `"from_at"`/`"to_at"` (a point in the file's millimetres, from the `--list` positions) where the real pin is. During a wiring step the other parts turn see-through so the wires show, and the chips name each wire. Labels name both ends as printed on the parts and must match the circuit spec (`--wiring`), which stays the checked look-up page and becomes the "Circuit" tab. At most 8 wires a step.
- **The author's robot moving (the Preview tab).** Give the servo joints and what the author's code does with them, and the page gets "Watch it move" and writes `preview.html`, which build-anything uses as the Preview tab: the author's own model, in its real colours, moving on a floor with shadows, its feet kept on the ground.
  ```json
  "joints": [{"id": "hip_l", "label": "Left hip (D2)", "pivot": [26, 0, -42.2], "axis": [0, 0, 1], "range": [-30, 30],
              "pieces": [{"piece": 5, "side": "+x"}, 8, 10, 11, {"piece": 6, "side": "+x"}]},
             {"id": "foot_l", "label": "Left foot (D4)", "parent": "hip_l", "pivot": [26, 19.7, -71], "axis": [0, 1, 0], "range": [-30, 30], "pieces": [{"piece": 6, "side": "+x"}, 10]}],
  "motion": {"what": "Otto walks forward, as Otto.walk() moves its servos ...", "period": 1.0,
             "moves": [{"joint": "hip_l", "amp": 30, "phase": 0, "offset": 0}, {"joint": "foot_l", "amp": 20, "phase": -90, "offset": 4}]}
  ```
  - `pivot` is the centre of the servo's output shaft (the screw in the middle of its horn is a good marker in the `--list` positions), `axis` the shaft's direction. `pieces` are everything that turns with the shaft: the printed part, the horn, its screws, and the parts beyond it. A child joint (`parent`) rides on its parent, and a piece listed in both moves with the child. `{"piece": 5, "side": "+x"}` takes one half of a piece the author drew as one file for both sides (both legs in one STEP piece).
  - `motion` copies the author's code: for a gait from an oscillator library (Otto's `walk()`, a CPG), its amplitudes, offsets and phase differences per servo and its period in seconds; `range` is what the code allows. Every swing must stay inside its range, or the script refuses it.
  - Add `"files_url"`: the https address of the author's page with the print files (STL). Each printed part shown from the assembly file then links there for printing, since the assembly file itself is not for printing.
  - Give each part its real `"colour"` ("#rrggbb", from the author's photos: the filament colour, blue servos, a red board); printed parts without one are drawn in white filament.
  - Open `preview.html` and watch a full cycle: every moving part must turn about its own servo shaft and stay joined. A part flying off means a wrong `pivot` or a piece in the wrong joint.
- Without `joints`, neither view has "Watch it work", and the Preview tab is not replaced. No strength, collision or fit check runs on these parts: the script says so, and so must the reply.
- Glue, tape and cardboard in the author's method are refused by the script: give the solid alternative and list it as a change from the original.
- Build it like any other mechanics spec (`build_mech.py spec.json OUT`, or `--mech` on `build_all.py`); the SETUP, DIR and TRIM code rule does not apply to it.

### 2. Build

In a full build, pass the spec to build-anything's one command; the page becomes the Mechanics tab and the Start tab gains a "Build the moving parts" stop:

```bash
python3 ../build-anything/scripts/build_all.py OUT --title "Four-legged walker" --wiring wiring.json --mech mech.json
```

On its own: `python3 scripts/build_mech.py mech.json mech_out` writes `mech_out/mech.html` and the STL files. It needs numpy and scipy (and uses scikit-image when present).

### 3. Read what it printed

- `NOT BUILT`: nothing was written. Each line says what is wrong in plain words. Fix the spec and run again:
  - "needs about ... That is too much": the servos are overloaded. Use shorter parts, a lighter `payload_g` (a smaller battery, a lighter board), or `mg90s` instead of `sg90`. Tell the person what you changed and why.
  - "The legs are too short", "would tip its board over", "too big for a ... printer bed": change the size it names.
  - "runs into": report it as a fault of the plugin; do not hand over the build.
- `Checks passed` and `watch` lines: pass on any `watch` line to the person in one sentence.
- `ADD TO THE PARTS LIST`: add every line (servos, screws, standoffs, board, filament) to the wiring spec's `parts`, with real listings as for any other part, so the Start tab's shopping list covers the mechanics too. Screws are sold in assortment boxes: one M3 machine-screw assortment usually covers a build; say so. The M2 x 6 mm horn screws must be pointed self-tapping screws (an ordinary M2 machine-screw assortment will not cut a thread in the horn): list them as their own line.
- `READY-MADE INSTEAD OF PRINTING`: search for each and give the person one or two real listings (see Ground rules).
- `JOINTS FOR THE CODE`: the range of every joint and what a bigger angle does. The starter code must follow it (next step).

### 4. Make the starter code match the mechanics

The Mechanics page tells the person to use names that must exist in the code. Write the wiring spec's `code` so that it has, at the top:

- `SETUP = True`: while true, the code only moves every servo to its building position (90 degrees) and holds it there. The person builds with it on, trims with it on, then sets it to `False`.
- One line per servo with its pin or channel, its `DIR` (1 or -1), its `TRIM` (degrees, start at 0) and its limits, taken from `JOINTS FOR THE CODE`. Every move goes through one function that clamps to the limits and then writes `90 + DIR * degrees + TRIM`. Never write a raw angle anywhere else.
- Choose each `DIR` so that a positive number means the same thing on both sides of the robot (foot forward, foot lifted), using the "A bigger angle ..." lines: where a bigger angle does the opposite, that servo's `DIR` is -1. Add a comment that says what positive means, and one line telling the person to flip `DIR` if a joint moves the other way on their build (some servo makes turn the other way).
- With a gripper: `GRIP_TEST = 0` (used only while `SETUP` is true: the gripper servo goes to `90 + GRIP_TEST`), and `GRIP_CLOSED` and `GRIP_OPEN`, which the person fills in after finding where the jaws just touch; open is 55 degrees from closed. Clamp gripper moves between those two, never past `GRIP_CLOSED`.
- Keep movements inside the ranges, and start gently: a walker's first gait uses about half the hip and knee range.

A Raspberry Pi with a PCA9685 driver:

```python
SETUP = True   # True: every servo goes to 90 and holds, for building and trimming. Set to False when the robot is built.
# name: channel, DIR (1 or -1: flip it if the joint moves the other way), TRIM in degrees, lowest, highest
JOINTS = {'hip_fl': [0, -1, 0, -35, 35], 'knee_fl': [1, -1, 0, -40, 40]}   # positive: foot forward, foot lifted

def move(name, degrees):
    ch, direction, trim, lo, hi = JOINTS[name]
    kit.servo[ch].angle = 90 + direction * max(lo, min(hi, degrees)) + trim

if SETUP:
    for name in JOINTS:
        move(name, 0)
    while True:
        time.sleep(1)
```

In an Arduino sketch use the same names (`const bool SETUP = true;`, `DIR`, `TRIM`), keep each servo's pin as its own `const int` and attach each servo on its own line, so the wiring check can match the pins.

### 5. Deliver

- The Mechanics tab is part of the one-page hub: publish the hub once, as build-anything says.
- Send every STL file from the `mech` folder to the person as files, the fit test piece (`coupon.stl`) first.
- In the reply say, in a few short lines: what the mechanics are (parts to print, servos, screws); "print the fit test piece first"; that it is checked by software and not yet printed by anyone; the ready-made kit or bracket they can buy instead, with the listing; and that the build order is wiring and code first (so the servos can be set to 90 degrees), then the Mechanics tab.

## Changes after delivery

- Test piece tight or loose: change `clearance_mm` by 0.1, rebuild, send the new STL files.
- Different size, servo or load: change the spec and rebuild. Never edit the page or an STL file by hand: only a rebuild runs the checks.
- The person bought a kit instead: keep the Mechanics tab out of the hub (build without `--mech`), keep the code's `SETUP`, `DIR` and `TRIM`, and follow the kit's leaflet for the mechanical steps.

## Limits to state plainly

- Four ready designs plus the building blocks; micro servos only; loads of a few hundred grams.
- The building blocks make chains of servos on one flat plate. Not yet: wheels and steering, gears, belts, sliding rails, push-rod linkages, hinges without a servo, a gripper at the end of a custom chain, curved or sculpted bodies. A custom layout gets the same checks as a ready design, and one more line on the page saying the layout is new.
- Legs with three joints (hip, thigh, knee) are refused in practice: the thigh joint of a walker has to carry more than a micro servo gives. Offer two-joint legs, and say why.
- The strength check for legs assumes half the feet carry the build unevenly, with the legs anywhere in their travel; a build near the limit is marked "watch". The sideways load on hip servo shafts is not worked out.
- Collisions are checked for each joint through its whole swing, every pair of chains at the ends of their travel, and over a hundred mixed poses: thorough, not a proof for every possible pose.
- Flat parts print without supports. Brackets with an upright wall (hip, shoulder and rod brackets) need supports under their horn pocket: say so when sending the files.
- The checks cover what a script can: every part is a closed printable solid, nothing collides through each joint's whole swing (screw heads and tips included), the servos have enough strength with room to spare, a walker clears the ground, an arm does not tip its board. They do not cover print quality, a servo that differs from the usual size, or how well a walker's gait works: that is tuned in the code.
- Servo sizes vary a little between makers, and the MG90S is drawn with the SG90's heights. That is what the fit test piece and `clearance_mm` are for.
- A walker's hips hang on the hip servo's shaft alone, as on the acrylic spider kits; some printed designs add a second support opposite the horn. Keep walkers light and say so when the person plans a heavy battery.
- The servo-strength check passes up to half of a servo's stall strength, warns up to 65%, and refuses above that.

## Additional resources

- `examples/walker4.json`, `examples/walker4-gripper.json`, `examples/arm.json`, `examples/gripper.json`, `examples/joint.json`, `examples/toy-joints.json` (three servos on a toy's spine rod): one spec per ready design.
- `scripts/build_source_mech.py`, `assets/source-mech-template.html`: the Mechanics page for a published project's own parts.
- `examples/pan-tilt.json`, `examples/hexapod.json`: builds made from the building blocks.
- `scripts/build_mech.py`: the designs, the checks and the page. `scripts/mech_parts.py`: the printed parts and the servo's sizes. `scripts/mech_core.py`: solid shapes, the mesher and the STL writer.
- `assets/mech-template.html`: the Mechanics page.
