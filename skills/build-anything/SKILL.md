---
name: build-anything
description: >
  This skill should be used first whenever the user describes anything they want to build with a Raspberry Pi,
  a Raspberry Pi Pico, an ESP32 or an Arduino, or any small electronics build where the board is not chosen yet, whatever it is: a toy,
  robot, vehicle, walking robot, pet feeder, plant waterer, lamp, door opener, gadget, "I want to make", "can you
  design", "how do I build". Also use it when the user sends a schematic to build: a photo or screenshot of a circuit diagram,
  a KiCad, LTspice or SPICE file, "build this circuit", "help me wire this schematic". It chooses the board, decides which parts of the plugin to use and in what order, so
  every build gets the full set: circuit, body, install guide, finished preview and printable parts.
metadata:
  version: "0.3.0"
---

# Build anything

Every request gets the same full set of outputs, whatever the thing is:

1. **Circuit** (bench-wiring-guide): parts, schematic, checked wiring, starter code.
2. **Body** (body-install-guide): a real body or case found by web search, with a fit check.
3. **Install guide** (body-install-guide): table test with the final parts, then everything fitted into the body, with a narrated walkthrough.
4. **Finished preview** (finished-preview): the finished build doing what was asked, animated, with sound.
5. **Printable parts** (printable-parts): brackets, plates and holders as STL files, for toys in the base-box design (none yet for on-board builds).

Read the skills named below before using them. Run them in this order, because each one feeds the next.

## When the message is the app's example prompt

The Claude app may fill the chat box with an example such as "I want to build a robot car with Arduino" (sometimes marked "(Example)" or in brackets), and people often type their own idea after it without deleting it.

- **Only the example** (with or without "(Example)" or brackets): treat it as a demo request. Build the example straight away, with no questions, as a normal full build. End the reply with: "That was a demo. Now describe your own build in your own words, for example a talking toy, a plant waterer or a door alarm."
- **The example plus the person's own words**: the example is leftover text. Ignore it and build only what the person added. If their words are too short to tell what they want (one or two words), ask one short question with two choices: the example build, or their idea in a sentence.
- Never build both, and never mention that the text was pre-filled unless the person asks.

## Work fast: the person is waiting

Time to the finished page matters as much as the page. Every build and every change follows these rules:

- **Reply in seconds first.** Before any search or file work, send one short message: what you will build, the board, and that the page takes a few minutes.
- **Read only what you need.** Load only the skills this build uses. Search reference files (`grep -n`) for the part or field you need instead of reading them whole. Never reload a skill or reference you already read in this chat.
- **Start each spec from the closest example** in that skill's `examples/` folder: copy it and change what differs, rather than writing from nothing.
- **Bodies: at most two web searches.** For gadgets, vehicles and cases, start from well-known kits and plain project boxes and search only to confirm size and price. Give two or three choices in one short message and wait for the pick; build nothing that depends on the body before it.
- **Build everything with ONE command**, which runs every builder, prints every problem together and makes the one-page hub:
  ```
  python3 scripts/build_all.py OUT --title "Talking parrot" --wiring wiring.json --onboard onboard.json --preview preview.json
  ```
  (`--install` instead of `--onboard` for a base-box toy, `--parts parts.json` only for base-box toys.) Fix every reported problem in one pass, then run the same command once more.
- **Publish once:** publish `OUT/page` as one artifact, then declare its abilities once. The publish result already lists them, so do not call `read_declaration` as well.
- **Changes later are small jobs:** edit only the spec the change touches, re-run the same `build_all.py` command into the same folder, and republish the same artifact. Republishing keeps the abilities, so do not declare them again. Do not search again, reload skills or re-read references, and reply in one or two lines.
- Keep explanations short while working; the page carries the detail.

## When the person has not allowed web access or the page's Ask box

The build uses web search and page fetches (bodies, real product listings, prices). Claude's app can ask the person first, with choices such as Allow once or Always allow. If a search or fetch is refused or blocked:
- Tell the person in one or two plain sentences, the first time only: the build looks up real parts and prices on the web; to get them, choose Allow (Allow once is enough) when Claude asks, or turn web search on for this chat; then ask again. Name no setting path you have not seen.
- Carry on with what works without it: design and check the circuit, build every page, and give each part `"buy"` search words and a `"check"` line in place of `"options"` listings. Say in the delivery message that the parts have shop searches instead of checked listings, and that they can ask for "real product listings" once web access is allowed.

When you deliver the page, add one line about its Ask box: the first question asks the person to let the page use Claude; choose Allow (Allow once is enough). If they say the Ask box will not answer or says it was not allowed, tell them to tap Try again (or reload the page) and choose Allow, and answer their question here in the chat meanwhile.

