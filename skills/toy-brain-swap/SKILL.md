---
name: toy-brain-swap
description: >
  This skill should be used when the user wants to give an existing battery toy or small gadget a new brain: keep its body,
  motors and speaker, and replace its circuit board with a Raspberry Pi, Pico, ESP32 or Arduino so it can be programmed, talk
  or be voice controlled. Triggers: "hack my Billy Bass", "make this toy talk", "put a Raspberry Pi in my Furby", "turn the
  singing fish into a voice assistant", "reuse this toy's motors", "replace the board in my RC car", "upgrade my Squawkers
  parrot", "swap the brain of a toy", "control a toy car with an Arduino". It has checked profiles for Big Mouth Billy Bass,
  Squawkers McCaw, the 1998 Furby and toy radio-controlled cars, and a photo route for any other toy. It builds an "Open the
  toy" page, then hands the wiring to bench-wiring-guide.
metadata:
  version: "0.1.0"
---

# Toy brain swap

A finished toy already has the hard parts: a body, a mechanism that moves, a speaker and a battery box. Only its brain is limited. This skill keeps all of that and replaces the toy's circuit board with a board the person can program. The person never designs a mechanism and never prints a part.

## Ground rules

- **Battery toys only.** Never guide anyone into a toy or appliance that plugs into the wall, a toy with a lithium pack that is swollen or damaged, or anything that heats, sprays or cuts. Say plainly that this skill does not cover it.
- **The toy's batteries feed its motors through a motor driver. They never feed the new board.** The Pi, Pico, ESP32 or Arduino gets its own USB power, and the two share ground. A board pin never drives a motor directly.
- **Every wire is proved before it is used.** The builder touches each motor pair to one loose 1.5V battery and watches what moves, then labels it. Wire colours from a teardown are a hint, never the proof. The "Open the toy" page is built around this.
- **No guessing what is inside.** A profile in `toys/` comes from published teardowns, which it lists. A toy without a profile goes through the photo route below. Never describe a toy's insides from general knowledge.
- **Solid joints.** Cut wires are joined with lever connectors (Wago 221 style) or screw terminals; soldering is offered as an option for people who already solder. Never twisted wires under tape, never glue.
- **It is one-way.** The toy stops doing its original tricks. Say so once, before the person opens it, and tell them to keep the old board.
- **Nothing here was opened by this plugin.** Say once in the reply that the profile comes from other people's teardowns and that the checks in each step are how the builder confirms it on their own toy.

## The four toys with a profile

| Toy | Profile | What is inside (from published teardowns) | Difficulty |
|---|---|---|---|
| Big Mouth Billy Bass (battery wall plaque) | `toys/billy-bass.json` | Two or three small motors, depending on the version: mouth; head and tail (one motor both ways, or one each). Springs return them. Speaker, 4 C cells. | Medium. The best first brain swap. |
| Squawkers McCaw parrot (2007) | `toys/squawkers-mccaw.json` | Two motors: head (beak one way, eyelids the other), hips (body tilt, wings, head turn through cams). Speaker, several sensors left unused. | Medium to hard: many screws, a fabric skin to peel back. |
| Furby, 1998 original | `toys/furby-1998.json` | One motor drives ears, eyes, mouth and rocking through cams. A pulse sensor on the motor and a once-per-turn switch tell where the cams are. | Hard: no room inside, and the code must count pulses. Say so before they start. |
| Toy radio-controlled car | `toys/rc-car.json` | A drive motor (or a joined pair) and a small steering motor that goes full left or full right and springs back. | Easy. |

Other versions of these toys (a 2012 or 2023 Furby, a hobby-grade RC car with a steering servo and a speed controller, the Alexa Billy Bass) are **not** covered by these profiles: use the photo route.

## Workflow

### 1. Settle the toy and what it should do

Ask which toy and version (a photo of the toy and of its battery door settles it), and what it should do afterwards: repeat what it hears, answer as a voice assistant, move to music, drive by itself. If the toy is one of the four, read its profile file before writing anything. Tell the person, in one message before they open it: it is one-way, roughly how long opening takes, the difficulty from the table, and the extra parts (the board, a TB6612FNG motor driver, lever connectors, and for talking toys an I2S amplifier and microphone).

### 2. Build the "Open the toy" page

```
python3 ${CLAUDE_PLUGIN_ROOT}/skills/toy-brain-swap/scripts/build_teardown.py ${CLAUDE_PLUGIN_ROOT}/skills/toy-brain-swap/toys/billy-bass.json /tmp/toy.html
```

It refuses a profile without the safety lines, the battery test or sources, and prints what to fix. In a full build do not run it by hand: pass the profile to `build_all.py` with `--toy` (step 4).

### 3. Write the wiring spec (bench-wiring-guide)

The circuit is an ordinary bench build in which some parts are the toy's own. Start from `examples/billy-bass.json` and keep its pattern:

