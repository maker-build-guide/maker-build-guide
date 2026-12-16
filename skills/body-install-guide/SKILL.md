---
name: body-install-guide
description: >
  This skill should be used when the user wants to build a talking or moving toy, puppet or other body with
  servos: "a parrot whose beak moves", "a dog that barks", "which body should I use", "will it fit inside",
  "fit check", "install it in the toy", or asks for the full build of such a toy. It searches for suitable bodies,
  runs a fit check, and builds one 3D guide page in two stages: a table test with the final parts, then fitting
  everything into the body, with a walkthrough that ends on the finished toy. It also covers builds that carry
  everything on board and move around: "robot car", "rover", "put it in the chassis", using the on-board design,
  with a Raspberry Pi, an ESP32 or an Arduino on the deck.
metadata:
  version: "0.8.0"
---

# Body install guide

Choose a body, check that the moving parts fit inside it, and build the 3D build guide. The design is fixed: servos and a speaker inside the body, and the Pi, servo driver, amplifier, USB microphone (when it repeats speech) and power bank in a base box under it, joined by a post.

The page has two stages, and the builder writes both:

1. **Table test:** every wire is connected with the final parts, with the servos and speaker lying on the table beside the open box. It ends with a test run, so faults are found while everything is easy to reach.
2. **Into the body:** the spine rod goes on, each servo moves from the table onto the spine, the speaker goes into the chest, the body slides on, the moving parts are connected and the lid closes.

The narrated walkthrough plays both stages in order, with subtitles, and ends on the finished toy. This replaces a separate breadboard guide for toy builds.