## The Code tab

`make_hub.py` (and `build_all.py`) add a Code tab by themselves whenever the build has code. Tabs come in build order: Build guide, Code, Preview (then 3D parts), with Circuit last. When a build has a Build guide, the person wires the circuit there (its table test repeats every wire), so `make_hub.py` shows the wiring page as a look-up tab named Circuit, with a line saying so; never tell them to wire it twice. A build with no Build guide keeps the step-by-step Wiring tab: Wiring, Code, Preview. It takes the person from a new computer to working code in one guided flow: get the computer ready (with a blinking-light test upload first), put the build's code on the board, try it. Each step carries its own commands and the code, a "You should see" check, fixes and an Ask box, for Windows, Mac and Linux, in a beginner mode and a checklist mode. To make it exact, give the circuit spec `"libraries"` (Arduino Library Manager names), `"edits"` (what to change in the code before uploading, such as Wi-Fi details), `"works_when"` (what the person sees when it works), `"upload_power"` and `"run_power"` (what to unplug while uploading and how to power it to run) and `"tune"` (adjustments after the first run, such as setting a sensor threshold). Keep files the code reads (sounds and the like) in the home folder as `~/name.wav` (in Python `os.path.expanduser("~/name.wav")`), so the Code tab adds a step to copy them and the code works whatever username the person chose. In the delivery message, tell the person the Code tab walks them through putting the code on the board.

## Difficulty and the wiring check

`make_hub.py` puts an Easy, Medium or Hard label beside the title, worked out from the board (Arduino, ESP32, Raspberry Pi), sound parts, a toy body, the number of wires, soldering and Wi-Fi setup; tapping it shows the reasons. It prints a `LEVEL:` line. Say the level in one short sentence of the delivery message. When the level is Hard and the person says they are new to this, also offer the easier route in one sentence (an Arduino or ESP32 version, or the same build without the toy body first), without refusing the build they asked for. To set the level yourself, give any spec `"difficulty": {"level": "Medium", "why": ["reason", "reason"]}`.

Every page with wiring steps has "Check my wiring": the person unplugs the power and photographs their wiring, and Claude compares it with the guide's numbered wire list, then names each wrong wire, where it is and where it goes. On the wiring page each wire step also has "Check wire N with a photo". Mention it in the delivery message for beginners: "When you finish wiring, tap Check my wiring and take a photo."

## Modules: everything the person meets, from A to Z

A build is only finished when a beginner can get from an empty table to using it every day without leaving the guide. `assets/modules.json` holds a module for each feature that needs more than wiring and an upload: Bluetooth (HC-05, ESP32, BLE), a Wi-Fi control page, online services and keys, infrared remotes, servos, steppers, drive motors, water and pumps, soldering, lithium batteries, relays, heat, lasers, soil, distance, motion, temperature, gas, weight, tilt, GPS, card readers, small screens, text screens, LED strips, memory cards, clock modules, cameras, 3D-printed parts and everyday use. `make_hub.py` attaches the ones a build's parts and code call for, with nothing to write:
- their steps appear in the Code tab under "Set up and use" (pairing a phone, the first water test, calibrating a sensor...);
- their cautions and the tools and things the person must have appear when the person taps the Easy, Medium or Hard label, which then also says "read first";
- they count toward the level.

`make_hub.py` prints `MODULES:`, `ALSO NEEDED:` and, for any part no module knows, `NO MODULE FOR:`. Read those lines every time. Then walk the build from A to Z as a first-timer and make sure the guide answers each of these; where it does not, add it:
1. Buying: every part, and everything a part needs to work (batteries, a memory card, a cable, an adapter).
2. Tools and skills: anything to solder, drill, cut, glue or print. Say so before they buy.
3. Checking the parts when they arrive, and which look-alike parts are wrong.
4. Wiring, and power: what powers what, and what to switch off while uploading.
5. Code: every line the person must change, and every account, key or file they must supply.
6. First test: what should happen, in what order, and what to do when it does not.
7. Controlling it: the phone app, web page, remote or buttons, with the exact commands.
8. Calibration: any number that differs from one part or room to the next.
9. Mounting: fitting it into the body or case without pulling wires loose.
10. Everyday use: switching on and off, charging or changing batteries, storing it, changing the code later.
11. Safety: water, heat, lithium batteries, lasers, moving parts, and never wall-socket power.

