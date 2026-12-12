# Maker Build Guide

<sub>Status: beta. Please report where you get stuck.</sub>

![Demo: an automatic pet feeder guide, from the Start tab and 3D build steps to the finished preview](maker-build-guide-demo.gif)

<sub>[Watch the demo video (MP4)](maker-build-guide-demo.mp4)</sub>

<sub>Works best for small low-voltage builds with a Raspberry Pi, Raspberry Pi Pico, ESP32 (DevKit, S3 or XIAO C3) or Arduino (Nano, Uno, UNO R4 WiFi): toys, robots, cars and home gadgets. Not for mains wiring, loose lithium batteries, drones or anything that flies, heavy or high-power machines, or medical and safety-critical uses. Checked by software, not tested on real hardware, and sizes are estimates until you measure.</sub>

Describe a small Raspberry Pi, Pico, ESP32 or Arduino project in plain words and get the guides to build it, readable on a phone.

Describe anything you want to build: a toy, a robot, a car, a walking robot, a pet feeder, a gadget. It picks the board that suits the job (a Raspberry Pi for speech, AI and cameras; an ESP32 for Wi-Fi, Bluetooth and battery gadgets; an Arduino for simple, instant control of motors, servos and sensors) and says why. It gives you the full set every time: the circuit, a real body found online with a fit check, a 3D install guide in two stages with a narrated walkthrough, an animated preview of the finished build with sound, and printable parts.

The page opens on a **Start** tab: five stops from parts to a working build, with a tick for each. Every step has a **Not working?** helper, every part a **Can't find it?** button, and nothing is switched on before a short safety check. You can try the code in a free online simulator (Wokwi) before the parts arrive, and print the whole build as a checklist.

Every moving part is described as a hinge, a spin, a slide or a linkage, so any mechanism can be designed, checked and animated.

No made-up bodies: animal and plush exteriors are never drawn as fake 3D shapes. Install guides show a faint outline of the space; previews show real mechanisms (cars, walkers, arms, gadgets), and a toy's bought body only as a see-through outline around what moves.

## Install

- **Claude app:** download `maker-build-guide.plugin` from the latest [Release](../../releases) and add it to Claude as a plugin.
- **Claude Code:** run these two commands in Claude Code:

```
/plugin marketplace add maker-build-guide/maker-build-guide
```

```
/plugin install maker-build-guide@maker-build-guide
```

Then describe what you want to build, for example "an automatic pet feeder that plays my voice at meal times".

## What it does

Say something like "I want a parrot toy: the beak and wings should move and it should talk". The plugin then works in stages.

1. **Build guide for toys.** Searches for a suitable body, runs a fit check on its cavity, and builds one 3D guide in two stages. Stage 1 wires everything with the final parts and tests it on the table. Stage 2 moves the servos and speaker into the body, slides the body on and closes the box. The walkthrough plays both stages and ends on the finished toy.
2. **Breadboard wiring guide** for projects that do not go inside a body. Picks the parts, assigns the board's pins, runs the design through an automatic checker, and builds a 3D page that adds one wire per step, with parts list, schematic, safety checks and starter code.
3. **Finished preview.** Draws an animated 3D model of the toy, shaped and coloured for the chosen body, with sound. You can record a phrase and hear it repeated through a small-speaker sound.

4. **Printable parts.** Generates STL files for the servo plates, rod flange, speaker ring and electronics tray, sized for the build, with a print sheet.

Every page has the same simple layout: the 3D view, the current step in large type, extra information in tabs (parts, fit, safety, code), and a fixed bar with Back, Next and Ask. Ask opens one chat, where guide mode is a switch, plus the hand-off summary. The 3D view, the current step and the bottom bar always fit on one screen, and walkthrough subtitles appear in the step card, so they never cover the model.

Every guide page also has:

