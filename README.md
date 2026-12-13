# Maker Build Guide

<sub>Status: beta. Please report where you get stuck.</sub>

![Demo: an automatic pet feeder guide, from the Start tab and 3D build steps to the finished preview](maker-build-guide-demo.gif)

<sub>[Watch the demo video (MP4)](maker-build-guide-demo.mp4)</sub>

<sub>Works best for small low-voltage builds with a Raspberry Pi, Raspberry Pi Pico, ESP32 (DevKit, S3 or XIAO C3) or Arduino (Nano, Uno, UNO R4 WiFi): toys, robots, cars and home gadgets. Not for mains wiring, loose lithium batteries, drones or anything that flies, heavy or high-power machines, or medical and safety-critical uses. Checked by software, not tested on real hardware, and sizes are estimates until you measure.</sub>

Describe a small Raspberry Pi, Pico, ESP32 or Arduino project in plain words and get the guides to build it, readable on a phone.

Describe anything you want to build: a toy, a robot, a car, a walking robot, a pet feeder, a gadget. It picks the board that suits the job (a Raspberry Pi for speech, AI and cameras; an ESP32 for Wi-Fi, Bluetooth and battery gadgets; an Arduino for simple, instant control of motors, servos and sensors) and says why. It gives you everything the build needs, on one page you can open on a phone: a parts list with shop links, the circuit, a 3D guide that adds one wire per step, beginner code steps, and help when you get stuck. Toys and robots also get a real body found online with a fit check, an install guide, an animated preview with sound, and printable parts.

**Already have a circuit?** Send a photo or screenshot of a schematic, a KiCad netlist, or an LTspice or SPICE netlist instead of an idea. Claude lists every part and connection it read and waits for you to confirm or correct it, then builds the same checked guide, code and parts list from it. Chips such as the 555 timer, transistors, capacitors and diodes are placed on the breadboard too.

The page opens on a **Start** tab: five stops from parts to a working build, with a tick for each. Every step has a **Not working?** helper, and nothing is switched on before a short safety check. You can try the code in a free online simulator (Wokwi) before the parts arrive, and print the whole build as a checklist.

**Parts and shop links.** The shopping list names every part with what to check before you buy (voltage, pins, what is included). Parts with a checked listing open that exact product page, where you add it to your cart as usual; the rest open a ready-made shop search. You tick each part as it arrives, parts you probably have at home are listed separately, and "Copy the parts list" gives you the whole list to paste anywhere. **Can't find it?** on each part asks Claude for a replacement that will still work.

**Stuck? Show it.** Take a photo of your build in the Ask box, then draw a circle around the part you mean or tap it, and ask your question. The page tells you how as soon as the photo opens; you can undo marks and add more photos. **Check my wiring** compares a photo of your wiring with the guide and names any wire in the wrong hole.

Every moving part is described as a hinge, a spin, a slide or a linkage, so any mechanism can be designed, checked and animated.

No made-up bodies: animal and plush exteriors are never drawn as fake 3D shapes. Install guides show a faint outline of the space; previews show real mechanisms (cars, walkers, arms, gadgets), and a toy's bought body only as a see-through outline around what moves.

## Why not just ask a chat?

A good AI chat can describe a project, but it gives you text, and nothing checks that the wiring is safe or that the code matches the wires. This plugin adds what a chat alone does not:

- **Checked before you see it.** A checker script tests every design and refuses to build the guide until mistakes are fixed: 5V going into a 3.3V pin, a pin used twice, code that uses a pin with no wire, a ground rail not joined to the board, an LED with no resistor, an LED or electrolytic capacitor wired the wrong way round, a chip whose power pin has no wire, a coil without its protection diode, motors drawing more than the supply can give. Unsafe requests (mains wiring, loose lithium cells) are refused with a safer option.
- **A 3D guide, not a wall of text.** One wire per step, with the exact holes named, realistic parts and a narrated walkthrough.
- **Everything on one page.** Parts with shop links, the build guide, code steps for your exact board, the circuit and a preview, and the page remembers your progress.
- **Help that already knows your build.** The Ask box knows your parts, your wiring and the step you are on, so you never explain your project again; circle a part on a photo and ask.
- **The same quality every time.** A chat's answer changes with how you word the prompt. The plugin runs the same tested process for every build: about 60 realistic part models, pin maps for each supported board, and fixes from many rounds of testing.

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