**A body printed in the Mechanics tab.** When mechanical-build makes the whole body (a walker, an arm, a block build), set `"printed_frame": true` in the on-board spec's `body`. The guide then tells the builder to fix the electronics to the printed deck with M3 screws and cable ties, lists the frame as "built in the Mechanics tab" and drops the cut deck plate, standoffs and tape. Word `name`, `deck_note`, `base_note` and each servo's placement `note` for the printed frame: the servos are fitted in the Mechanics tab, so their notes only bring the leads up to the deck. `examples/walking-robot.json` shows it. Run through `build_all.py` with `--mech`, the guide draws the real printed frame instead of a box, sets `deck_y`, `floor_y` and the room on the deck from it, and moves each servo whose placement `name` matches a joint of the frame (front left hip, rear right knee; "back" counts as "rear") to its real place. In a placement, `"on_deck": [x, z]` (mm from the deck's middle, z toward the back) stands a part on the printed deck; `"deck_turn": 0` or `90` in `body` fixes which way the breadboard and board lie. If the fit check says the deck parts do not fit, enlarge `deck_mm` in the mechanics spec. Built on its own, without `--mech`, the guide falls back to the simple outline.

## Two designs

- **Base box** (`build_install.py`): a toy or puppet that stays on a stand. Servos and speaker inside the body, electronics in a box under it. Everything below this section describes it. Raspberry Pi only in this version (it records and plays speech): the script refuses any other `board` and says to use the Pi, or the on-board design for other builds.
- **On board** (`build_onboard.py`): anything that carries all its parts and moves, such as a robot car, rover or cart, on any of the eight boards (the circuit spec's `board`). See "On-board builds" at the end.

Pick on board whenever the build has drive motors or must move around. Pick base box for a body that stays in one place.

## Ground rules

- A fit check on an estimated cavity is an estimate. Say so every time, and ask the person to measure the real body before buying mounts.
- The linkages (how a servo moves a beak, wing, mouth or head) are proposals. Never present them as known to work.
- Never copy text or images from a product listing into the guide beyond the product's name and size.
- Do not make a separate breadboard guide for a toy build. Stage 1 is the bench test.

- **Wording that works with any make of part.** Name servo wires by place and shade as well as colour: "the darkest wire (brown or black) to GND, the middle red wire to power, the lightest (orange, white or yellow) to the signal pin". For modules, name pins as printed and add once, at the first module step: "Match the names printed on your board, not their position in the 3D view: some makers put the pins in a different order." Unless the person sent photos of their parts, never tell them to wire by colour or position alone.

## Workflow

### 1. Find bodies

Search the web for bodies that match the goal. If web search is unavailable, say so and ask the person to name a body and give its outer size.

Prefer, in this order:

1. Hollow hand puppets. They are empty by design, and the hand opening is the cable route.
2. Bodies whose listing says the wanted parts already move (movable beak, wings, mouth).
3. Plush toys, which must be cut open and emptied.

Avoid animatronic toys, which are already full of their own mechanism.

Recommend two or three, with the size, the price, what moves, and one drawback each. State which one best matches the goal and why. Let the person choose.

### 2. Get the cavity size

- If the person can measure the body, ask for the cavity's width, depth and height in mm and set `"measured": true`.
- Otherwise estimate from the listing's outer size and set `"measured": false`. For a hand puppet, a hand-sized cavity is a reasonable starting estimate: about 60 percent of the body's outer width and depth, and the body's height without the tail and head.

### 3. Write the spec

```json
{
  "title": "Talking parrot: install guide",
  "goal": "beak moves, wings move, realistic voice",
  "behaviour": "repeat",
  "body": {"name": "Folkmanis Amazon Parrot hand puppet", "cavity_mm": [76, 63, 152], "measured": false, "why": "Beak and wings are made to move."},
  "servos": [{"label": "Beak servo", "role": "top"}, {"label": "Left wing servo", "role": "left"}, {"label": "Right wing servo", "role": "right"}],
  "linkages": ["Spine: ...", "Beak: ...", "Wings: ..."],
  "model": { "stand": "perch", "parts": [ ... ], "joints": [ ... ] },
  "bench_url": "https://..."
}
```

- `behaviour`: `repeat` when the toy should record the person and play it back, `sound` when it should play its own sound, such as a bark, `both` when it should repeat the person and then make its own sound (a cat that repeats you and meows). Take it from what the person asked for. With `sound` the microphone is left out. With `sound` or `both`, `sound_file` names the WAV file on the Pi.
- `trigger`: what starts it. `button` (the default) is a push button on the box front. `motion` swaps it for a PIR motion sensor (HC-SR501) in the same place, wired to Pi pins 2, 11 and 9, so it starts when someone walks past. These are the only two: for any other sensor, use the on-board design with its own circuit.
- `servos`: 1 to 3. Each needs a `label` and a different `role`: `top` (beak, mouth or head), `left`, `right` (wings, arms, ears). A single moving part that is not a pair, such as a fish's tail, takes one side servo (`left` or `right`), and the install view puts it at that part's `lift` joint in the model. Labels must differ, because the starter code names each servo from its label.
- `cavity_mm`: width, depth, height.
- `linkages`: one sentence per moving part, plus one for how the servos are held (the spine rod). The moving-part sentences become the "connect the moving parts" step.
- Linkages are solid, the way real animated figures are built: the spine is an M6 threaded rod clamped in the box lid between two nuts; each servo sits in a printed rod bracket clamped on that rod between two nuts; each servo carries a printed arm on its horn that reaches into the part it moves. The brackets, the arms and their screw-by-screw assembly come from mechanical-build (`"kind": "joint"`, `"mount": "rod"`, one per servo): build it into the same page as the Mechanics tab. Never write glue, tape, wire ties, card, craft sticks or bent wire into a linkage sentence.
- `model`: the body's 3D pieces, the same `model` used in the finished preview. It draws the body's outline in stage 2. Write it first, following the finished-preview skill and its skeletons, and use it in both specs. Without it, stage 2 shows only the cavity box.
- Optional: `extra_parts`, `extra_checks`, `code`, `code_file`, `code_intro`, `config`, `install`. Without them the script writes the standard ones.
- Exact buy links: the script writes the parts list itself, one part per card, each with search words and a "Check before buying" line. Give every bought part a real, checked product page, as in build-anything's "Buying the parts": the body in `body.options`, the rest in `listings`, for example `"listings": {"servo": {"options": [{"shop": "...", "title": "...", "url": "https://...", "note": "..."}]}}`. Keys: `servo`, `servo_lead`, `speaker`, `pi`, `driver`, `amp`, `mic`, `otg`, `pir`, `button`, `led`, `powerbank`, `screw_lead`, `jumpers`, `box`, `rod`, `rod_nuts`. The script prints `NO EXACT LISTING` for each part still without one: fix every one before publishing, or say in the reply which parts only have a search and why. Printed parts are never bought and get no shop links.

See `examples/amazon-parrot.json` (repeats speech, then squawks) and `examples/plush-dog.json` (plays a bark).

### 4. Check and build

```bash
python3 scripts/build_install.py spec.json install.html
```

The script works out the fit table, both stages of steps, the parts list, the safety checks and the starter code. It prints how many steps each stage has and whether a body outline will be drawn.

- Read the fit lines it prints. `Tight` means under 10 mm spare. `Does not fit` means the part is too big.
- If it prints `FIT PROBLEM`, tell the person before they buy anything, give the suggestion it printed, and offer to rerun with fewer servos or a different body.
- If the speaker does not fit, the script moves it to the base box. Mention that the voice will then come from the box.

### 5. Deliver

- Publish the page as an artifact or web page when the session offers that. Otherwise send the HTML file.
- Right after publishing, always switch on the page's abilities: declare `tts`, `sample` with images allowed (`{"sample": {"images": true}}`), and `dictation` (with the artifact tools: `declare_capabilities` on the page you just published, using the version the publish returned). Its result lists them, so no separate check is needed; a republish keeps them, so declare only once per page. Never skip this: without it the Ask box, photo checks, guide mode and the natural voice are switched off and the page only says to use the chat. If the session has no way to declare abilities, tell the person the Ask box will be off on that page. These also run guide mode, where the person takes photos as they build and hears step-by-step answers for it. They switch on the spoken walkthrough, the question box and voice input. The page works without them.
- In the reply give: the fit result, anything tight, the parts count, and what to measure when the body arrives. Always end the reply with this line, so nobody misses the photo checks: "When your parts arrive, open the Parts list and tap Check all, step by step. When you finish wiring, tap Check my wiring. Both are also under the Ask box."

## On-board builds

1. Design the circuit first as a bench-wiring spec (the bench wiring guide's format), with motors, battery and driver as role-described parts, and the board in its `board` field. Keep breadboard parts in columns 11 to 30 when you can (ESP32: 20 to 30, Nano: 18 to 30), so a half-size breadboard fits on the deck.
2. Find the chassis by web search, as for bodies. Estimate the inside width, length and height and the wheel size, and say they are estimates.
3. Write the on-board spec: `title`, `goal`, `body` (`name`, `cavity_mm` as [width, length, height], `measured`, `wheel_mm`, `why`, optional `shell`, `shell_name`, `color`), `circuit_file` (path to the circuit spec, relative to this spec) or `circuit` (the spec itself), `motion` (one sentence per movement), optional `placement` (`{"part id": "floor" | "front" | "rear" | "wheel-left" | "wheel-right" | "deck-front" | "deck-rear"}`), `extra_parts`, `extra_checks`. Left and right are the build's own: the guide sets the build down front away from you, so `wheel-left` (and anything named left) is on your left, at negative x. A motor labelled left must go at `wheel-left`, the same motor the starter code drives as left; the script stops if they disagree.
4. Run `python3 scripts/build_onboard.py spec.json out.html`. It re-checks the circuit, places motors at the rear corners, floor parts down the middle, and the deck parts on a deck plate: the breadboard with the Pi (or Uno) beside it and the board's own power bank, or the breadboard with the ESP32 or Nano plugged into it and its power bank behind (no bank with `power: "wall"`, nor when a battery feeds the board's `VIN`; the fit check uses the board's real size). The deck goes on standoffs when parts sit on the floor under it and flat on the floor when nothing does (turned sideways when that fits better). It then runs the fit check and writes both stages: wire and test on the table in the deck layout, then unplug the loose parts, build the chassis, move the deck across and plug them back in.
5. Report fit problems before anything is bought. Deliver as for the base-box design, with the same page abilities.

Placing any part anywhere: give `placement` an object instead of a slot, `{"at": [x, y, z], "ry": 0, "rz": 0, "name": "front left hip", "note": "how to fit it", "outside": false}`, in mm, with x to the right, y up from the ground and z toward the back. The note becomes that part's fitting step. `"outside": true` is for parts outside the body shell, such as leg servos. The script checks that every part is inside the body and that no two parts overlap.

- `at` is the middle of the part's base. The part is turned about that point by `rz` (about the front-to-back axis) and then `ry` (about the vertical axis).
- A servo stands on its base with its shaft pointing up, 5 mm from the middle toward -x, horn about 30 mm above `at`. `"rz": -90` points the shaft to +x (shaft line 5 mm above `at`); the mirror image on the other side is `"ry": 180, "rz": -90` (shaft to -x, also 5 mm above `at`). `"rz": 180` points it down. `"rz": 90, "ry": 90` points it toward the back (+z).
- A servo whose id matches a hinge joint `id` in `model` (or whose placement names it with `"joint": "hip_fl"`) must have its shaft on that joint's axis. The script stops and prints the corrected `at` if it is not. Give `"joint": false` to a servo that drives its joint through a link rod.

More body options: `floor_y` (height of the floor plate), `deck_y` (height of the deck top), `deck_on_top` (the deck sits on top of the body), `word` ("chassis", "body", "base", "case"), `power: "wall"` (a plugged-in gadget, no power bank), `caster: false`, `base_note`, `deck_note`, `first_run`.

With an ESP32 or Arduino the page speaks of that board (its name, its pin labels, uploading the sketch from the Arduino IDE, its USB lead) and never of a Pi.

Pass the preview's `model` as `model` and the install view draws its mechanical pieces as thin outline lines (decorative animal or plush pieces are never drawn). Base-box toys show only a faint box marking the cavity: the made-up body is not drawn, though its shape still places each servo at its joint. The preview model faces +z (toward the viewer) while placement uses +z toward the back, so the outline is turned half a turn, with the model's x 0, z 0 at the middle of the cavity: a model point at (x, y, z) is at (-x, y, -z) in placement. Build the preview model with the case (usually its `body` piece) centred at x 0, z 0, and mirror x and z when you place a part at a model feature (a screen, a jar, the top of a neck). The outline is drawn as the build lies while it is assembled. For a case that hangs on a wall or window frame, the install guide builds it lying on its back, and a preview model that includes the wall, window or blind will not line up: give the install spec a model of the case alone lying flat, or leave `model` out so a plain box is drawn. The script prints a `look again` line when the outline will not line up. With `deck_on_top` there is no shell step unless you set `"shell": true`.

What it draws: motors with wheels, servos at their joints, batteries and boxes as simple shapes, the deck and its wiring, and the body outline. Linkages are described in each part's note.

## Part of a full build

When this page is one part of a full build, do not publish it on its own: build-anything puts all the pages into one all-in-one page and publishes that once.

## Additional resources

- `examples/amazon-parrot.json`, `examples/plush-dog.json`: complete base-box examples.
- `examples/robot-car.json`, `steering-car.json`, `walking-robot.json`, `pet-feeder.json`: on-board examples, each with its circuit in `../bench-wiring-guide/examples/`.
- `examples/arduino-obstacle-car.json`: on-board example with an Arduino Nano on the breadboard and its own power bank.
- `scripts/build_onboard.py`, `assets/onboard-template.html`: the on-board builder and page.
- `scripts/build_install.py`: fit check and page builder.
- `assets/install-template.html`: the page template.

## Panel parts (anything the person must see, touch or point outward)

A closed body (a case, a box, a clip-on shell) must never seal in a part the person needs from outside. The on-board fit check reports `Sealed inside` for a button, LED, screen, keypad, knob, joystick, card reader or touch pad inside a closed body, and `Faces sideways` for a distance sensor on a deck turned sideways. Fix each one with `"panel"` in the on-board spec, naming the part and the face it goes on:

```json
"panel": {"rfid": "lid", "btn": "front", "sonar": "front"}
```

Faces: lid, front, back, left, right, and outside (for a probe that goes out through a hole on its lead, such as a soil or water sensor). Stage 2 then gets a "Make the holes" step with the exact hole for each part (12 mm for a panel button, 5 mm for an LED, a window the size of a screen, two 16 mm holes 26 mm apart for an HC-SR04, nothing to cut for a card reader or touch pad behind thin plastic), and a "Fit the ... on the lid" step that moves the part onto the panel with female-to-male jumpers into the same breadboard holes, so no wire changes. The 3D view shows the part on its face of the case, turned so its eyes, lens or screen face outward, with one drawn jumper lead from each hole its pins used to each pin. The parts list gains the jumpers, a panel-mount button, an LED holder and a grommet as needed. Microphones and air sensors get a reminder to drill air holes. A wall adapter is always kept outside, its lead through a grommet in the back.