For anything a module does not cover (a part in `NO MODULE FOR:`, or a step that is special to this idea), add `"use_steps"` to the circuit spec: a list of `{"title": "...", "text": "what to do, in order", "see": "what they should see", "fixes": ["problem: fix", ...]}`. They are shown after the module steps, unless a step says when it belongs: `"when": "before_code"` (an account, a key, a hub to set up before the code is pasted), `"when": "before_try"` (a card to prepare, a part to fit, a sensor to trim before the first try) or `"when": "after"` (the default). A step can also carry `"if"` or `"ifnot"`, a pattern tested against the parts and the code, so it shows only when it applies. Write them the way the modules are written: one action per sentence, the exact names of buttons and menus, what success looks like, and the two or three most likely problems. To switch a module off when it does not fit, or on when the detection missed it, set `"modules": {"off": ["id"], "on": ["id"]}`. When the same gap shows up in more than one build, add a module to `modules.json` instead.

In the delivery message, say the level, what else they need (from `ALSO NEEDED:`), and one line on anything to read first.

### What every built page now gives the builder (no spec changes needed)

- Do not repeat in `tune` or `use_steps` what a module already adds: the soil, line-sensor, wheels and servo modules already include calibration, trimmer and direction checks. Only add steps for what is specific to this build.
- A gadget that listens and answers with AI (a talking desk buddy, a voice assistant) is a Raspberry Pi build on the on-board design with `"power": "wall"`, not a base-box toy.
- A key file the code reads (an API key) is made on the Pi by your own `use_steps` step; the Code tab never offers to copy a file whose name contains key, token or secret.

- **Start tab** (first in the hub): one path of up to five stops (get the parts, a quick win getting the board to answer in the Code tab before any wiring, build, put the code on, switch on and try), with a tick for each and the parts as a checklist. It reads the parts from the Build guide's spec.
- **Safety check before power.** A step whose title says it switches on or tests (for example "First run", "First drive", "Test on the table", "Switch it on") and the bench guide's last card show a checklist; Next stays off until every box is ticked. Name such steps plainly so the check appears; wiring steps (with holes) never get it.
- **Not working?** under every step, with the usual causes for that kind of step and an Ask button that names the step. A checkpoint note appears every six wires.
- **Can't find it?** beside every part (Parts list and Start tab): asks Claude for a replacement that keeps the wiring.
- **3D focus:** finished wires fade back so the new one stands out.
- **Jumper or flat wires:** a switch at the top of the 3D view's (i) panel (bench guide and on-board table test) shows hole-to-hole wires as flat pre-cut wires lying on the board, and each step then gives the span in holes and the length to cut. The choice is remembered on the device. Mention it in the delivery message for builds with many breadboard wires.
- **Try it in a simulator first:** for Arduino Uno/Nano, ESP32 (DevKit, S3, XIAO C3) and Pico builds, the scripts make a Wokwi diagram (`SIMULATOR:` line) and the Code tab's first, optional step shows how to run the code in Wokwi's free online simulator before the parts arrive. Parts Wokwi lacks (motors, drivers, amplifiers) are left out and named.
- **Print or save as PDF / Copy the parts list** at the top of the Parts list (and on the Start tab): a printable build sheet with tick boxes for every part and step, plus the code; the parts list copies as rows to paste into a spreadsheet.
- **Wire colours by role:** a ground wire drawn red becomes black and a power wire drawn black becomes red (`COLOURS:` line).
- **Code tab:** a Copy the whole code button at the top, and pasted error text is explained at once (missing library, upload mode, port busy, brownout, I2C not found and more) before asking.

### What the scripts now check and add for you