- Each toy motor is a `device` with `"shape": "motor"`, pins `+` and `-`, roles `load`, `"from": "batt"`, and a `label` that says it is in the toy ("Mouth motor (in the fish)"). Use `"ma": 600` to `1000` for these small motors unless a source gives a figure.
- The toy's battery box is a `device` with `"shape": "battery"` and role `"source:<volts>"` (cells x 1.5). It feeds the driver's `VM` only, and its minus joins the ground rail. Check the driver's limit: a TB6612FNG takes up to 13.5V on VM and about 1.2A per channel; a toy car whose drive motor needs more gets a driver rated for it, said plainly.
- One TB6612FNG channel per motor. A toy with three motors needs a second driver board, or leaves one motor unconnected with its ends taped, as the Billy Bass example does with the tail.
- The toy's own speaker goes on a MAX98357A amplifier; add an INMP441 microphone and a button for a talking toy.
- A switch or sensor in the toy (the Furby's HOME switch) is a two-pin `device` or a `button`, wired from a board pin to ground with the board's pull-up. The Furby's PULSE sensor needs its supply and signal identified first: have the person send the photo from the "Open the toy" page and confirm before wiring it, and power it from 3.3V on a 3.3V board.
- **Use the profile's label words in every wiring step** ("to the two wires you labelled MOUTH"), so the two tabs read as one build.
- **Motors against springs and end stops stall.** In the code, never hold one powered for more than a few seconds (`MAX_HOLD`), start below full power, and give a flip setting per motor instead of telling the person to rewire. For the Furby, the code first turns the motor slowly until HOME closes, then counts PULSE edges; it never runs the motor without watching HOME.
- A toy car: lift the wheels for the first run, steering is three positions (left, straight by spring, right) not an angle, and the Pi or board rides on its own power bank, never on the car's batteries.

### 4. Build the page

```
python3 ${CLAUDE_PLUGIN_ROOT}/skills/build-anything/scripts/build_all.py OUT --title "Billy Bass with a new brain" \
  --wiring billy.json --toy ${CLAUDE_PLUGIN_ROOT}/skills/toy-brain-swap/toys/billy-bass.json
```

The page gets an **Open the toy** tab before the wiring, and the Start tab gets a stop for it. The usual checker runs on the wiring; a refused spec is fixed, never delivered. When the build follows one published project closely, add the `--source-...` credit flags as in build-anything's "Start from an existing project".

### 5. Deliver

Give one line per tab: Start, Open the toy (do this first, batteries out), Wiring, Code. Then, once: where the profile comes from, that nobody at this plugin opened the toy, what the toy will no longer do, and what the first version of the code does. Offer the next step (a voice assistant, moving to music) only after the first version works.

## A toy without a profile: the photo route

1. Ask for: the toy's name and any model number on its label, the number and size of its batteries, and what it does today (which parts move, does it make sound).
2. Check that it is a battery toy and not one of the excluded kinds. Search the web for a published teardown or hack of that exact toy; if one exists, follow build-anything's "Start from an existing project" for the facts and write the profile from it, with the source listed.
3. If none exists, have the person take the batteries out, open it as far as the circuit board, and send sharp photos of both sides of the board and of where each wire goes. Read the photos: count the motors, find the speaker and battery wires, note every plug. List what you see and what you cannot tell, and ask them to confirm.
4. Write a profile in the format of the files in `toys/` with `"known": false` and no invented facts: the steps tell the builder to find each pair by following the wires and to prove it with the single AA battery, and the labels are the ones you and the person agreed. Then continue from step 2 of the workflow.
5. Stop, and say why, when the photos show something this skill does not cover: a motor with more than two wires (a servo, stepper or brushless motor), a board with no separate motor wires (the motor is soldered straight onto it), a mains part, or a lithium pack with no protection board.

## Profile format

One JSON object: `title`, `toy` (exact toy and version, at most 80 characters), `known` (true only with `sources`), `lead`, `versions`, `safety` (must include taking the batteries out and the no-mains line), `tools`, `steps` (`title`, `text`, `check`), `labels` (`tag` of at most 14 characters, `what`, `how` to prove it), `next`, `sources` (`title`, `by`, `url`, `gave`: the one fact taken from it). Every label must be used in a step, and one step must prove the motor wires with a single 1.5V battery or a meter. Write every step in your own words; never copy a teardown's text or photos.

## Limits to state

- The four profiles rest on published teardowns and were not checked on a real toy by this plugin. Versions differ: the tests in the steps are what protect the builder.
- The "Open the toy" page is a checklist with words, not a 3D view of the toy's insides.
- Only the Billy Bass has a ready wiring example. The other three are written per request from their profiles.
- Fitting the new board back inside the toy is not planned by a script: it sits behind, under or beside the toy unless the person asks for a printed box (printable-parts).

## Additional resources

- `toys/billy-bass.json`, `toys/squawkers-mccaw.json`, `toys/furby-1998.json`, `toys/rc-car.json`: the profiles.
- `examples/billy-bass.json`: the bench wiring spec that goes with the Billy Bass profile (Pi Zero 2 W, TB6612FNG, I2S amplifier and microphone, button).
- `scripts/build_teardown.py`, `assets/teardown-template.html`: the page builder.