- **Narrated walkthrough:** plays every step in order like a build video, with subtitles over the 3D view and a voice where the app supports one.
- **Question box:** ask about the build or anything related to it, by typing, or by voice where the app supports it. For buying questions it gives web-search buttons. It cannot browse the web itself, so it does not give product links or current prices.
- **Photo check:** when stuck, add a photo of the real build to a question. It compares the photo with the guide, says what looks right or wrong, and asks for another angle when it cannot tell. It can misjudge small details such as which pin a wire is on.
- **Check my wiring:** unplug the power and photograph your wiring; Claude compares it with the guide's numbered wire list and names any wire that is in the wrong hole and where it should go. The wiring page has a "Check wire N" button on every wire step too.
- **Code tab:** from a new computer to working code, one step at a time, for Windows, Mac and Linux, with a beginner mode and a short mode.
- **Modules:** each feature a build has (Bluetooth, Wi-Fi page, water, servos, sensors, screens, cameras and more) brings its own setup steps, cautions and list of things you need, automatically. Anything else gets custom steps.
- **Difficulty label:** each build page shows Easy, Medium or Hard beside the title; tap it to see why.
- **Guide mode:** a hands-free loop for when you are building. Take a photo of what you are working on and Claude says whether it looks right and what to do next, one step at a time, out loud where the app allows. Ask follow-ups by voice or typing. It works from snapshots, not live video: the pages cannot use a live camera.
- **Hand-off summary:** one button copies where you are in the build and what comes next, to paste into Claude or another AI so it can carry on from there.

## What it supports in this version

- Boards: Raspberry Pi with the 40-pin header, drawn as a Pi Zero 2 W (the default); ESP32 DevKit V1 with 30 pins, plugged into the breadboard; Arduino Nano, plugged into the breadboard; Arduino Uno R3, beside the breadboard. Each is drawn to its real size with its pins labelled as printed, and checked with its own rules (3.3V or 5V pins, input-only and flash pins, analogue inputs, current limits). ESP32 and Arduino builds get an Arduino sketch and Arduino IDE set-up steps; Pi builds get Python.
- Talking toys on a stand (the base-box design) use the Pi. Two boards working together are not designed yet.
- Bench parts drawn in detail: I2S amplifier, I2S microphone, DFPlayer Mini MP3 module, push button, LED with resistor, micro servo (up to 3), speaker. Other single-row plug-in modules are drawn as a labelled board.
- Any other part: boards, motors, pumps, fans and battery packs are described by their pins and what each pin does, and the checker applies the same safety rules to them.
- Install designs: a toy on a stand (1 to 3 servos and a speaker in the body, electronics in a base box), or everything on board for things that move (robot cars and rovers: motors and battery on the floor, the board and breadboard on a deck).
- Sound: the toy repeats what it hears, plays its own sound, or repeats you and then makes its own sound, as asked. It starts from a push button or a PIR motion sensor. The preview has eight synthesized calls (bark, meow, squawk, chirp, growl, roar, quack, beep) and speech.
- Preview body: built for each request from simple pieces, starting from a bird, four-legged, upright or fish skeleton. Vehicles drive the route from their starter code, with turning wheels and motor sound.

## Limits to know

- Guides are designed and checked, not bench-tested.
- The checker catches wiring mistakes. It cannot catch a faulty part or a software problem.
- The fit check uses an estimated cavity until you measure the real body. Linkages are proposals.
- The preview is an illustration of the kind of toy, not a copy of the chosen product, and never a known character. The model is drawn unseen, so it can look odd until you say what to fix.
- The printable parts are checked as meshes but have not been printed or test-fitted. STL only, no STEP files.
- The preview's animal calls are synthesized and only approximate the animal.
- The walkthrough and preview are live pages, not video files.
- The natural narration voice, the question box and voice input depend on the app that shows the page. Without them the walkthrough uses the browser's voice or captions, and questions go in the chat.
- Building pages needs a session that can run code. The body search needs web search.

## Not in this version

- Other boards (Arduino Mega, other ESP32 boards), two boards working together, LED strips, and analogue sensors on the Pi. Mains wiring and loose lithium cells are left out on purpose.
- Whether a walker balances or a mechanism is strong enough is not checked.
- Downloadable video files.
