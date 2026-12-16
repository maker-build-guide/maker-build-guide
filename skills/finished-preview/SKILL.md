---
name: finished-preview
description: >
  This skill should be used when the user wants to see or hear what a finished build will look like once
  assembled: "show me the finished toy", "preview the final result", "animate it", "what will it look like when
  it works", "make the video of it working", or as the last step after an install guide. It builds an animated
  3D preview of the toy, shaped for the chosen body, with sound, a play button and own-voice playback. For
  vehicles (robot cars, rovers) it shows the build driving the route from its starter code, with turning wheels.
metadata:
  version: "0.6.0"
---

# Finished build preview

Build an animated 3D preview of the finished build: the toy on its base box, moving and making sound the way the starter code does. The body is drawn from a list of simple pieces written for this build, so any kind of toy can have a preview.

## Realism rule: no made-up animal or plush bodies

Simple shapes cannot look like a real parrot, dog, duck or puppet, so the preview never draws a decorative body. The person owns the real one.

- `model.look`: `"organic"` (toys, puppets, plush, animal shells) or `"mechanical"` (vehicles, walkers, arms, boxes, gadgets). Default: organic for `perch` and `box` stands, mechanical otherwise.
- In an organic model every piece is a hidden decorative body unless it says `"skin": false`. Give real moving parts `"skin": false` (a walking duck's legs and frame, a robot's arm) so the preview shows the mechanism only.
- If every piece is a decorative body (toys on the base box: parrot, dog, cat, puppets), the script prints `MECHANISM VIEW`: the page shows the base box, the perch and the body as a faint see-through outline with a note on the view, so the moving beak, head or wings and the sound still show. Keep the Preview tab and tell the person in one line that the outline only shows what moves; the real body is the one they bought.
- Mechanical pieces are drawn as real parts: boxes get softly rounded edges, and finishes include `smooth` (moulded plastic), `shiny`, `metal`, `rubber` (tyres) and `wood`.

## Ground rules

- Nobody sees the model before the person does. Say plainly that it is drawn unseen, and invite corrections.
- The preview is an illustration of the kind of toy, in its general shape and colours. Never try to reproduce a specific product's design, and never draw a known character, mascot or branded figure, whatever the chosen product is. For those, draw a plain animal or object of that kind and say so in `body_note`.
- Show only movements the install guide has servos for. Set `moves` to match.
- It is a live 3D page, not a video file. Say so if the person asks for a video they can upload.

## Workflow

### 1. Pick a starting skeleton

Read the closest file in `skeletons/` and copy its `model`:

| File | Use for | Mouth | Limbs |
|---|---|---|---|
| `bird.json` | Any perched bird | beak | wings |
| `quadruped.json` | Dog, cat, fox, horse, dinosaur, any four-legged animal | jaw | ears |
| `upright.json` | Bear, monkey, doll, robot, any sitting upright figure | jaw | arms |
| `fish.json` | A fish or other flat creature on a plaque | jaw | head turn and tail |

For a body that fits none of these, start from the nearest one and rebuild it piece by piece.

### 2. Adapt the model

Change colours first, then sizes, then add or remove pieces. Keep the piece ids `body` and `head`.

Each piece:

```json
{"id": "ear_l", "parent": "head", "shape": "ellipsoid", "pos": [-27, 34, 4], "offset": [-4, -16, 0],
 "size": [16, 40, 26], "rot": [0, 0, 0], "color": "#5e3b1a", "finish": "plush"}
```

