# Maker Build Guide

<sub>Status: beta. Please report where you get stuck.</sub>

![Demo: an automatic pet feeder guide, from the Start tab and 3D build steps to the finished preview](maker-build-guide-demo.gif)

<sub>[Watch the demo video (MP4)](maker-build-guide-demo.mp4)</sub>

<sub>Works best for small low-voltage builds with a Raspberry Pi, Raspberry Pi Pico, ESP32 (DevKit, S3, XIAO C3 or LOLIN S2 Mini) or Arduino (Nano, Nano on a Nano I/O shield, Uno, UNO R4 WiFi): toys, robots, cars and home gadgets. Not for mains wiring, loose lithium cells wired up by you (kits that come with their own battery holder, charging board and charger are fine, with a safety note), drones or anything that flies, heavy or high-power machines, or medical and safety-critical uses. Wiring is checked by software; listed projects were built by their authors; the plugin's own printed designs are not yet built by anyone, and sizes are estimates until you measure.</sub>

Describe a small Raspberry Pi, Pico, ESP32 or Arduino project in plain words and get the guides to build it, readable on a phone.

**Proven first.** The plugin takes the most proven road to what you asked for. Electronics are always checked wire by wire. For anything with a body or moving parts it looks first for something people have already built: a toy it knows how to open, a published project, or a bought kit. Only when none of these fits does it offer its own printed design, marked experimental. Every Start tab says how proven your build is: **Proven: the author built this** (with anything the guide changed from the author's build listed), **Proven: others have rewired this toy**, **Proven parts: a bought kit, checked wiring**, **Checked: wiring and code**, or **Experimental: nobody has built this yet** (with the reasons).

Describe anything you want to build: a toy, a robot, a car, a walking robot, a pet feeder, a gadget. It picks the board that suits the job (a Raspberry Pi for speech, AI and cameras; an ESP32 for Wi-Fi, Bluetooth and battery gadgets; an Arduino for simple, instant control of motors, servos and sensors) and says why. It gives you everything the build needs, on one page you can open on a phone: a parts list with shop links, the circuit, a 3D guide that adds one wire per step, beginner code steps, and help when you get stuck. Toys and robots also get a real body found online with a fit check, an install guide, an animated preview with sound, and printable parts.

**Already have a circuit?** Send a photo or screenshot of a schematic, a KiCad netlist, or an LTspice or SPICE netlist instead of an idea. Claude lists every part and connection it read and waits for you to confirm or correct it, then builds the same checked guide, code and parts list from it. Chips such as the 555 timer, transistors, capacitors and diodes are placed on the breadboard too.

The page opens on a **Start** tab: five or six stops from parts to a working build, with a tick for each. Every step has a **Not working?** helper, and nothing is switched on before a short safety check. You can try the code in a free online simulator (Wokwi) before the parts arrive, and print the whole build as a checklist.

**Parts and shop links.** The shopping list names every part with what to check before you buy (voltage, pins, what is included). Parts with a checked listing open that exact product page, where you add it to your cart as usual; the rest open a ready-made shop search. You tick each part as it arrives, parts you probably have at home are listed separately, and "Copy the parts list" gives you the whole list to paste anywhere. **Can't find it?** on each part asks Claude for a replacement that will still work.

**Stuck? Show it.** Take a photo of your build in the Ask box, then draw a circle around the part you mean or tap it, and ask your question. The page tells you how as soon as the photo opens; you can undo marks and add more photos. **Check my wiring** compares a photo of your wiring with the guide and names any wire in the wrong hole.

**Pick from projects people have already built.** Say "show me projects" and you get a gallery of published builds, each checked for this plugin: a supported board, a written guide with the connections, a licence, parts still sold, and proof that people have built it. There are robot cars and kits (Raspberry Pi, Arduino, ESP32), walking robots (Otto DIY, the Sesame quadruped with its OLED face, mePed, hexapod, spider and dog kits), arms and moving things (MeArm, EEZYbotARM, an animatronic eye, a clock that writes the time, a clock with floating hands), and home gadgets (e-paper dashboards, a planet display, an LED pixel-art clock, weather stations, a door alarm). Each one is labelled beginner, intermediate or advanced, with the kind (bought kit, the author's parts put together in 3D, the author's printed parts, or electronics only), the board, soldering and build time. Search and filter it on your phone, tap **Copy my request**, paste it in the chat, and you get the full checked guide built from the author's own page, with credit. When you describe an idea instead, the plugin checks this list first.

**Start from a project you found.** Paste the link of a build someone already published (Hackster, Instructables, GitHub, a blog; for a YouTube video, its written guide or parts list). Claude reads every page of the author's instructions first (every step of an Instructables guide, every build log, the README and docs of a repository), then the parts, wiring and what the code does, shows you what it read, and after you confirm turns it into the same checked 3D guide, with its own wording and code, a credit and link to the original on the Start tab (with the project's licence linked, and its share-alike or non-commercial terms in plain words when it has them), and a list of anything it changed. The mechanical build is covered too: a kit goes through the Build guide, and a project with its own printed parts gets a Mechanics tab that shows the author's parts in 3D step by step (when their licence allows; with no licence or a no-changes licence, the steps are given in words with links to the author's pictures), with the assembly order and a link to the author's picture for every step. The guide follows every one of the author's steps, in the author's order: each step says which of the author's steps it covers ("The author's step 3 of 9") and links to it, and any author step it leaves out (the shopping list, say) is listed with the reason. The first guide is complete: it always has the wiring, the code and a preview, so you never have to ask for a missing tab. If the author also published an assembly file (a STEP export from their CAD program, a FreeCAD file, an IGES file or a 3MF assembly), that tab shows their build put together, servos, board and screws included when the author drew them, each step's parts appearing exactly where the author's file has them. When that model includes the board, the wiring happens there too: the wiring steps draw each wire inside the real robot, with the body turned see-through, and the checked circuit becomes a **Circuit** look-up tab with the shopping list and the photo check. The **Preview** tab then shows the author's own robot moving as the author's code moves it (Otto walks, its feet tipping and lifting it off the floor), in its real colours, with shadows. When a file sits on a site that needs a login (Printables, Thingiverse), Claude asks for that one file only, by its exact name, and says to scroll past the print files to find it. Only when the author's parts cannot be used (no files, a licence that does not allow it, or a part their body needs is no longer sold) is the plugin's own design offered instead, marked experimental and sized to the author's measurements.

