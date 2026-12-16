---
name: bench-wiring-guide
description: >
  This skill should be used when the user describes a small electronics project that stays on the table or in a
  plain case (not inside a toy body) and wants to know how to build or wire it with a Raspberry Pi, an ESP32 or an
  Arduino: "I want a gadget that talks", "how do I wire a servo and a button to my Pi", "wire this to my ESP32",
  "Arduino Nano circuit for",
  "design the circuit for", "make me a wiring guide", "what parts do I need for", "build a talking doorbell",
  "breadboard guide", "robot car", "plant waterer", "motor", "pump", or asks for a 3D or step-by-step wiring guide
  for any Pi, ESP32 or Arduino project, including ones with motors, pumps or a separate battery. It designs the circuit,
  checks it with a script, and builds a 3D step-by-step guide page with parts list, schematic, safety checks and
  starter code (Python on the Pi, an Arduino sketch on the ESP32 and Arduino).
metadata:
  version: "0.7.0"
---

# Bench wiring guide

Turn a described goal into a checked wiring design and a 3D guide page. The person is usually a beginner who has a goal, not a schematic. The guide is for testing on a breadboard, before anything goes inside a toy or case.

## When not to use it

If the build goes inside a toy, puppet or other body with servos, do not make a breadboard guide. Use the body install guide instead: its stage 1 is the table test, wired with exactly the parts that go into the final build, so the person wires once and the test proves the real circuit.

Builds that carry everything on board and move around (a robot car, a rover) use this guide's spec for the circuit, and the body install guide's on-board design for the full build.

## Ground rules

- Design low-voltage circuits only: 5V and 3.3V from the board, plus separate low-voltage supplies for motors and pumps (AA packs, USB power banks, ready-made protected packs up to 12V). Decline mains-voltage wiring, bare lithium cells and their charging circuits, and anything meant to shock, heat or ignite. Suggest a ready-made, certified product for those instead.
- Never call a design tested. Say "designed and checked, not bench-tested".
- Never deliver a guide the build script rejected. Fix the spec until it passes.
- Prefer parts that need no soldering (boards sold with header pins attached: Pi Zero 2 WH, ESP32 DevKit and Nano with pins) unless the person says they solder.
- The board is chosen by build-anything (see its board-choice rule). Put it in the spec's `board` field: `pi-zero-2w` (default), `esp32-devkit`, `arduino-nano`, `arduino-uno`, `arduino-uno-r4` (UNO R4 WiFi), `esp32-s3` (ESP32-S3 DevKitC-1), `xiao-esp32c3` (Seeed XIAO ESP32C3), `lolin-s2-mini` (LOLIN S2 Mini, ESP32-S2), `nano-shield` (Arduino Nano on a Nano I/O shield, every part plugged onto its G V S rows, no breadboard) or `pico-w` (Raspberry Pi Pico W / Pico 2 W; see its pin rules in `references/parts-library.md`).
- Keep the first version small. Cover the stated goal and leave extras for later.

- **Wording that works with any make of part.** Name servo wires by place and shade as well as colour: "the darkest wire (brown or black) to GND, the middle red wire to power, the lightest (orange, white or yellow) to the signal pin". For modules, name pins as printed and add once, at the first module step: "Match the names printed on your board, not their position in the 3D view: some makers put the pins in a different order." Unless the person sent photos of their parts, never tell them to wire by colour or position alone.

## Workflow

### 1. Understand the goal

Read what the person wants the build to do. Settle what it should sound like from their words: repeating what it hears needs a microphone, playing its own sound (a bark, a tune) does not. Do not add a microphone or a greeting the person did not ask for. Ask at most one question, and only when the answer changes the parts (for example, whether sound must come from a speaker or a buzzer is enough). Otherwise choose sensible defaults and state them in the reply.

### 2. Choose parts and pins

Read `references/parts-library.md`. It lists the supported part types, their pins, the standard wiring for each, which pins to use on each board, and the config lines and code that go with them.

