# Spec format

The spec is one JSON object. `scripts/build_guide.py` checks it and writes it into the guide page.

## Top-level fields

| Field | Required | Meaning |
|---|---|---|
| `board` | no | The board: `"pi-zero-2w"` (Raspberry Pi Zero 2 W, the default), `"esp32-devkit"` (ESP32 DevKit V1, DOIT, 30 pins), `"arduino-nano"`, `"arduino-uno"` (Uno R3), `"arduino-uno-r4"` (UNO R4 WiFi; the R4 Minima has the same sockets), `"esp32-s3"` (ESP32-S3 DevKitC-1 and its 44-pin copies), `"xiao-esp32c3"` (Seeed Studio XIAO ESP32C3), `"lolin-s2-mini"` (LOLIN / Wemos S2 Mini, ESP32-S2), `"nano-shield"` (an Arduino Nano on a Nano I/O shield, XD-212 style; see parts-library.md) or `"pico-w"` (Raspberry Pi Pico W or Pico 2 W; the plain Pico and Pico 2 have the same pins). Any other value is refused. |
| `wifi` | no | `true` when the ESP32 sketch uses Wi-Fi. Then an analogue sensor on an ADC2 pin is an error (ADC2 stops while Wi-Fi is on). |
| `title` | yes | Page title, for example "Talking parrot: wiring guide". |
| `goal` | yes | The person's goal in their own words. Shown under the title. |
| `parts` | yes | Shopping list: `[{"name": "...", "why": "...", "buy": "...", "check": "..."}]`. Include the board, breadboard, wires and supply. Optional `"buy"`: the exact words to search shops for (model plus the detail that matters, such as "HC-SR04 5V ultrasonic sensor"); the name is used when it is missing; `false` for things the person has at home (tape, glue, scissors) or that come inside another part's kit, with a `"note"` the card shows instead ("Included with the chassis kit (part 1)."). Optional `"check"`: one short line for parts sold in different versions, such as "5V version, pins labelled VCC, Trig, Echo, Gnd". Optional `"options"`: 1 to 5 real product listings, each `{"title", "shop", "specs", "price", "url", "note"}` (title and an https url required, no tracking or affiliate parameters); every listing must be a page that was opened and matches the part (see build-anything, Buying the parts); options are alternatives for one part, so split different items into separate parts. The Parts tab shows one card per part, with the listings first and the searches underneath as a fallback. |
| `libraries` | no | Arduino builds: the exact Library Manager names the sketch needs, such as `["Adafruit SSD1306", "Adafruit GFX Library"]`. The Code tab lists each with a copy button. Without it, names quoted after `install` in the `install` lines are used. |
| `edits` | no | Lines telling the person what to change in the code before uploading, such as "Put your Wi-Fi name and password in WIFI_NAME and WIFI_PASS.". The Code tab also finds lines like `"YOUR_WIFI"` by itself. |
| `works_when` | no | One or two sentences on what the person sees when the code works, such as "The car drives forward and turns away when your hand is 20 cm in front of the sensor." The Code tab's last check uses it (else `code_intro`). |
| `tune` | no | Steps for adjusting the build after it runs, one sentence each, such as "Hold the sensor in the air and note the Soil number, then in a glass of water; set DRY halfway between them and upload again." Each becomes a Fine-tune step at the end of the Code tab. |
| `board_usb` | no | The board's USB socket when the one you list differs from the board's usual one, such as `"micro-USB"` for a Nano copy with a Micro-USB socket. The Code tab names it for the cable. |
| `upload_power` | no | What to switch off or unplug while uploading, as a phrase, such as "unplug the pump's 5V USB adapter". Without it the Code tab says it from the parts (battery, motors, pump). |
| `run_power` | no | How to power the build to run it, as full sentences, such as "Plug the Nano's cable into the power bank, then switch the AA battery pack on." |
| `difficulty` | no | Overrides the Easy, Medium or Hard label on the build page: `{"level": "Medium", "why": ["reason", "reason"]}`. Without it the label is worked out from the board, sound parts, toy body, wire count, soldering and Wi-Fi. |
| `use_steps` | no | Extra "Set up and use" steps for the Code tab, for anything the modules do not cover: `[{"title": "...", "text": "...", "see": "...", "fixes": ["problem: fix"]}]`. See build-anything, Modules. |
| `modules` | no | `{"off": ["id"], "on": ["id"]}` to drop or force a feature module from `build-anything/assets/modules.json`. |
| `shop_checked` | no | Month and year the listings in `"options"` were checked, such as "December 2026". |
| `shop_region` | no | Which shops the Buy buttons search: "us" (default: Amazon, AliExpress, Adafruit), "in" (Amazon.in, Robu, Robocraze), "uk" (Amazon UK, The Pi Hut, AliExpress), "ca", "au", "eu". Set it only when the person has said where they live or where they buy. |
| `place` | yes | Parts drawn in 3D and available to wire. See below. |
| `steps` | yes | Wiring steps in order. See below. |
| `extra_checks` | no | Design-specific notes: `[{"status": "pass" or "watch", "text": "..."}]`. |
| `pi_plug` | no | Pi only. One sentence per part that plugs straight into the Pi with no breadboard wire, such as a camera ribbon or a USB speaker: `["Plug the camera ribbon into the Pi's camera connector, contacts toward the board."]`. Place the part as a `device` with a `free` pin so it is drawn and listed. The install guide makes each one a step before the table test. |
| `power_label` | no | Label on the Pi's power supply, for example "5V 3A USB power" (the default). If a converter or battery feeds the Pi's 5V pin instead, say so here, for example "6V pack through the 5V converter", and list no USB supply: the checker refuses two supplies on the 5V line. The on-board install design always gives the Pi its own power bank, so there the Pi must not be fed through its 5V pin. On the ESP32 and Arduino this is the board's USB supply (a USB power bank or adapter); a battery pack feeds them through `VIN` instead (ESP32 5 to 12V through its AMS1117 regulator, Nano and Uno 7 to 12V), never straight into `3V3` or `5V`. |
| `code_intro` | no | One or two sentences saying what the starter code does. |
| `config` | no | Pi only: lines to add to `/boot/firmware/config.txt`. Refused for other boards. |
| `install` | no | Pi: install commands, one per line. ESP32 and Arduino: the Arduino IDE set-up, one step per line: the board package (ESP32: "esp32 by Espressif Systems" in Boards Manager, which Arduino IDE 2 lists with no extra set-up; add "if it is not listed, add https://espressif.github.io/arduino-esp32/package_esp32_index.json under File > Preferences > Additional boards manager URLs"), each library from Library Manager (ESP32Servo, Servo, Adafruit PWM Servo Driver, Adafruit SSD1306, DFRobotDFPlayerMini...), and the board and port to pick under Tools. |
| `code_file`, `code` | no | File name and contents of the starter code: Python on the Pi (`main.py` by default), an Arduino sketch on the other boards (`<title>.ino` by default). |
| `code_note` | no | A short troubleshooting note under the code. |
| `finish` | no | Text shown on the last screen. |