**A new brain for a toy you already own.** Keep the toy's body, motors and speaker and swap only its circuit board for a Raspberry Pi, Pico, ESP32 or Arduino. An **Open the toy** tab walks you through opening it, finding each motor, speaker and battery wire, and proving each one with a single AA battery before it gets a label; the wiring tab then uses those labels. Profiles, built from published teardowns, for Big Mouth Billy Bass, the Squawkers McCaw parrot, the 1998 Furby and toy radio-controlled cars; any other battery toy goes by your own photos of its insides. Battery toys only, joined with lever connectors, no soldering needed.

**Mechanics, built solid (experimental).** When no proven toy, project or kit fits, and you choose it, a **Mechanics** tab of the plugin's own printed design, marked experimental and starting with a fit test piece: a four-legged walking robot (with or without a claw), a robot arm, a gripper, a lever, flap, jaw or wing, and now builds put together from checked building blocks for your own request, such as a six- or eight-legged walker, a pan-tilt head for a camera or sensor, a turntable or flapping wings. The tab shows the mechanical build as clearly as the wiring: how each servo is held by its two screws, how its horn sits in the part it moves and which screws fix it, every bracket and standoff, one 3D step at a time. Then you move each joint with a slider, or tap **Watch it work** and see the finished build move, with Pause at any moment. For these builds the **Preview** tab shows the same real parts, servos and screws moving, not a simplified model. The Build guide draws the same printed frame, with the electronics on its deck, and ends with a **Watch it work** player. You get the STL files to print, with a small fit test piece to print first. No 3D printer? Send the files to a printing service, a library or a makerspace, or buy the ready-made kit or bracket the page names. Everything is built the way real hobby robots are: printed or bought parts, screws, nuts and standoffs. Never glue, cardboard, rubber bands or craft sticks.