- Units are mm. x runs from left (negative) to right as you look at the toy from the front, y is up, z is toward the viewer (the toy faces you). Height 0 is the seat: the box top, or the perch bar for a bird. (Builds on the ground or a table are named from their own point of view instead: see "Any build" below.)
- `pos` is the piece's hinge point, measured from its parent's hinge point. `offset` moves the shape away from that hinge, so a wing or ear swings from its top edge. `rot` is in degrees.
- `shape`: `ellipsoid`, `box`, `cylinder` (upright) or `cone` (point up). `size` is the full width, height and depth.
- `look` (optional) draws a piece as the real part, filling its `size`, so the finished build shows the parts the person will buy rather than plain blocks. Give every real electronic or mechanical part one: `wheel` (on a `cylinder`; any cylinder whose id says wheel gets it anyway), `tt_motor`, `hcsr04` (thin side along z, the eyes look toward +z), `nano`, `uno`, `esp32`, `pi`, `pico`, `module` (any other small board), `breadboard`, `battery_aa` (the holder, cells along its long side), `chassis` (a clear acrylic plate; set `color` for its tint), `tb6612` or `l298n` (motor drivers), `servo`, `pump`, `power_bank`, `caster`, `speaker`. Boards, breadboards and holders lie flat; their long side may run along x or z. Use the real size from the parts list, keep `color` for the board or body colour, and still give the piece a `shape` (it is drawn that way if the page cannot draw the look). A look is never for the decorative body itself (fur, feathers, a plush shell).
- `finish`: `plush` (default), `smooth`, `shiny` (eyes, noses) or `wood`.
- List a parent before its children.
- Name left and right pieces `something_l` and `something_r`. Give them the same parent, the same size, and the same `pos` with x negated. On the box, perch or wall, `_l` pieces have negative x (the viewer's left).
- `stand`: `perch` for a bird on the bar, `box` for anything sitting or standing on the box.

Each joint:

```json
{"part": "jaw", "axis": "x", "degrees": 30, "drive": "voice"}
```

- `drive`: `voice` follows the sound (mouths), `lift` is the limb movement (wings, arms, ears), `listen` is the pose while listening (a head tilt), `idle` is a slow sway (add `speed`, and `phase` if needed).
- Left and right `lift` joints on the y or z axis need opposite `degrees`.
- Only what has its own servo or motor in the build moves. Give a joint only to a part a servo of the install guide turns, with `degrees` equal to the swing in the starter code (a jaw the code turns from 90 to 115 is `25`). No `idle` or `listen` joint for a toy whose head has no servo: the preview must not show movements the real build cannot make.
- Match the code's timing: `"listen_s"` is how long it records (`arecord -d 4` is `4`; default 2), `"squawk_lifts"` how many times the code lifts the limbs with its end call (0, 1 or 2; default 2).
- A mouth that opens downward is `axis: "x"` with positive degrees when the toy faces the viewer.

Typical sizes: a hand puppet body is 80 to 130 mm wide and 120 to 200 mm tall. The box top is 200 x 140 mm.

### 3. Write the rest of the spec

```json
{
  "title": "Barking dog: finished build preview",
  "creature": "Dog",
  "body_note": "The dog is an original illustration of a brown plush dog, not a copy of any product.",
  "moves": {"mouth": true, "limbs": true},
  "mouth_word": "mouth", "limb_word": "ears",
  "sound": {"mode": "animal", "call": "bark", "times": 2},
  "says": "Woof! Woof!",
  "repeats_voice": false,
  "about": "One or two sentences on what the build does, used to answer questions.",
  "bench_url": "https://...", "install_url": "https://...",
  "model": { "stand": "box", "parts": [ ... ], "joints": [ ... ] }
}
```

- `moves.mouth` is true when the install guide has a `top` servo. `moves.limbs` is true when it has a `left` or `right` servo (a pair for wings, arms or ears, or one for a single part such as a fish's tail). Give only the parts those servos move a `lift` joint, and turn any other `lift` joint in the skeleton into `idle` or `listen` (the fish skeleton lifts both its head and its tail).
- `sound`: what the toy sounds like. Take it from what the person asked for, and never default to a greeting.
  - `mode`: `speech` when it says words, `animal` when it only makes its call, `both` when it speaks and then calls.
  - `call`: `bark`, `meow`, `squawk`, `chirp`, `growl`, `roar`, `quack`, `beep`, `tune` (a short music-box melody, for anything that plays music) or `none`. Pick the closest for the creature or build. `times` is how many calls in a row, 1 to 4.
- `says`: the words it speaks, or for `animal` mode how the call is written ("Woof! Woof!"). 80 characters at most.
- `repeats_voice`: true when the build records the person and plays it back, false when it only plays its own sound. It must match `behaviour` in the install guide: true for `repeat` and `both`, false for `sound`. For `both`, use `"mode": "both"` with the call.
- `trigger`: `motion` when the install guide starts it with a motion sensor, so the preview says someone walks past instead of pressing the button. Leave it out for a button.
- The calls are synthesized and only approximate the animal. Say so.

See `examples/amazon-parrot.json` and `examples/plush-dog.json`.

### 4. Check and build

```bash
python3 scripts/build_preview.py spec.json preview.html
```

The script stops on: pieces that float apart from the body, a body that hovers above or sinks into the box, left and right pieces that do not match, missing joints, and sizes out of range. Fix what it lists and run it again.

Read its `look again` lines. They flag odd proportions and overhang. Fix them unless the body really is that shape.

The script cannot judge whether the model looks good. That needs the person's eyes.

### 5. Deliver

- Publish the page as an artifact or web page when the session offers that. Otherwise send the HTML file.
- Right after publishing, always switch on the page's abilities: declare `tts`, `sample` with images allowed (`{"sample": {"images": true}}`), and `dictation` (with the artifact tools: `declare_capabilities` on the page you just published, using the version the publish returned). Its result lists them, so no separate check is needed; a republish keeps them, so declare only once per page. Never skip this: without it the Ask box, photo checks, guide mode and the natural voice are switched off and the page only says to use the chat. If the session has no way to declare abilities, tell the person the Ask box will be off on that page. These also run guide mode, where the person takes photos as they build and hears step-by-step answers. With `tts` the phrase is spoken in a natural voice. Without it the page uses a synthesized voice, which sounds robotic.
- Tell the person: the model was drawn unseen, so say what looks wrong and it will be corrected. Tap Play for the sequence, and use "Record or choose audio" to hear their own voice through the speaker sound.

When the person says what looks wrong, change the pieces in the spec, run the script again and deliver the new page.

## Any build: joints and actions (use this for every build that is not a toy on the base box)

Action mode works for anything: gadgets, home devices, vehicles, walking robots, toys. A toy on the base box uses the workflow above (steps 1 to 5), which matches its starter code and has own-voice playback. Add these to the spec, as well as `title`, `creature` (one or two words naming the build, such as "Pet feeder") and `body_note`:

- `model.stand`: `"table"` for a gadget on a table, `"ground"` for anything on the floor, `"wall"` for a box or gadget fixed to a wall or window frame (a wall is drawn against the back of the model, so put the back face of the box at the smallest z), or `"box"`/`"perch"` for toys on the base box. With table, ground or wall, the lowest point must be 0. Separate things that stand beside the build (a water jar, a plant pot, a lamp it switches) may be their own pieces, not touching the body, as long as each rests on the table at height 0. Every model needs a piece with the id `body` (the main piece the others hang from).
- With table or ground, the build's front faces +z (toward the viewer) and sides are named from the build's own point of view: its left side is +x, so `_l` pieces and the `fl`, `ml`, `bl` legs have positive x. The on-board install guide turns the model round (front away from you), so its left lands on the left there too.
- `model.joints`: one per moving part, `{"id": "lid", "part": "lid", "type": "hinge" | "spin" | "slide", "axis": "x" | "y" | "z"}`. Put the piece's pivot where the real joint is (use `offset` to hang the shape off its pivot).
  - Wheels: `"type": "spin", "role": "wheel"` on pieces ending `_l` and `_r`, cylinders turned with `"rot": [0, 0, 90]`.
  - Steering: hinge joints about y with `"role": "steer"` on the front wheel pivots.
  - Legs: hinge joints with `"leg"` (`fl`, `fr`, `bl`, `br`, `ml`, `mr`) and `"role": "hip"` (swings the leg forward and back) or `"knee"` (lifts the foot), optional `"sign": -1` to turn that joint the other way. Four legs trot (diagonal pairs together); six legs use a tripod gait (front-left, middle-right and back-left together). Every foot must touch the ground at rest. The script simulates the gait and tells you which joint needs `"sign": -1` when a lifted foot swings backward or a knee pushes its foot into the ground. Legs that stick out sideways (a spider) usually need `"sign": -1` on one side.
  - A mouth that follows the sound: keep `"drive": "voice"` with `degrees`.
- `actions`: what it does, in order, each with `at` (seconds) and `dur`, and an optional `caption`. Take every time and speed from the starter code: each `delay()` or `sleep()` is a `dur`, one `SPEED` in the code is one `speed` for every drive (in mm/s: about 1.1 mm/s per PWM step for TT gear motors at 6V, so `SPEED = 160` is about 180), and a spin turn in the code (one motor forward, one back) is a `left` or `right` drive; the preview turns it at the rate its wheels would, so its angle follows from the code's own time. Put anything the build reacts to (a wall it stops at) at the distance the code uses (`NEAR_CM = 20`: the wall's near face 200 mm ahead of the sensor when the stop starts).
  - `{"do": "move", "joint": "lid", "to": -70}`: a hinge to an angle. The angle is used as written: `sign` only affects walking, so a mirror-image joint with `"sign": -1` needs the opposite angle to move the same way. The script stops if a move pushes any piece into the ground or table.
  - `{"do": "slide", "joint": "gate", "to": 34}`: a slide to a distance in mm
  - `{"do": "spin", "joint": "fan", "speed": 2}`: turns per second
  - `{"do": "walk", "speed": 70, "steps_per_s": 1.6, "turn": 0}`: walking gait on the leg joints; optional `"stride"` (hip swing, degrees, default 22) and `"lift"` (knee lift, degrees, default 28), matching the starter code; `"turn"` in degrees per second, positive turns left; `"backward": true` walks backward
  - `{"do": "drive", "move": "forward", "speed": 250, "steer": 20}`: drives; steer needs steer joints, and `drive.wheelbase` sets the turning circle
  - `{"do": "sound", "call": "beep", "times": 2}` (or `"call": "tune"` for a music player) and `{"do": "say", "text": "Dinner time!"}`
  - Give every `say` its own words for that moment, as the starter code would say them (a plant: "I'm thirsty!" when dry, "Ahh, thank you!" after watering). Never repeat one phrase for every event and never use a greeting unless the build greets. Each line is spoken in its own words and shown on screen.
  - `{"do": "light", "part": "screen", "color": "#bfe3ff", "dur": 5}`: a piece glows for `dur` seconds (a screen, lamp or LED). Use it for what the build shows, instead of a sound it does not make. For a screen, add `"lines": ["21 C", "Sunny"]` (1 to 6 short lines, 24 characters each): the words appear on the screen while it is lit, so the preview shows what the person will read.
  - A build with a `say` action gets the "Your voice" panel: the person can load a recording and the preview plays it in place of the sample voice. Use this when the build plays the person's own recorded words.
  - add `"quiet": true` to skip the motor or servo sound
- `story`: 1 to 4 sentences describing what it does, shown beside the preview.
- `board`: the circuit's board (`"esp32-devkit"`, `"arduino-nano"`, `"arduino-uno"`, `"arduino-uno-r4"`, `"esp32-s3"`, `"xiao-esp32c3"`, `"pico-w"`; leave it out for the Pi), so the page's text, Ask box and hand-off name the right board.
- `start_caption`: the first caption, shown before the first action (default "You start it."). Set it to what starts the build, such as "You clap once." or "A visitor presses the push."

`moves`, `says` and `repeats_voice` are optional in action mode. See `examples/pet-feeder.json`, `examples/walking-robot.json` and `examples/steering-car.json`.

## Vehicles

A piece with `"world": true` (and no parent) stays where it is on the floor while the build drives: use it for the black tape of a line follower, an obstacle, a wall or a target.

For anything that drives, set `"kind": "vehicle"` and build the model with `"stand": "ground"`: no base box, the wheels touch the ground (lowest point 0), front toward +z. Give each driven wheel a piece ending in `_l` or `_r`, shaped as a cylinder turned with `"rot": [0, 0, 90]`, and a joint `{"part": "wheel_l", "axis": "x", "drive": "spin"}`. The vehicle faces you, so its own left side is +x: put the `_l` wheel (the one the left motor drives) at positive x, as in "Any build" above. The page turns each wheel with the motor on its side, judged by where the wheel sits (+x left, -x right), not by its name, so turns look right and match the install guide. Add `"drive": {"pattern": [["forward", 1.0], ["left", 1.0], ...], "speed_mm_s": 350}` copied from what the starter code does (moves: forward, backward, left, right, stop; seconds 0.2 to 5). The sound is the motors' whine, `"sound": {"mode": "machine", "call": "none"}`, or `"call": "beep"` for a start beep. `moves`, `says` and `repeats_voice` are not needed. The camera follows the vehicle. For a line follower add `"line": true` to `"drive"` (or say "line follower" in the title): black tape is drawn on the floor along the route it drives. When the build has a screen, the first view faces it. See `examples/robot-car.json`.

## Pause, the small player, and builds with mechanics

- Every preview has a Pause button beside Play: it holds the picture, the tones and the browser's own voice where they are, and "Carry on" continues from there. A line spoken by the Claude app's voice cannot be held: it finishes its sentence.
- Inside the tabbed page, the Build guide shows a "Watch it work" button after its last step. It opens this preview in a small player on top of the guide (it starts by itself; Pause, Play again and Close). Nothing to add to the spec.
- When the build has a Mechanics tab (mechanical-build, anything but joints hidden inside a toy's body), `build_all.py` fills the Preview tab with the real parts from the Mechanics tab instead: the printed parts, servos and screws, finished and moving through their checked range. A preview spec is not needed for those builds.

## Part of a full build

When this page is one part of a full build, do not publish it on its own: build-anything puts all the pages into one all-in-one page and publishes that once.

## Additional resources

- `skeletons/`: four starting models.
- `examples/amazon-parrot.json`, `examples/plush-dog.json`, `examples/robot-car.json`: complete examples.
- `examples/pet-feeder.json`, `examples/walking-robot.json`, `examples/steering-car.json`: action-mode examples.
- `examples/arduino-obstacle-car.json`: action mode for an Arduino Nano car that turns away from a wall.
- `scripts/build_preview.py`: model checker and page builder.
- `assets/preview-template.html`: the page template.