Do not write `checks` or `schematic`. The build script generates both from the wiring. On the ESP32 and Arduino it also writes `board_free` (which side of an ESP32 keeps its free row of holes) and `board_power` (`usb` or `vin`), and adds to the step texts where the board is pressed into the breadboard.

## `place`

Each entry: `{"id": "amp", "type": "max98357a", "col": 14, "label": "Amplifier"}`.

- `id`: short unique name used in steps.
- `label`: optional display name, 40 characters or fewer (it is drawn on a small tag in the 3D view). Give servos a role: "Servo (beak)".
- `col`: breadboard column, 1 to 66. Not used for `servo` and `speaker`, which sit off the board.

| Type | `col` means | Columns it occupies | Pins |
|---|---|---|---|
| `max98357a` | centre pin | col-3 to col+3 | `LRC` `BCLK` `DIN` `GAIN` `SD` `GND` `VIN`, plus `SPK+` `SPK-` (screw terminal) |
| `inmp441` | left pin | col to col+2 | `SD` `VDD` `GND` (top row), `SCK` `WS` `LR` (bottom row) |
| `button` | left leg | col to col+2 (a 6 mm tactile button: legs across the centre gap in rows e and f, two columns apart) | `A` `B` |
| `led` | resistor's free end | col to col+4 | `IN` (through the built-in 330 ohm resistor), `GND`. Optional `"color"`: red, green, yellow, blue, white |
| `module` | first pin | col to col+(pins-1) | Names given in `"pins": [...]`, 1 to 22 of them. Optional `"roles"` (see parts-library.md). Optional `"color"` (blue, red, green, purple, black), `"max_v": {"VCC": 3.3}`, `"ma": 40`. Optional `"look"` draws the module like the real board: hc-sr04, tb6612 (any small motor driver), l298n, pca9685, relay, pir, dht, oled, soil, ir (obstacle), tcrt5000 (line follower), ldr, sound, mpu6050, bmp280, gps, rc522, lcd (16x2), tm1637 (4-digit), max7219 (LED matrix), neopixel (ring, or a label with "strip"), keypad, pot, joystick, encoder, buzzer, buck, mosfet, uln2003, a4988, hc05, ds3231, sdcard, hx711, mq (gas), touch, water, hall, laser, ina219, ld2410 (presence radar), epaper, tft (colour screen), tof (laser distance sensor), ds18b20 (waterproof probe), lora, soilcap (capacitive soil sensor: a black blade on a 3-wire lead; picked automatically when the label says capacitive). Most are also recognised from the label or pin names; any other module is drawn as a board with its label and pin names printed on it, so set `"look"` only for one of these. |
| `servo` | none | off the board, up to 3 | `GND` `5V` `signal` |
| `device` | none | off the board, in rows in front of it | Names in `"pins": [...]`, 1 to 12. Give `"roles"`, optional `"shape"`, `"size"`, `"from"`, `"max_a"`, `"ma"`, `"joined"`. See the roles table in parts-library.md |
| `speaker` | none | off the board, 1 | `+` `-` |
| `dfplayer` | pin 1 (VCC) | col to col+7, across the centre gap | DFPlayer Mini MP3 module, pins as numbered 1 to 16: `VCC` `RX` `TX` `DAC_R` `DAC_L` `SPK_1` `GND` `SPK_2` on the far row, `IO_1` `GND_2` `IO_2` `ADKEY_1` `ADKEY_2` `USB+` `USB-` `BUSY` on the near row (`BUSY` opposite `VCC`). Each pin has two free holes. |