Every moving part is described as a hinge, a spin, a slide or a linkage, so any mechanism can be designed, checked and animated.

No made-up bodies: animal and plush exteriors are never drawn as fake 3D shapes. Install guides show a faint outline of the space; previews show real mechanisms (cars, walkers, arms, gadgets), and a toy's bought body only as a see-through outline around what moves.

## Why not just ask a chat?

A good AI chat can describe a project, but it gives you text, and nothing checks that the wiring is safe or that the code matches the wires. This plugin adds what a chat alone does not:

- **Checked before you see it.** A checker script tests every design and refuses to build the guide until mistakes are fixed: 5V going into a 3.3V pin, a pin used twice, code that uses a pin with no wire, a ground rail not joined to the board, an LED with no resistor, an LED or electrolytic capacitor wired the wrong way round, a chip whose power pin has no wire, a coil without its protection diode, motors drawing more than the supply can give. Unsafe requests (mains wiring, loose lithium cells) are refused with a safer option.
- **A 3D guide, not a wall of text.** One wire per step, with the exact holes named, realistic parts and a narrated walkthrough.
- **Everything on one page.** Parts with shop links, the build guide, code steps for your exact board, the circuit and a preview, and the page remembers your progress.
- **Help that already knows your build.** The Ask box knows your parts, your wiring and the step you are on, so you never explain your project again; circle a part on a photo and ask. The Mechanics tab has the same Ask box, with an "Ask about this step" button: it knows the printed parts, their sizes, the screws and the step you are on, and sends a picture of the 3D view as you see it, so "which way does this face?" makes sense. For a published project it also knows the author's step links and licence, and says so when only the author's pictures can tell. It is one chat across all tabs.
- **The same quality every time.** A chat's answer changes with how you word the prompt. The plugin runs the same tested process for every build: about 60 realistic part models, pin maps for each supported board, and fixes from many rounds of testing.

## Install