- Use a detailed part type when one fits. For anything else, use `module` (a board on the breadboard) or `device` (anything off the board: motors, pumps, battery packs) and give every pin a role, as the parts library explains. This makes the guide work for any goal, not only listed parts. Tell the person such parts are drawn as simple shapes.
- Motors, pumps, fans and other loads always go through a driver or relay, on their own supply, with grounds joined to the board.
- If the goal needs something the library marks as unsupported, say so plainly and offer the closest supported alternative.
- Assign pins using that board's pin rules in that file. Each board pin takes as many wires as it has free holes (one on the Pi, the Uno and the ESP32); split shared signals and power on the breadboard.
- ESP32 and Nano sit on the breadboard at its left end and fill its first columns: start parts at column 20 (ESP32) or 18 (Nano). The ESP32 is wide, so one side of it has no free holes: its pins on that side take short flat wires laid under the board, wired first (the script says which side and adds the instructions). Avoid that when you can by choosing all the ESP32's pins from one row (the `3V3` row or the `VIN` row); when flat wires are needed, mention the easier ways the guide offers (two breadboards side by side, or an ESP32 expansion board).
- Analogue sensors (a soil sensor's AOUT, a potentiometer): give the pin the role `analog`. They need an ADC pin: A0 to A7 on the Nano (A0 to A5 on the Uno), an ADC1 pin on the ESP32 (D32, D33, D34, D35, VP, VN) when it uses Wi-Fi (`"wifi": true`). The Pi has no analogue inputs.
- Sound on an Arduino: a DFPlayer Mini MP3 module (`dfplayer`), never the I2S amplifier or microphone.

### 3. Write the spec

Write a JSON spec following `references/spec-format.md`. `examples/talking-parrot.json` shows the format. A talking toy like that one would now use the body install guide, so treat it as a format reference only.

- Order the steps the way a careful person wires: power rails first, then one part at a time (power, ground, then signals), power supply last.
- One wire per step. Put two wires in one step only when they are a pair, such as the two speaker wires.
- Write each step's text as a plain instruction naming both ends. On the Pi use the physical pin number and the GPIO name: "Pi pin 12 (GPIO18) to amplifier BCLK." On other boards use the label printed on the board: "ESP32 D25 to the relay's IN pin.", "Nano A0 to the sensor's AOUT pin."
- Add a short reason when it prevents a mistake: "Do not use 5V here."
- Write starter code that does the simplest working version of the goal. On the Pi use `gpiozero` where possible. On the ESP32 and Arduino write an Arduino sketch (`code_file` ending `.ino`), with the pins as `const int` names at the top, and put the Arduino IDE set-up in `install` (board package, libraries, board and port). Keep it short.

### 4. Check and build

Run:

```bash
python3 scripts/build_guide.py spec.json guide.html
```

- If it prints `NOT BUILT`, fix every listed problem in the spec and run it again. Do not edit the page by hand to get around an error.
- When it prints `BUILT`, read the "watch" lines. They go into the guide automatically, and the reply should mention them.
- Starter code that gives a gpiozero part a GPIO number no wire goes to (or a pin number instead of a GPIO number) is an error: make the code and the wiring use the same pin. The same goes for sketches: every pin in `pinMode`, `digitalWrite`, `digitalRead`, `analogRead`, `analogWrite`, `attach`, `ledcAttachPin`, `pulseIn`, `Wire.begin(sda, scl)` and the `#define` or `const int` pin names must be wired.
- Add design-specific notes with `extra_checks` in the spec. Do not restate what the script already checks.

If the session cannot run code: copy `assets/bench-template.html`, replace `__SPEC__` with the spec JSON, and add a `checks` list by walking the rules in `references/spec-format.md` by hand. Tell the person the automatic checker did not run. For an ESP32 or Arduino build the script is needed: it places the board on the breadboard, decides which ESP32 pins need flat wires and adds the steps that press the board in, so do not build those pages by hand.

### 5. Deliver

- Publish the built page as an artifact or web page when the session offers that. Otherwise send the HTML file.
- Right after publishing, always switch on the page's abilities: declare `tts`, `sample` with images allowed (`{"sample": {"images": true}}`), and `dictation` (with the artifact tools: `declare_capabilities` on the page you just published, using the version the publish returned). Its result lists them, so no separate check is needed; a republish keeps them, so declare only once per page. Never skip this: without it the Ask box, photo checks, guide mode and the natural voice are switched off and the page only says to use the chat. If the session has no way to declare abilities, tell the person the Ask box will be off on that page. These also run guide mode, where the person takes photos as they build and hears step-by-step answers for it. They switch on a natural voice for the narrated walkthrough, the question box and voice input. The page works without them: the walkthrough falls back to the browser's voice or to captions, and the question box is hidden.
- Tell the person about "Play narrated walkthrough", which plays every step in order and reads it aloud.
- In the reply, give in this order: what the build does, the board and why, the parts count, the watch items, and what was assumed. Keep it short. The page holds the detail. Always end the reply with this line, so nobody misses the photo checks: "When your parts arrive, open the Parts list and tap Check all, step by step. When you finish wiring, tap Check my wiring. Both are also under the Ask box."
- State what the guide does not cover: fitting inside a body, mechanical linkages, and anything left out of the first version.

## When the person changes something

Edit the spec, run the build script again and deliver the new page. Do not patch the built HTML.

## Part of a full build

When this page is one part of a full build, do not publish it on its own: build-anything puts all the pages into one all-in-one page and publishes that once.

## Additional resources

- `references/parts-library.md`: supported parts, pin rules, standard wiring, config lines and code snippets.
- `references/spec-format.md`: every field of the spec, placement rules, and what the build script checks.
- `examples/talking-parrot.json`: a complete worked example with 23 steps.
- `examples/robot-car.json`: a two-wheel car with a motor driver, two motors and a separate battery pack.
- `examples/esp32-plant-waterer.json`: ESP32 with Wi-Fi, a soil sensor on an ADC1 pin, an I2C screen and a pump through a MOSFET module on its own supply (one flat wire under the board).
- `examples/arduino-obstacle-car.json`: Arduino Nano, HC-SR04 distance sensor at 5V, TB6612FNG driver, two motors and a 4 x AA pack.
- `scripts/boards.py`: the board pin tables (ESP32 DevKit V1, Nano, Uno) and what each pin can do.
- `scripts/build_guide.py`: checker and page builder.
- `assets/bench-template.html`: the guide page template.