- **Jumper or flat wires:** a switch in the (i) panel of the 3D view shows the wires as jumper wires with plugs, or as flat pre-cut wires lying on the board. In flat mode every step also gives the length: how many holes the wire spans, and how long to cut it.
- **Glowing rings:** the two holes for the current wire are ringed in the 3D view, so you see at once where it goes.
- **Narrated walkthrough:** plays every step in order like a build video, with subtitles over the 3D view and a voice where the app supports one.
- **Question box:** ask about the build or anything related to it, by typing, or by voice where the app supports it. The shop links are in the parts list; the question box itself does not look up prices or stock, so for buying questions it gives web-search buttons.
- **Photo check:** when stuck, add a photo of the real build to a question, and circle or tap the part you mean. It compares the photo with the guide, says what looks right or wrong, and asks for another angle when it cannot tell. It can misjudge small details such as which pin a wire is on.
- **Check my wiring:** unplug the power and photograph your wiring; Claude compares it with the guide's numbered wire list and names any wire that is in the wrong hole and where it should go. The wiring page has a "Check wire N" button on every wire step too.
- **Code tab:** from a new computer to working code, one step at a time, for Windows, Mac and Linux, with a beginner mode and a short mode. It includes Wi-Fi setup where the build needs it, a "Copy the whole code" button, an optional free simulator step, and an error helper: paste an error message and it explains it in plain words.
- **Circuit tab:** look up any connection in the finished circuit.
- **Modules:** each feature a build has (Bluetooth, Wi-Fi page, water, servos, sensors, screens, cameras and more) brings its own setup steps, cautions and list of things you need, automatically. Anything else gets custom steps.
- **Difficulty label:** each build page shows Easy, Medium or Hard beside the title; tap it to see why.
- **Guide mode:** a hands-free loop for when you are building. Take a photo of what you are working on and Claude says whether it looks right and what to do next, one step at a time, out loud where the app allows. Ask follow-ups by voice or typing. It works from snapshots, not live video: the pages cannot use a live camera.
- **Hand-off summary:** one button copies where you are in the build and what comes next, to paste into Claude or another AI so it can carry on from there.

## More help while you build

- **Your own parts:** if you already have the parts, send Claude a photo of each module's pin side (with a coin for scale). The guide then follows your module's exact pin order, size and colour, and your servo's wire colours. Parts you skip use the standard version.
- **Check all, step by step:** when your parts arrive, Claude asks for a photo of each one and checks it against the parts list. **Check my build, step by step** does the same for the finished build, then gives one summary. "Which part is in your photo?" lets you say what a photo shows.
- **Checkpoints:** every six wires, a reminder to compare your last few wires with the 3D view and give each a gentle tug.
- **Your changes:** tell the Ask box about a change, such as a different pin, and it is saved and shown on the steps from there on. "Copy update request" gives you a message to paste in the chat where the page was made; Claude rebuilds the same page and you carry on from the same step. You can also just ask for any change in that chat.
- **Remembers you:** your place, your ticks and your earlier questions are kept on your device, so the page opens where you left off.
- **Read aloud:** answers in the Ask box can be read out loud.
- **Easy to see:** dark mode follows your phone, the 3D view opens full screen, and Re-centre brings the model back.
- **Raspberry Pi builds:** an optional step makes the build start by itself whenever it gets power, with no computer.

The first question in the Ask box asks you to let the page use Claude; choose Allow (Allow once is enough).

## What it supports in this version