- **Claude on the web (claude.ai) or Claude Desktop:** [download maker-build-guide.plugin](https://github.com/maker-build-guide/maker-build-guide/releases/latest/download/maker-build-guide.plugin) (one tap starts the download). In Claude, open **Customize**, go to **Plugins** and upload the file. Keep code execution and web search turned on in Settings, since the plugin uses them to build your page and find parts.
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
3. **Finished preview.** Draws an animated 3D model of the toy, shaped and coloured for the chosen body, with sound, Play and Pause. For builds with a Mechanics tab it shows the real printed parts, servos and screws moving instead, doing what the starter code does: a walker trots with diagonal legs together at the code's angles and pace, its feet on the floor with shadows; an arm picks something up on one side and puts it down on the other; a gripper opens, closes and holds. Only parts that have a servo or motor move, at the code's own angles and timings; a car's turns follow its wheel speeds, and what it reacts to (a wall) stands where the code's distance puts it. You can record a phrase and hear it repeated through a small-speaker sound.

4. **Printable parts.** Generates STL files for the servo plates, rod flange, speaker ring and electronics tray, sized for the build, with a print sheet.

5. **Mechanics.** Designs the moving parts as solid printable parts and builds the Mechanics tab, laid out like the wiring guide (the 3D view and the step on one screen, Back / Ask / Next always at hand, full screen, 3D on the left and the step on the right when the phone is sideways): a 3D assembly guide for every servo, horn, bracket and screw, the joints moving within their checked limits, the print list, the screws to buy, and ready-made alternatives. Before you see it, a script checks that every part is a closed printable solid, that nothing collides anywhere in each joint's swing (screw heads and tips included), that the servos are strong enough with room to spare, that a walker clears the ground and that an arm cannot tip over. The starter code sets every servo to its middle first, so the joints are built straight.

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

- Boards: Raspberry Pi with the 40-pin header, drawn as a Pi Zero 2 W (the default); Raspberry Pi Pico W and Pico 2 W; ESP32 DevKit V1 (30 pins), ESP32-S3 DevKitC-1, Seeed XIAO ESP32C3 and LOLIN S2 Mini (ESP32-S2, stands beside the breadboard); Arduino Nano and Uno R3; Arduino UNO R4 WiFi; and an Arduino Nano on a Nano I/O shield (XD-212 style), for builds where every part plugs onto the shield's G V S pin rows with no breadboard, as on Otto: servos plug straight onto their row, sensors and the battery take female jumpers, and 4 rechargeable NiMH AA cells on a V pin run it all (the on-board deck guide cannot draw the shield yet). Each is drawn to its real size with its pins labelled as printed, and checked with its own rules (3.3V or 5V pins, input-only and flash pins, analogue inputs, current limits). ESP32 and Arduino builds get an Arduino sketch and Arduino IDE set-up steps (Pico builds too); Pi builds get Python.
- Talking toys on a stand (the base-box design) use the Pi. Two boards working together are not designed yet.
- Bench parts drawn in detail: I2S amplifier, I2S microphone, DFPlayer Mini MP3 module, push button, LED with resistor, micro servo, speaker. About 60 common modules have realistic 3D models, including: ultrasonic and laser distance sensors, PIR and radar motion sensors, temperature, humidity and pressure sensors, soil, water, gas, light, sound and line sensors, motion sensors (MPU6050), GPS, RFID readers, keypads, joysticks, rotary encoders, touch buttons, load cells (HX711), current sensors, clocks, SD card readers, Bluetooth and LoRa radios, screens (OLED, LCD, TFT, e-paper, 7-segment, LED matrix), relays, buzzers, motor and stepper drivers (L298N, TB6612FNG, DRV8833, A4988, ULN2003), servo drivers (PCA9685), MOSFET switches, buck converters, and addressable LED strips and rings. Other single-row plug-in modules are drawn as a labelled board.
- Any other part: boards, motors, pumps, fans and battery packs are described by their pins and what each pin does, and the checker applies the same safety rules to them.
- Mechanics: a four-legged walker (8 micro servos, or 9 with a claw under the front), a 4-servo robot arm with gripper on a board, a gripper on its own, and single servo joints that bolt down flat or clamp onto a threaded rod (the spine of a talking toy, with printed arms that reach into the beak, jaw or wings). Building blocks for other servo builds: a base plate with up to 8 chains of brackets, arms, links and platforms (up to 18 servos), checked the same way: six- and eight-legged walkers (eight legs need a 220 mm printer bed), pan-tilt heads, turntables, wings, flat arms. MG90S or SG90 micro servos.
- Install designs: a toy on a stand (1 to 3 servos and a speaker in the body, electronics in a base box, the servos clamped on a threaded rod with nuts), or everything on board for things that move (robot cars and rovers: motors and battery on the floor, the board and breadboard on a deck).
- Sound: the toy repeats what it hears, plays its own sound, or repeats you and then makes its own sound, as asked. It starts from a push button or a PIR motion sensor. The preview has eight synthesized calls (bark, meow, squawk, chirp, growl, roar, quack, beep) and speech.
- Preview body: built for each request from simple pieces, starting from a bird, four-legged, upright or fish skeleton. Vehicles drive the route from their starter code, with turning wheels and motor sound.

## Good to know

- It's in beta: every guide is checked by the built-in checker before you see it. Photos and feedback from your real builds are very welcome and help make it better.
- The plugin's own mechanical parts are designed and checked by software and have not been printed by anyone yet, so they are marked experimental and offered only when no proven toy, project or kit fits. Print the small fit test piece first: it shows in a few minutes whether your servo and printer match.
- The project list holds facts and links, checked in December 2026; each guide is built from the author's live page, so a page that changed or vanished is caught when you pick it. Kits whose motors and servos plug into the kit's own board (Freenove, SunFounder, ELEGOO, CamJam) can't be drawn plug by plug: their cards and guides say to follow the kit's manual for those plugs, and the plugin checks every wire it does draw. Two projects (Otto DIY and Sesame) come with the author's 3D file of the whole robot, so the Mechanics tab shows every step with the real parts in their real places, the wires drawn inside the robot, and the Preview shows the robot moving as the author's code moves it (on the spot: its feet don't step forward). Sesame's file is on GitHub and is fetched for you; Otto's is on Printables, which needs a free login: Claude asks for that one file by its exact name, you download it once and attach it in the chat. The print files (STL) are only needed when you print, from the same page. The other projects show the author's printed parts one by one.
- Starting from a schematic? Claude shows you what it read and waits for your OK before building, so nothing is guessed. For KiCad or LTspice files, send the netlist export to get every connection.
- The four toy profiles come from teardowns other people published (each is credited on its page). Nobody on this project has opened those toys, and versions differ, so every wire is proved with a single AA battery before you use it. The same goes for a build started from a project link: its author built it, this guide's version of it has not been built.

## Not in this version

- A put-together view of another author's robot from part files alone (STL): those files do not say where each part sits, so the parts are shown one by one with the author's pictures linked. With the author's STEP or 3MF assembly file the robot is shown put together, wired and moving. Reading a STEP, FreeCAD or IGES file needs a free CAD library (about 150 MB), which Claude installs itself the first time; you install nothing. Slicer print plates and closed CAD formats (SolidWorks, CATIA, Inventor, Fusion, Onshape) cannot be used for this: export or find a STEP version, and the plugin tells you so when it meets one.

- Toys that plug into the wall, hobby-grade RC cars with a steering servo and speed controller, the 2012 and 2023 Furbys, and motors with more than two wires. A new board is not fitted back inside the toy by a script.

- Other boards (Arduino Mega, Leonardo, Nano Every, Nano ESP32, ESP32-CAM, ESP8266 and other ESP32 boards), two boards working together, plain 12V LED strips, and analogue sensors on the Pi. Mains wiring and loose lithium cells in your own wiring are left out on purpose.
- Wheels with steering, gears, belts, sliding rails, push-rod linkages, humanoids, sculpted bodies, and servos bigger than micro size. For those the plugin points you to a ready-made kit.
- A walker's gait is a starting point in the code, to be tuned on the real robot. Mechanisms outside the Mechanics tab are not checked for strength. A build made from the building blocks has a new layout each time: the page says so, and the fit test piece comes first.
- Downloadable video files.
- Compact soldered layouts for tiny gadgets.

## Gallery

Pages the plugin made for its example builds (designed and checked by software, not built for real yet):

| Robot car: 3D build guide (flat wires) | Robot car: preview | Plant waterer: flat wires |
|---|---|---|
| ![Robot car 3D build guide](docs/gallery/robot-car-build-guide.jpg) | ![Robot car preview](docs/gallery/robot-car-preview.jpg) | ![Plant waterer with flat wires](docs/gallery/plant-waterer-flat-wires.jpg) |
| **Plant waterer: Code tab** | **Pet feeder: Start tab** | **Pet feeder: preview** |
| ![Plant waterer Code tab](docs/gallery/plant-waterer-code.jpg) | ![Pet feeder Start tab](docs/gallery/pet-feeder-start.jpg) | ![Pet feeder preview](docs/gallery/pet-feeder-preview.jpg) |
| **Walker: Mechanics tab** | **Walker: fitting a knee servo** | **Robot arm: bolting on the gripper** |
| ![Four-legged walker in the Mechanics tab](docs/gallery/walker-mechanics-legs.jpg) | ![Knee servo going into its hip bracket](docs/gallery/walker-mechanics-knee-servo.jpg) | ![Robot arm gripper step](docs/gallery/robot-arm-mechanics.jpg) |

Built something with it? Open an [issue](../../issues) with a photo and the build you asked for, and it can be added here.

## Feedback

It is a beta, so reports help a lot: open an [issue](../../issues) with the build you asked for and where it went wrong.