- **The sketch and the wiring must agree.** A pin named in the code (`const int TFT_CS = 5;`, `#define`, `SoftwareSerial(rx, tx)`, `Serial2.begin(..., rx, tx)`) must have a wire, and its name must match the part pin the wire reaches (CS on CS, not DC; LEFT on the left sensor). SPI data wires must not be crossed (MOSI to the part's data-in pin), and a part's TX must meet the board's RX. Fix the wiring or the numbers when the script says so.
- **Jumper ends are worked out for you** (`JUMPERS:` line). A male end goes into a breadboard hole or a socket (Uno headers, a servo plug); a female end goes onto a male pin (the Pi's GPIO header, a module's header pins off the breadboard). Steps that need a female-to-male or female-to-female jumper say so, and the parts list gets the count of each kind. A part's own lead or a screw terminal needs no jumper; say "terminal" in the step text when a module pin is a screw terminal.
- **Leads that meet two or more wires off the breadboard** get a lever connector (Wago 221) step and a parts entry (`PART ADDED:`); screw terminals get a how-to line.
- **Every placed part needs a parts entry**, or the Parts tab never tells the builder to buy it.
- **LEDs, polarity and power**: a two-pin LED `device` with no resistor in its net, an LED or electrolytic capacitor with its `+`/`A` pin on ground and its `-`/`K` pin on a supply or signal, and a `module` or `device` whose power pins have no wire at all (skipped for parts with `"from"`) are refused with a plain message.
- **Libraries**: every `#include` the Library Manager provides is added to `"libraries"` automatically (`LIBRARY ADDED:`). Fix any `UNKNOWN INCLUDE` by naming its library.
- **Real sizes on the breadboard**: modules are drawn like the real boards, often wider than their pins. When boards would sit on top of each other, the script prints one column plan for all of them: apply it (wires follow, since they name pins).
- **Holes in every step**: the pages add the exact holes to each wire step ("Holes: b6 to g48") and a placement sentence the first time a part is used ("First press the MP3 player in: row e, columns 18 to 25..."). Do not write hole numbers into the step text yourself.
- **Resistors in a wire**: place a `"resistor"` part (`"value": "1k"`) and wire board pin to one leg, the other leg to the part. A DFPlayer's RX on a 5V board requires it.
- **Parts that must face outward in a case**: see body-install-guide, "Panel parts".

## Buying the parts

Every page's Parts tab shows one card per part: what it is for, what to check, then the exact listings, with shop searches underneath only as a fallback. A search result is not a match, so every part that is bought gets at least one listing that has been opened and checked. No affiliate links. For every entry in `"parts"` (the circuit spec, and the body in the install or on-board spec):
- Checked starting points: for the newer boards and parts (Pico 2 W, UNO R4 WiFi, XIAO ESP32C3, presence radar, laser distance sensor, air sensor, temperature probe, LoRa radio, e-paper, colour touchscreen, joystick, rotary knob) run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/build-anything/scripts/known_listings.py "<part name>"`. It prints listings that were opened and checked on the month shown, with their notes, and says which shops were sold out. Re-open each page before using it (price and stock change), keep its note, and use it as the first option only if the page still confirms the details; if it does not, or the part is "not_listed", search as below. US shops only: for another region, search.
- Find listings with web search, at the same time as the rest of the research (run the searches together). Prefer a maker shop or a brand's own store (the official maker, Adafruit, SparkFun, Pololu, DFRobot, Seeed, Waveshare, ProtoSupplies, Robu, The Pi Hut, Core Electronics...): their pages stay up for years and state the details. Amazon is fine when no maker shop sells the part, but use only a clean product link that came back from the search (`/dp/` and the item code, nothing after it).
- Open every listing's page before adding it (WebFetch), and add it only when the page itself confirms all of: the same chip or model; the voltage the build uses (a pump run from 6V must say up to 6V, not 3V); the pin names the guide wires; what is in the box; and that it is in stock or orderable. Leave out anything marked sold out, discontinued, "no longer stocked" or retired, and any page that is a 404. Never add a link you made up, edited or did not open.
- When a page leaves out something that matters (whether header pins come soldered, whether motor wires are attached, what the wires end in), keep the listing only with a one-line `"note"` saying what to check or do, such as "Its screw terminals are sold separately and need soldering." Prefer the version a beginner can use without soldering when one exists (for example a board "with headers"). When the pins differ from the guide, the note says: "Pins are in a different order. If you buy this one, tell Claude in the build chat so the guide matches it."
- Each listing: `{"title": "brand and product name as the shop writes it", "shop": "...", "specs": "the details that matter for this guide: voltage, pins, size, pack size", "price": "$3.95", "url": "https://...", "note": "optional"}`. Give the price per item and how many are needed when that is not one ("$1.50 each", "You need 2."). 1 to 4 listings per part, all real alternatives for the same part.
- List everything the person must have to finish, including what a part needs to work: the batteries for a battery holder, the memory card for a Pi, the cable for the board. `build_guide.py` prints BATTERIES MISSING for a holder without batteries.
- One part, one kind of thing: "options" are alternatives, so never put two different items (a motor and its wheel, a breadboard and its wires, a power bank and its cable) in one part. Split them into separate parts.
- Use `"buy": false` with a `"note"` for household things (tape, cable ties, a food tub) and for parts that come inside another part's kit ("Included with the chassis kit (part 1)"). When a kit you list includes other parts, its listing's note says which parts to skip.
- Set `"shop_checked"` at the top of the circuit spec to the month and year ("December 2026"), and set `"buy"` (the fallback search words: the model name, not a description) and `"check"` (the one line to check before buying). Set `"shop_region"` only when the person has said where they live or shop (us, in, uk, ca, au, eu), and pick listings from shops that deliver there.
- `build_guide.py` prints NO EXACT LISTING for any part still without one. Fix every one before publishing, and in the delivery message say in one line if any part could only get a search (and why).

In the chat reply that lists the parts, give each part its first listing as a Markdown link with its price, and say once that the Parts tab has the other choices.

## Optional: match the guide to the person's own parts (photos)

Modules from different sellers differ: pin order and printed names (HC-SR04, L298N, relay boards, sensor breakouts), board size, mounting holes, wire colours (servos: brown/red/orange or black/red/white) and connector types. A wrong pin order means wrong wiring, so offer this once, in the same message as the body choices (never as an extra round on its own):

> Optional: if you already have the parts, send a photo of each module so the guide matches your exact ones. For each, one photo of the pin side, close enough to read the printed labels, with a coin or ruler beside it. For servos, one photo showing the wire colours. Parts you skip use the standard version.

List only the parts where it matters (modules with pin headers, servos, motors with a driver, sensors, displays). Never ask for the board itself (its pinout is fixed) or for passive parts (resistors, wires, buttons, LEDs).

When photos arrive:
1. Read each module's printed pin names left to right as they sit on the breadboard, and put them in that order in the part's `"pins"`, using the names exactly as printed. Set `"roles"` for the new names. If a label cannot be read clearly, ask for a sharper photo of just that part, and never guess.
2. Estimate the size from the coin or ruler (a US quarter is 24.3 mm, a 1 euro coin 23.3 mm, a 1 rupee coin 21.9 mm) and update the part's size and the body fit, and the board's colour where the spec has one.
   Give each module its real look too: set its `"label"` to the model printed on it (HC-SR04, L298N, MPU6050...), its `"look"` when it is one of the parts listed in the bench guide's spec-format.md, and its `"color"` to the nearest of blue, red, green, purple or black, so the 3D shows the person's own board.
3. Use the real servo wire colours in the steps ("brown to GND").
4. Note any chip name printed on the board that needs a different library or driver, and change the code and steps to match.
5. Rebuild with `build_all.py` (the checker re-checks every wire against the new pin order), then say in one or two lines what changed, for example: "Your sensor's pins are VCC, TRIG, ECHO, GND (the usual order), and your driver's are in a different order, so the wiring steps now follow yours."

Photos are used only to read these details; do not describe the person's room or anything else in them.
Photos sent later, after the page exists, are handled the same way: update the specs, re-run the same `build_all.py` command, republish the same page.

## Start from a schematic, a photo or a circuit file

Some people already have the circuit: a diagram from a book or website, a photo of a hand drawing, or a KiCad or LTspice file. Use it instead of designing from an idea, then give them everything else the plugin gives (checks, 3D guide, code, parts with shop links, Ask box).

1. **Read it.**
   - A file (`.net` KiCad netlist export, `.cir`/`.sp`/`.spice` or LTspice netlist text, `.kicad_sch`, `.asc`): run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/build-anything/scripts/read_schematic.py <file> /tmp/schematic.json`. It prints every part and, for netlists, every connection. For `.kicad_sch` and `.asc` it can read the parts but not the connections: ask once for the netlist export it names (KiCad: File > Export > Netlist; LTspice: View > SPICE Netlist, copied into a text file), or a clear photo.
   - A photo or screenshot: read it yourself. List every part with its reference and value, and every connection pin to pin. Follow dots: crossing lines without a dot do not connect. Never guess a value or pin you cannot read clearly; list it as unclear.
2. **Check with the person before building (one message).** Show what was read as a short numbered list in plain words ("R1 220 ohm: from D13 to LED1's long leg"), then the unclear items, and ask them to reply "looks right" or correct any line. Do not build until they confirm. This is the step that catches misreads.
3. **Turn it into the build spec.** Use the board in the schematic when it is a supported one (map its pin names); a different board gets the closest supported one, said once. A circuit with no board (a 555 blinker, a transistor switch) still needs one of the supported boards: use an Arduino Nano as its 5V USB supply when the circuit runs on 5V or less and draws under 400 mA, and say so; otherwise tell the person this version always builds around a board. Map the parts:
   - Resistors: `"type": "resistor"` with their `"value"`.
   - LEDs: the `led` part (it has its 330 ohm resistor) when the schematic has one resistor in series with the LED; otherwise a two-pin `device` labelled with "LED" and pins `+` `-`, plus its resistor.
   - Chips in a DIP package (NE555, ULN2003, 74HC595, L293D): a `module` with `"rows": 2` and `"row_gap": 0.3`, `"label"` its part number. With the notch on the left, the far row holds pins N down to N/2+1 (left to right) and the near row pins 1 to N/2, so list them that way: an 8-pin chip is `["8","7","6","5","1","2","3","4"]`, using the pin names from its datasheet (`VCC`, `DIS`, `THR`, `CV`, `GND`, `TRIG`, `OUT`, `RESET` for a 555). Say in the step that the notch points left.
   - Transistors and voltage regulators: a three-pin `module` labelled with the part number, pins in the order printed on the flat face (for a 2N2222 in TO-92: E, B, C), and say which way the flat face points.
   - Capacitors and diodes: a two-pin `device` labelled with the value ("10 uF electrolytic capacitor", "1N4007 diode"), pins `+` `-` (or `A` `K`).
   - Sensors, displays, drivers and anything on a module board: the usual parts from the bench guide.
4. **Build and deliver as usual** with `build_all.py`. The checker then also catches what a drawing can hide: an LED with no resistor, an LED or electrolytic capacitor wired the wrong way round, a chip whose power pin has no wire, 5V into a 3.3V pin. If it reports one of these, tell the person plainly that their schematic has it and how the guide fixes it.

## Before the design: one short scope line

Start the first reply to a build request with one short, plain line (no heading, no bold, no warning symbols), then go straight on:

"Works best for small low-voltage builds with a Raspberry Pi, Pico, ESP32 or Arduino (toys, robots, cars, home gadgets); not for mains wiring, loose lithium batteries, drones, heavy or high-power machines, medical or safety-critical uses. Checked by software, not tested on real hardware."

Say it once per build, not in every reply. If the request falls in the "not for" list, say which part in one sentence and offer the closest safe version instead of designing it.

## Choose the board

Every build runs on one board. Choose it from what the build has to do, unless the person already named one:

- **Raspberry Pi** (`"board": "pi-zero-2w"`, the default): speech, voice recognition, talking to an AI, a camera that recognises things, screens with rich graphics, Python. It needs a proper 5V supply and takes about 30 seconds to start.
- **ESP32** (`"esp32-devkit"`, the ESP32 DevKit V1 with 30 pins): Wi-Fi or Bluetooth gadgets, control from a phone or app, battery gadgets that sleep between events (deep sleep: on the DevKit V1 board, 4 x AA last about one to two weeks, because its USB chip and regulator stay on; say so when the person asks for longer), cheap sensors that report somewhere, simple sound clips over I2S. 3.3V pins.
- **ESP32-S3** (`"esp32-s3"`, the 44-pin ESP32-S3 DevKitC-1 and its copies): when the person asks for or owns an ESP32-S3. Same jobs as the ESP32, with USB-C. The guide wires only one row of its pins, so keep the build to about 15 signal wires.
- **XIAO ESP32C3** (`"xiao-esp32c3"`, Seeed Studio's thumb-sized board): when the person asks for a XIAO or wants the smallest possible Wi-Fi build (a wearable, a sensor in a tiny case). Only 11 signal pins, Wi-Fi and Bluetooth Low Energy, no classic Bluetooth.
- **Raspberry Pi Pico** (`"pico-w"`: the Pico W or Pico 2 W, also the plain Pico and Pico 2): when the person asks for a Pico, or wants a small, cheap 3.3V board with Wi-Fi and plenty of pins. Good for sensors, screens, motors through a driver, and a control page over Wi-Fi. Programmed from the Arduino app like the ESP32. Not for Bluetooth or I2S sound in this version (use the ESP32), and it is not a full Raspberry Pi: no Linux, camera or speech.
- **Arduino** (`"arduino-nano"` on the breadboard, or `"arduino-uno"` beside it): simple, instant, reliable control of servos, motors, LEDs and sensors, analogue sensors read directly, 5V hobby modules, no networking. Prefer the Nano for anything that moves (it is small and sits on the breadboard); the Uno when the person already has one. Use `"arduino-uno-r4"` when the person has or asks for an Arduino UNO R4 WiFi (or R4 Minima), or wants an Arduino with Wi-Fi: same sockets as the Uno, but each pin gives only about 8 mA.

Right after the scope line, say in one line which board you chose and why, for example: "Board: Arduino Nano, because the car only needs simple instant motor control and a 5V distance sensor." If the person named a board that cannot do the job (an Arduino that should talk, or record a voice), say so in one sentence and offer the board that can.

### Boards people ask for that this version cannot draw yet

The guide can only draw and safety-check the eight boards above. When the person names another board, never pretend and never reuse its pin names on a supported board: say in one sentence that this version cannot draw that board yet, then design on the closest supported board, say which, and put that board in the parts list.

- **ESP32-C6, other XIAO boards (ESP32S3, ESP32C6, RP2040), Super Mini boards, Arduino Nano ESP32**: use the ESP32 DevKit V1. The code is the same family but the pin numbers are not, so the person must build with the DevKit V1 the guide lists. Matter, Thread and Zigbee need a C6 or H2 chip and cannot be done on the DevKit V1: say so.
- **Arduino UNO Q, Raspberry Pi 5, 4 or 3**: for Linux, AI or camera work use the Raspberry Pi path (drawn as a Zero 2 W; the 40-pin header is the same on the bigger Pis, which need a bigger power supply, and some code libraries differ on a Pi 5: say so).
- **Boards with a screen built in** (Cheap Yellow Display ESP32-2432S028R, M5Stack, T-Display, round AMOLED boards): when the person already has one and wants only code for it, make a code-only build: a JSON file with `"board": "esp32-devkit"` (the same Arduino board setup), `"board_name"` (their board, such as "Cheap Yellow Display (ESP32-2432S028R)"), `"code"` written for the board's fixed screen pins (Cheap Yellow Display: screen on HSPI, SCK 14, MISO 12, MOSI 13, CS 15, DC 2, backlight 21; touch on 25, 32, 33, 36, 39), `"libraries"`, `"parts"` (the board and a USB cable) and any `"use_steps"`. Build it with `build_all.py OUT --title "..." --code-only code.json` (add `--preview` if useful): the hub gets the Code tab with every step, and nothing has to be wired or bought again. Only when they still need to buy something, use the ESP32 DevKit with a separate screen from the parts list.
- **Ready-made firmware** (ESPHome, WLED, Meshtastic, Tasmota): this version writes its own code for the build. Say that flashing that firmware is not covered; the wiring guide for the same parts still helps.

Two boards working together (a Pi with an Arduino helper, an ESP32 talking to a Pi) are not designed in this version. If asked, say so in one sentence and design the build on the one board that covers it best.

Talking or listening toys on the base box are Pi only. Everything else (on-board builds, gadgets, cars) can use any of the eight boards.

## Step 1: understand the build as parts that move

Break the request into three lists before designing anything:

- **What it senses or is told:** a button, a timer, a sensor, voice, an app.
- **What moves, and how:** every moving part is one of four kinds.
  - a **hinge** (swings: a jaw, a lid, a leg joint, steering, a flap), driven by a servo
  - a **spin** (keeps turning: a wheel, a fan, an agitator, a turntable), driven by a gear motor or a continuous servo
  - a **slide** (moves in a straight line: a gate, a drawer, a pusher), driven by a servo with a link or a linear actuator
  - a **linkage** (a rod joining two arms, such as a tie rod or a leg crank), described in the install guide
- **What it gives out:** sound, speech, light, food, water, a message.

If the person did not say how something should move, choose the simplest version that does what they asked and say what you chose.

## Step 2: the circuit

For a toy on the base box (step 3), skip this step: `build_install.py` writes that circuit itself, and its stage 1 is the bench test, so do not make a separate breadboard guide. For everything else, use bench-wiring-guide, with the chosen board in the spec's `board` field. Detailed part types cover common audio and servo parts. Anything else is a `module` (on the breadboard) or a `device` (off it), with every pin given a role, so any part can be used. Motors, pumps and fans always go through a driver or relay on their own supply, with grounds joined. Many servos go on a PCA9685 servo driver, each servo a `device` with one `plug` pin wired to a channel.

Keep breadboard parts in columns 11 to 30 when you can (with an ESP32, columns 20 to 30; with a Nano, 18 to 30; with a Pico, 22 to 30; with an ESP32-S3, 27 to 30; with a XIAO, 10 to 30, because the board itself fills the left end), so a half-size breadboard fits inside the body. When the script's column plan moves parts further right, use the full-size breadboard.

## Step 3: choose the install design

- **Base box (Pi only):** a toy or puppet that sits on a stand with up to 3 servos and a speaker inside. Use `build_install.py`. It repeats the person, plays its own sound, or both (`behaviour`), and starts from a push button or a PIR motion sensor (`trigger`). For a body that hangs on a wall (a fish on a plaque), use the base box too: the box screws to the wall like a small shelf, with the body on its lid as usual. Say so in the reply, because the base-box fit check assumes an upright body.
- **On board:** everything else: vehicles, walking robots, gadgets in a case, anything mains-free that carries its own parts or has a base big enough for the deck. Use `build_onboard.py`, placing each off-board part by slot or by exact position, with a note saying how to fit it.

Search the web for real bodies, cases or chassis that suit the build, whatever the build is (a puppet, a robot chassis, a food container, a project box, a lamp shade). Recommend two or three, each with its size, price, what already moves or helps, and one drawback, say which fits the goal best and why, and let the person choose. Then build everything around the one they chose:

- its inside size goes into the fit check and the layout (estimated from the listing until they measure it)
- its general shape and colours shape the preview model and the install outline, as an original illustration of that kind of thing, never a copy of the product's design or any character
- if they later pick a different one, rebuild the install guide and the preview from the new size and shape

Fix every fit problem the script reports, or report it to the person before they buy anything.

## Step 4: the finished preview

Use finished-preview in action mode for mechanical builds (vehicles, walkers, arms, boxes, gadgets). Never draw a made-up animal or plush body: see its realism rule. Toys and puppets on the base box get a mechanism view: the body is a faint see-through outline over the base box, showing what moves (the script says MECHANISM VIEW); an organic shell on a mechanism (a walking duck) shows the mechanism only, with its legs and frame marked `"skin": false`. Pass the same `model` to the install guide: there it becomes a thin outline, and decorative pieces are left out.

## Step 5: printable parts

Use printable-parts for the base-box toy design (1 to 3 servos on a spine rod). It makes only four parts: servo plates, rod flanges, speaker ring and electronics tray. For on-board builds (vehicles, walking robots, arms, gadgets in a case, wall boxes) it has no parts made for them. When one of the four really fits (a servo plate for a servo held flat, a speaker ring for a speaker behind a grille), make just those with `only` (see printable-parts), never the electronics tray. Otherwise list the brackets, couplers, deck plate and mounts the install guide calls for, say plainly they are not available as STL files yet, point to the brackets that come with the chosen kit or suggest a ready-made part where one exists (for example a shaft coupler or a motor bracket), and do not promise STL files. Do not run it just to produce unused files.

## Publishing: one page for the whole build

Put all the pages into one all-in-one page with tabs, so the person gets one link and lands on the build guide. `build_all.py` (above) builds every page and the hub in one run; `make_hub.py` alone is only for joining pages that are already built:

```
python3 scripts/make_hub.py OUT_DIR --title "Talking parrot" --guide install.html --preview preview.html --wiring wiring.html --parts parts.html
```

Publish the hub folder as ONE artifact from files (index.html, guide.html, preview.html, wiring.html, parts.html), not as separate artifacts. Right after the first publish, switch on its abilities once: `tts`, `sample` with images allowed, and `dictation`. Every tab gets them. With images allowed, the Ask box's Photo button opens the camera, then lets the person circle or tap the part they mean, add up to 6 photos and type or speak the question before sending. The build guide tab opens first; Preview, Wiring and 3D parts are one tap away. Send the STL files after the page, as files to download.

## Changes after delivery

End the reply that delivers a build with one plain line: "Want anything changed? Just tell me here, and I'll update this same page."

When the person asks for a change (in this chat, or by pasting a message that starts "Please update my build:", which the page's Ask box gives them):
1. Change the spec that the request touches (circuit, body, install, preview), re-run its script and fix anything it reports. A different body means a new fit check; a new part means the circuit check again. When the request names a part model or board colour, set that part's `"label"`, `"look"` and `"color"` to match, so the rebuilt page draws the real part. When a part changes, find new `"options"` listings for it too.
2. Re-run the same `build_all.py` command into the same folder, and republish the SAME artifact (its slug and current version), not a new one, so the person's link keeps working. Abilities stay switched on; confirm with `read_declaration`.
3. Keep the build's title the same: the page keeps the person's place and their noted changes under it, so the updated guide reopens at the matching step. If the pasted request names the step they are on, say which step of the updated guide to continue from.
4. Small changes the person noted in the Ask box ("Your changes", such as a different pin) are already handled on the page. Fold any they list into the rebuilt design so the guide and code match them.
5. Say in one or two lines what changed and which tab to look at.

In the reply, give one line on each tab: Build guide (start here), Preview (what it will do), Circuit (a look-up page for the schematic and every wire; it is the step-by-step Wiring tab only when there is no Build guide), 3D parts (only with a 3D printer). Always end the reply with this line, so nobody misses the photo checks: "When your parts arrive, open the Parts list and tap Check all, step by step. When you finish wiring, tap Check my wiring. Both are also under the Ask box."

## Limits to state plainly

- Low voltage only: no mains wiring, no bare lithium cells (ready-made protected packs are fine).
- One board per build: one of the eight boards above. Two boards together are not designed yet.
- When the person asks to control something on mains power (a bedside lamp, a heater, a fan that plugs into the wall), say in one sentence that the plugin does not wire mains, then offer the safe version and build that: a certified smart plug the Pi or ESP32 switches over the network (no wiring), or a USB or battery light switched through a relay. The build scripts reject specs that wire mains or any supply above 12V.
- Designs are checked by scripts, not bench-tested. Models are drawn unseen, so ask the person to say what looks wrong.
- The fit check uses boxes for parts and estimated body sizes until the person measures.
- Whether a walking robot balances, or a mechanism has enough force, cannot be checked by the scripts. Say so when it matters.