- Boards: Raspberry Pi with the 40-pin header, drawn as a Pi Zero 2 W (the default); Raspberry Pi Pico W and Pico 2 W; ESP32 DevKit V1 (30 pins), ESP32-S3 DevKitC-1 and Seeed XIAO ESP32C3; Arduino Nano and Uno R3; Arduino UNO R4 WiFi. Each is drawn to its real size with its pins labelled as printed, and checked with its own rules (3.3V or 5V pins, input-only and flash pins, analogue inputs, current limits). ESP32 and Arduino builds get an Arduino sketch and Arduino IDE set-up steps (Pico builds too); Pi builds get Python.
- Talking toys on a stand (the base-box design) use the Pi. Two boards working together are not designed yet.
- Bench parts drawn in detail: I2S amplifier, I2S microphone, DFPlayer Mini MP3 module, push button, LED with resistor, micro servo, speaker. About 60 common modules have realistic 3D models, including: ultrasonic and laser distance sensors, PIR and radar motion sensors, temperature, humidity and pressure sensors, soil, water, gas, light, sound and line sensors, motion sensors (MPU6050), GPS, RFID readers, keypads, joysticks, rotary encoders, touch buttons, load cells (HX711), current sensors, clocks, SD card readers, Bluetooth and LoRa radios, screens (OLED, LCD, TFT, e-paper, 7-segment, LED matrix), relays, buzzers, motor and stepper drivers (L298N, TB6612FNG, DRV8833, A4988, ULN2003), servo drivers (PCA9685), MOSFET switches, buck converters, and addressable LED strips and rings. Other single-row plug-in modules are drawn as a labelled board.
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
- Building pages needs a session that can run code. The body search and checked shop links need web search; without it, parts get shop search links only.
- Builds are sized for a breadboard: a typical table build is about 15 to 20 cm long, cars and toy bodies are bigger. Very small soldered builds (perfboard or a custom circuit board) are not designed yet.
- The simulator step covers the code and wiring; it cannot test your own Wi-Fi network.
- Schematics from photos can be misread, most often hand drawings; that is why Claude shows what it read and waits for you to confirm. KiCad (.kicad_sch) and LTspice (.asc) drawing files give the parts only: send the netlist export for the connections.
- A schematic with no board in it (a 555 blinker, say) is built around an Arduino Nano used as its 5V USB supply, for circuits up to 5V and about 400 mA.
- Flat wires are drawn for wires that run from hole to hole on the breadboard; wires to boards and parts off the breadboard stay jumper wires.

## Not in this version

- Other boards (Arduino Mega, Leonardo, Nano Every, Nano ESP32, other ESP32 boards), two boards working together, plain 12V LED strips, and analogue sensors on the Pi. Mains wiring and loose lithium cells are left out on purpose.
- Whether a walker balances or a mechanism is strong enough is not checked.
- Downloadable video files.
- Compact soldered layouts for tiny gadgets.

## Gallery

Pages the plugin made for its example builds (designed and checked by software, not built for real yet):

| Robot car: 3D build guide (flat wires) | Robot car: preview | Plant waterer: flat wires |
|---|---|---|
| ![Robot car 3D build guide](docs/gallery/robot-car-build-guide.jpg) | ![Robot car preview](docs/gallery/robot-car-preview.jpg) | ![Plant waterer with flat wires](docs/gallery/plant-waterer-flat-wires.jpg) |
| **Plant waterer: Code tab** | **Pet feeder: Start tab** | **Pet feeder: preview** |
| ![Plant waterer Code tab](docs/gallery/plant-waterer-code.jpg) | ![Pet feeder Start tab](docs/gallery/pet-feeder-start.jpg) | ![Pet feeder preview](docs/gallery/pet-feeder-preview.jpg) |

Built something with it? Open an [issue](../../issues) with a photo and the build you asked for, and it can be added here.

## Feedback

It is a beta, so reports help a lot: open an [issue](../../issues) with the build you asked for and where it went wrong.