Module and device pins may also have the role `analog` (an analogue output such as a soil sensor's `AOUT`), and modules or devices driven straight from a board pin may give `"pin_ma"` (the current that pin supplies).

Placement rules:

- Leave at least one empty column between parts. Two is easier to wire.
- Pi and Uno: keep columns 1 to 10 free. The board's power wires land on the rails there.
- ESP32 and Nano: the board itself plugs into the left end of the breadboard and fills columns 1 to 18 (ESP32, its legs in 1 to 15) or 1 to 16 (Nano). Start parts at column 20 (ESP32) or 18 (Nano). The script refuses a part on or against those columns.
- Place parts left to right in the order they are wired.

## `steps`

Each entry:

```json
{"title": "Audio bit clock", "color": "yellow", "text": "Pi pin 12 (GPIO18) to amplifier BCLK.",
 "wires": [{"from": {"pi": 12}, "to": {"part": "amp", "pin": "BCLK"}}]}
```

- `color`: black, red, orange, yellow, green, blue, grey, white, purple, teal, brown. Use red for 5V, orange for 3.3V, black for ground.
- `labels`: optional `["label at the from end", "label at the to end"]`. Without it the page writes "Pin 12 · GPIO18" and "Amplifier BCLK".

Endpoints:

| Endpoint | Meaning |
|---|---|
| `{"pi": 12}` | Pi only. Physical header pin 12. Always use physical pin numbers, never GPIO numbers. |
| `{"board": "D25"}` | A board pin by the label printed on the board, on every board. Pi: a physical number as text (`"11"`), `"GPIO17"`, `"GND"`, `"3V3"` or `"5V"` (becomes `{"pi": n}`). ESP32: `"D23"` or `"GPIO23"`, `"TX2"`, `"VP"`, `"3V3"`, `"GND"`, `"VIN"`, `"EN"`. Nano: `"D2"` to `"D13"`, `"A0"` to `"A7"`, `"5V"`, `"3V3"`, `"VIN"`, `"GND"`, `"RST"`, `"RX0"`, `"TX1"`. Uno: the same names, plus `"SDA"`, `"SCL"`, `"IOREF"`. `"GND"` picks the next ground pin with room. On the ESP32 or Nano the wire lands in the free hole beside the pin, in the same column; on the Uno in its header socket. `{"pi": n}` on another board is refused. |
| `{"part": "amp", "pin": "BCLK"}` | A pin of a placed part. On the breadboard the wire lands in the same column as the pin. |
| `{"rail": "3.3V"}` | The 3.3V rail (top of the board). |
| `{"rail": "5V"}` | The 5V rail (bottom of the board). Fed by the board's 5V pin, or (ESP32, Pico and Arduino boards) by a 5V supply part such as a 5V 3A buck converter, when many servos need more than USB gives; the board then takes its own power from the rail through its VIN, 5V or VBUS pin. |
| `{"rail": "GND"}` | A ground rail. Add `"side": "top"` or `"bottom"` when the other end is a Pi pin or a servo. From a part pin it picks the nearer rail. |

A second wire to the same part pin lands one hole further along the same column, which is how a signal is shared between two parts (see the bit clock in the example).

## What the build script checks

Errors, which stop the build:

- A Pi header pin with more than one wire (or a board pin with more wires than it has free holes: one on the ESP32 and Uno, two or three on the Nano).
- 5V reaching a GPIO pin (more than 5V on the Arduino), a GPIO pin wired straight to power or ground, two GPIO pins wired together.
- Power wired to ground, or 5V wired to 3.3V.
- A rail in use that no matching board pin feeds. Each ground rail needs its own wire from a board GND pin.
- A part with power, ground or a signal pin left unconnected.
- A pin above its `max_v` (the INMP441's 3.3V limit, or any limit in `max_v`).
- A separate supply (`source` pin) reaching a GPIO pin, reaching the board's power pins above 5V (or its 3V3 pin at all), shorted to ground, or not sharing the board's ground. A battery on `VIN` outside the board's range (ESP32 5 to 12V, Nano and Uno 7 to 12V).
- Two different supply voltages wired together.
- Mains wiring: a supply above 12V, or a part name, label or step that names mains, household voltages (110V to 240V), live or neutral wires or a wall socket.
- A `load` pin or supply output left unwired, and a supply whose parts draw more than its `max_a`.
- A servo powered from 3.3V.
- A button that is not wired between a GPIO pin and ground.
- Parts that overlap, touch or run off the breadboard, or sit on the columns of an ESP32 or Nano.
- Starter code (gpiozero on the Pi, an Arduino sketch on the other boards) using a pin no wire goes to.

Per board:

- ESP32: GPIO6 to GPIO11 (the flash chip) and GPIO0 (not on the header); an input-only pin (GPIO34 to GPIO39) driving a servo, LED, driver input or I2C line, or carrying a button (no pull-up); an analogue sensor on a pin without an ADC, or on an ADC2 pin with `"wifi": true`; a 5V output (HC-SR04 echo) into a pin; the ESP32 and the parts on its 3V3 pin needing more than about 500 mA; I2C away from GPIO21 and GPIO22 without `Wire.begin(sda, scl)` in the sketch; flat under-board wires wired after the other side; a sketch that wakes from deep sleep (`esp_sleep_enable_ext0_wakeup`) on a pin that is not an RTC pin.
- Arduino: an analogue sensor on a D pin (A0 to A7 on the Nano, A0 to A5 on the Uno); A6 or A7 used digitally; I2C away from A4 (SDA) and A5 (SCL); a 5V output driving a part that takes 3.3V signals (`max_v` of 3.6V or less, or a part powered from 3.3V) without a level shifter between them; the I2S amplifier or microphone (use a DFPlayer Mini); two or more servos on the board's 5V; more than 40 mA from one pin or 200 mA from all pins; more than 500 mA through the USB input; parts on the 3V3 pin drawing more than it gives (Nano about 50 mA, Uno about 150 mA); a battery feeding VIN with less than 7V.
- ESP32 and Arduino: a part powered above 5.5V whose output or analogue pin reaches a board pin; an analogue sensor sharing its pin with another part's signal (on the Uno the SDA and SCL sockets are A4 and A5); a level shifter turned the wrong way (its `HV` pins on an ESP32 pin, or its `LV` pins on an Arduino pin).
- Pi: an `analog` pin on a GPIO (the Pi has no analogue inputs).
- More wires on one breadboard column than it has holes.

Watch items, which it adds to the guide:

- The estimated peak current and the supply rating to use.
- The servo brown-out warning when servos share the Pi's 5V.
- A floating microphone channel-select pin.
- ESP32: strapping pins (GPIO0, 2, 5, 12, 15), an ADC2 analogue input without Wi-Fi, TX0 and RX0 (the USB serial link), the 3V3 current estimate, and the board's width: one free row of holes on one side only, with the pins on the other side reached by flat wires under the board. When flat wires are needed it also offers the easier ways (two breadboards side by side, or a 30-pin ESP32 expansion board) and adds them to the parts list as an option. A sketch with deep sleep, or a battery on VIN for a build meant to last weeks, gets the battery-life note: the DevKit V1 draws about 5 to 12 mA even in deep sleep.
- Arduino: D13 (the onboard LED), D0 and D1 (the USB upload), 20 to 40 mA from one pin, I2C lines shared with a 3.3V part, AREF in use, a battery on VIN.
- The DFPlayer Mini's RX pin: put a 1k ohm resistor in series (its own wiring diagram does; it cuts noise and protects its 3.3V input from a 5V board).

What it cannot check: whether a real module's pin order matches the library, software faults, and mechanical fit.

## Added in 2.39

| Field or type | Meaning |
|---|---|
| `"type": "resistor"` | A resistor lying in row c, legs in columns `col` and `col+3`, pins `A` and `B`, optional `"value"` such as "1k" (its colour bands are drawn). Use it to put a resistor in a wire: board pin to A, B to the part. |
| `"rows": 2` on a module | A board with two header rows that sits across the centre gap like a chip (TB6612FNG carrier, A4988, DRV8833 boards). List the pins in order: the first half go in the far row (left to right), the second half in the near row. `"row_gap"`: 0.3, 0.5 (default, Pololu/SparkFun TB6612), 0.6 or 0.7 inches between the rows. The guide draws the board across the gap and leaves only the outer holes for wires. |
| `device` looks | Off-board devices are drawn like the real part when the label (or `"look"`) says what they are: a relay module (relay, with COM/NO/NC screw terminals), a wall adapter (12V 2A adapter, power supply), a USB plug with screw terminals, an LED strip, a solenoid lock, an AA holder (4 x AA, cells shown), a power bank, a TCRT5000 line sensor, an e-paper module with its 8-wire cable. |
| `"board_name"` | Code-only builds: the person's own board name shown in the Code tab (see build-anything, built-in screen boards). |
| LED strips | WS2812B / NeoPixel strips and rings are supported as a `device` (or a ring as a `module`) with pins such as 5V, DIN, GND. A long strip gets its own 5V supply sized for it (60 mA per LED at full white), and the script adds the level-shifter, resistor, capacitor and JST pigtail advice. Plain 12V strips are still not designed. |

