# Parts library

The board is chosen first (see build-anything): a Raspberry Pi Zero 2 W (the default), an ESP32 DevKit V1 (30 pins), an Arduino Nano or an Arduino Uno R3. Each has its own pin rules below. The parts further down work with every board unless they say otherwise.

## Pi pin rules

Use physical pin numbers in the spec and in every instruction. Name the GPIO beside it for the code.

| Use | Physical pins |
|---|---|
| 3.3V | 1, 17 |
| 5V | 2, 4 |
| Ground | 6, 9, 14, 20, 25, 30, 34, 39 |
| I2C (displays, servo drivers, many sensors) | 3 (GPIO2 SDA), 5 (GPIO3 SCL) |
| I2S audio | 12 (GPIO18 bit clock), 35 (GPIO19 word clock), 38 (GPIO20 data in from a mic), 40 (GPIO21 data out to an amp) |
| Hardware PWM, best for one or two servos | 32 (GPIO12), 33 (GPIO13) |
| General use, pick these first | 11 (GPIO17), 13 (GPIO27), 15 (GPIO22), 16 (GPIO23), 18 (GPIO24), 22 (GPIO25), 29 (GPIO5), 31 (GPIO6), 36 (GPIO16), 37 (GPIO26) |
| Avoid | 27 and 28 (reserved), 8 and 10 (serial console), 19, 21, 23, 24, 26 if SPI is used |

Rules:

- GPIO pins are 3.3V. Never connect a 5V output to a GPIO pin.
- One wire per header pin. Feed the rails once, then take power and ground from the rails.
- Feed the 3.3V rail from pin 1, the 5V rail from pin 2, the top ground rail from pin 6 and the bottom ground rail from pin 9.

## ESP32 DevKit V1 pin rules (`"board": "esp32-devkit"`)

The common DOIT ESP32 DevKit V1 with 30 pins, about 51.5 x 28.3 mm, two rows of 15 pins 25.4 mm (1 inch) apart. Name pins by the label printed on the board (`D25`), or by GPIO number (`GPIO25`). It plugs into the left end of the breadboard, USB end at column 1, legs in columns 1 to 15; the board reaches column 18.

Printed pins, USB end first. Far row: `VIN` `GND` `D13` `D12` `D14` `D27` `D26` `D25` `D33` `D32` `D35` `D34` `VN` (GPIO39) `VP` (GPIO36) `EN`. Near row: `3V3` `GND` `D15` `D2` `D4` `RX2` (GPIO16) `TX2` (GPIO17) `D5` `D18` `D19` `D21` `RX0` (GPIO3) `TX0` (GPIO1) `D22` `D23`.

| Use | Pins |
|---|---|
| 3.3V out (the AMS1117 regulator: about 500 mA for the ESP32 and everything on 3V3) | `3V3` |
| 5V | `VIN`: the USB 5V when powered by USB; or the input for a 5 to 12V battery pack |
| Ground | `GND` (two) |
| Analogue in, works with Wi-Fi on (ADC1) | `D32` `D33` `D34` `D35` `VP` `VN` |
| Analogue in, only with Wi-Fi off (ADC2) | `D4` `D2` `D15` `D13` `D12` `D14` `D27` `D26` `D25` |
| Input only (no output, no pull-up) | `D34` `D35` `VP` `VN` |
| I2C (default; any free output pins work with `Wire.begin(sda, scl)`) | `D21` SDA, `D22` SCL |
| I2S audio (any free output pins; say which in the steps) | for example `D26` BCLK, `D25` LRC, `D22` DIN |
| General use, pick these first | `D25` `D26` `D27` `D32` `D33` `D4` `D16` (RX2) `D17` (TX2) `D18` `D19` `D23` |
| Avoid | `D12` (strapping: pulled high at start-up it stops the ESP32 booting), `D2` (strapping, onboard LED), `D15` and `D5` (strapping), `TX0` and `RX0` (USB serial). GPIO6 to GPIO11 drive the flash chip and are not on the header. |

Rules:

- The pins are 3.3V. Never connect a 5V output (an HC-SR04 echo, a 5V sensor's output) to them.
- Each pin takes one wire. The board is wide: on one breadboard it leaves one free row of holes on one side only. The script gives the free row to the side with more wires; pins on the other side take short flat (pre-cut, solid-core) jumper wires laid under the board, which go in first, before the board is pressed in. Wire those steps first. Flat wires are fiddly for beginners, so when they are needed the guide also offers the common easier ways: two breadboards side by side with the power-rail strip between them removed and the ESP32 across the joint, or a 30-pin ESP32 expansion board wired with female-to-male jumpers (the script adds a watch line and an optional parts row; the 3D view keeps showing the one-breadboard way). Keep far-side pins (`VIN` row) or near-side pins (`3V3` row) to one side when you can, so no flat wire is needed at all.
- Feed the 3.3V rail from `3V3`, the 5V rail from `VIN` (USB 5V), and each ground rail from a `GND` pin.
- Power: USB from a power bank or 5V USB supply (1A or more), or a battery pack on `VIN` (5 to 12V; 4 x AA is fine), with grounds joined. Never a battery straight to `3V3`.
- Battery life: the DevKit V1 board draws about 5 to 12 mA even in deep sleep (its USB-serial chip, regulator and power LED stay on), so 4 x AA last about one to two weeks of sleeping and waking. Deep sleep wake-up (`esp_sleep_enable_ext0_wakeup`) works only on RTC pins: `D4` `D2` `D15` `D13` `D12` `D14` `D27` `D26` `D25` `D33` `D32` `D35` `D34` `VP` `VN` (the checker refuses others).
- Code: an Arduino sketch. Arduino IDE set-up: Boards Manager "esp32 by Espressif Systems" (Arduino IDE 2 lists it with no extra set-up; not "Arduino ESP32 Boards", which is for Arduino's own Nano ESP32; only if it is missing, add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` under File > Preferences > Additional boards manager URLs), board "DOIT ESP32 DEVKIT V1". Servos: the ESP32Servo library (`myServo.attach(25)`). PWM: `ledcAttach(pin, freq, bits)` (core 3) or `ledcAttachPin(pin, channel)` (core 2). If uploading stops at "Connecting...", hold the BOOT button.

## Seeed Studio XIAO ESP32C3 pin rules (`"board": "xiao-esp32c3"`)

A thumb-sized board (21 x 17.8 mm, two rows of 7 pins 15.24 mm apart, USB-C). It plugs into the left end of the breadboard, USB end at column 1, legs in rows c and g, columns 1 to 7; start other parts at column 10 or later. List the pre-soldered version. Only 11 signal pins, so it suits small builds.

Pins as written in wires and in the sketch, USB end first. Far row: `5V` `GND` `3V3` `D10` `D9` `D8` `D7`. Near row: `D0` `D1` `D2` `D3` `D4` `D5` `D6`.

| Use | Pins |
|---|---|
| Digital input or output, PWM, servo signal | `D1`, `D2`, `D3`, `D6`, `D7`, `D10` first; `D0`, `D8`, `D9` are start-up pins (the page warns) |
| Analogue input | `D0`, `D1`, `D2` (`A0`, `A1`, `A2` in the sketch); not `D3` |
| I2C | `D4` (SDA) and `D5` (SCL), with a plain `Wire.begin()` |
| 3.3V for parts | `3V3` |
| 5V for parts | `5V` (the USB 5V); never feed a supply into it |

Programmed from the Arduino IDE with "esp32 by Espressif Systems", board "XIAO_ESP32C3". Use the D names in the sketch (`const int PUMP_PIN = D10;`). 3.3V pins only. It has Wi-Fi and Bluetooth Low Energy but no classic Bluetooth (the checker refuses `BluetoothSerial`). Power it by USB-C. Other XIAO boards (ESP32S3, ESP32C6, RP2040) are not drawn: their pins differ. Example: `examples/xiao-plant-waterer.json`.

## Nano I/O shield rules (`"board": "nano-shield"`)

An Arduino Nano plugged into a Nano I/O shield (the common XD-212 style, about 57 x 53 mm). Every pin D2 to D13 and A0 to A7 comes out as its own 3-pin row printed G V S: S is the pin itself, V the shield's 5V track and G its ground; a 4-pin power header (5V, GND, 3V3, VIN) sits at one end. Nothing goes on a breadboard: when no part needs one, the page draws none.

- Endpoints: `{"board": "D8"}` (or `"S8"`) is row 8's S pin, `"V8"` and `"G8"` its V and G pins, `"VA0"`/`"GA0"` an analogue row's; a plain `"5V"` or `"GND"` takes the power header first, then a row whose S pin nothing uses. All V pins are one 5V line and all G pins one ground.
- Servos: their 3-wire plug goes straight onto a row (dark wire on G), with no jumper. Write one step per servo with its three wires. Up to 3 can be `servo` parts; with more, give each as a `device` with `"shape": "servo"`, pins `signal`, `5V`, `GND` (roles signal, power, gnd), `"ma": 350` and `"from"` the battery.
- Sensors, buzzers and battery leads with header pins take female-to-female jumpers (the checker counts them). A battery lead ending in header pins: put "header" in its label.
- Power: 4 rechargeable NiMH AA cells (`"source:4.8"`) may feed a V pin, so the servos run from the cells; set `"power_label"` to the battery so the page does not also draw USB power, and say to unplug it before USB is plugged in. 4 alkaline cells (6V and more when new) must go to VIN or the DC jack, never a V pin.
- The code is an ordinary Nano sketch: board "Arduino Nano" in the Arduino IDE, the D and A numbers as usual.
- The on-board (deck) guide cannot draw the shield yet. For a published robot whose 3D model holds the shield, the Mechanics tab draws the wires inside the robot.

## LOLIN S2 Mini pin rules (`"board": "lolin-s2-mini"`)

Wemos/LOLIN's ESP32-S2 board (34.3 x 25.4 mm, USB-C, the D1 mini shape). It has four columns of 8 pins; the inner and outer column on each side are only 2.54 mm apart, so it can never go into a breadboard. The guide stands it beside the breadboard with its header pins pointing up, and every wire to it is a female-to-male jumper (the checker counts them). Pins are printed as plain numbers; write them as `IO<n>`.

Pins, antenna end first, component side up and USB-C at the bottom. Left outer: `EN` `IO3` `IO5` `IO7` `IO9` `IO11` `IO12` `3V3`. Left inner: `IO1` `IO2` `IO4` `IO6` `IO8` `IO10` `IO13` `IO14`. Right inner: `IO40` `IO38` `IO36` `IO34` `IO21` `IO17` `GND` `IO15`. Right outer: `IO39` `IO37` `IO35` `IO33` `IO18` `IO16` `GND` `VBUS`.

| Use | Pins |
|---|---|
| Digital input or output, PWM, servo signal | any `IO` pin; `IO15` also drives the blue LED (fine for an output) |
| Analogue input | `IO1` to `IO10` (ADC1, work with Wi-Fi on); `IO11` to `IO20` are ADC2 and stop reading while Wi-Fi is on |
| I2C | `IO33` (SDA) and `IO35` (SCL), with `Wire.begin(33, 35)` (the board's defaults) |
| 3.3V for parts | `3V3` (ME6211 regulator, about 500 mA shared with the board) |
| 5V | `VBUS` (the USB-C 5V). A 5V supply can feed it, but switch it off before plugging into a computer |

Programmed from the Arduino IDE with "esp32 by Espressif Systems", board "LOLIN S2 Mini". The first upload on a new board: hold 0, press and let go of RST, let go of 0, pick the new port, upload, then press RST. Wi-Fi only: no Bluetooth (the checker refuses Bluetooth code). Many servos (the Sesame robot's 8): feed the 5V rail from a 5V 3A buck converter (or a 5V 3A USB-C supply lead), give each servo `"from"` that supply, and wire the rail to `VBUS` so the board runs from it too. Never run two or more servos from the board's own USB 5V. Examples: `examples/s2-mini-plant-waterer.json`, `examples/s2-mini-obstacle-car.json`.

## ESP32-S3 DevKitC-1 pin rules (`"board": "esp32-s3"`)

The 44-pin ESP32-S3 DevKitC-1 and its common copies (two rows of 22 pins, USB-C). It plugs into the left end of the breadboard, USB end at column 1; start other parts at column 27 or later. Genuine boards and copies differ in width, so **only the far row is ever wired**: its legs go in row b and every pin there has one free hole (row a) on every board. The checker refuses a wire to the near row. One wire per pin: fan out through a rail.

Far row, USB end first (write these names in wires): `GND` `5V` `IO14` `IO13` `IO12` `IO11` `IO10` `IO9` `IO46` `IO3` `IO8` `IO18` `IO17` `IO16` `IO15` `IO7` `IO6` `IO5` `IO4` `RST` `3V3` `3V3`. The board prints plain numbers (IO4 is the pin marked 4); in the sketch a pin is its number.

| Use | Pins |
|---|---|
| Digital input or output, PWM, servo signal | `IO4` to `IO18` on the far row (not `IO46`; avoid `IO3`) |
| Analogue input that works with Wi-Fi on | `IO4`, `IO5`, `IO6`, `IO7`, `IO8`, `IO9`, `IO10` |
| I2C | any two far-row pins, named in the sketch: `Wire.begin(8, 9)` for SDA on IO8 and SCL on IO9 |
| 3.3V for parts | `3V3` |
| 5V for parts | `5V` (the USB 5V) |

Programmed from the Arduino IDE with "esp32 by Espressif Systems", board "ESP32S3 Dev Module"; on boards with two USB-C sockets the upload socket is the one marked UART or COM. Every pin is 3.3V only, so the same rules as the ESP32 apply (HC-SR04P, not HC-SR04). Examples: `examples/esp32-s3-plant-waterer.json`, `examples/esp32-s3-obstacle-car.json`.

## Arduino UNO R4 WiFi pin rules (`"board": "arduino-uno-r4"`)

Same sockets in the same places as the Uno R3 (same pin names in wires and in the sketch, 5V logic, I2C on A4/A5 or SDA/SCL, PWM on D3, D5, D6, D9, D10, D11, analogue on A0 to A5), so every Uno rule below applies, with these differences the checker enforces or the page explains:

- Each pin gives only about 8 mA (60 mA for all pins together), far less than the R3. An LED keeps its resistor (the page warns that 330 ohm is at the limit: 1 kilohm is kinder); anything bigger goes through a driver or transistor.
- USB-C socket. USB and the D0/D1 serial pins are separate, so parts on D0 and D1 do not block uploads.
- VIN takes 6 to 24V. Install "Arduino UNO R4 Boards" from Boards Manager and choose "Arduino UNO R4 WiFi".
- Wi-Fi sketches use `#include <WiFiS3.h>` (not `WiFi.h`). The first power-header socket is BOOT, not for wiring.

Example: `examples/uno-r4-obstacle-car.json`.

## Raspberry Pi Pico W and Pico 2 W pin rules (`"board": "pico-w"`)

One board id covers the Pico W, Pico 2 W, Pico and Pico 2: all four share the 40-pin layout (51 x 21 mm, two rows of 20 pins 17.78 mm apart). Only the W boards have Wi-Fi. The Pico plugs into the left end of the breadboard, USB end at column 1, legs in rows c and h, columns 1 to 20, with two free holes beside every pin. Start other parts at column 22 or later. Always list the version with header pins already soldered ("WH" or "with headers").

It is programmed from the Arduino IDE with the "Raspberry Pi Pico/RP2040/RP2350" package by Earle F. Philhower (Boards Manager URL `https://github.com/earlephilhower/arduino-pico/releases/download/global/package_rp2040_index.json`; not the "Arduino Mbed OS RP2040 Boards" package), board "Raspberry Pi Pico W" or "Raspberry Pi Pico 2W". First upload: hold BOOTSEL while plugging in, port "UF2 Board". The page's Code tab and setup helper write these steps themselves.

Pins as written in wires, USB end first. Far row: `VBUS` `VSYS` `GND` `3V3_EN` `3V3` `ADC_VREF` `GP28` `AGND` `GP27` `GP26` `RUN` `GP22` `GND` `GP21` `GP20` `GP19` `GP18` `GND` `GP17` `GP16`. Near row: `GP0` `GP1` `GND` `GP2` `GP3` `GP4` `GP5` `GND` `GP6` to `GP9` `GND` `GP10` to `GP13` `GND` `GP14` `GP15`. In the sketch a pin is its GP number (`GP15` is `15`); `GP26`, `GP27`, `GP28` are also `A0`, `A1`, `A2`.

| Use | Pins |
|---|---|
| Any digital input or output, PWM, servo signal | `GP0` to `GP22`, `GP26` to `GP28` |
| Analogue input (0 to 3.3V) | `GP26`, `GP27`, `GP28` only |
| I2C | `GP4` (SDA) and `GP5` (SCL); start it with `Wire.setSDA(4); Wire.setSCL(5); Wire.begin();` |
| 3.3V for parts | `3V3`, up to about 300 mA |
| 5V for parts | `VBUS`: the USB 5V, live only while USB power is plugged in |
| Battery input | `VSYS`, 1.8 to 5.5V (3 x AA, or 4 x NiMH AA; four alkaline AA are 6V and too much) |
| Never wire | `3V3_EN`, `ADC_VREF`; GP23, GP24, GP25 and GP29 are inside the board |

Rules the checker enforces: every pin is 3.3V only (a 5V part's output must not reach a GP pin: use the 3.3V HC-SR04P, not the HC-SR04, and power 3.3V sensors from `3V3`); each pin drives about 8 mA comfortably and 12 mA at most, 50 mA for all pins together, so LEDs keep their resistor and anything bigger goes through a driver; motors and servos get their own supply with grounds joined. Not set up on the Pico in this version: I2S sound parts (use a DFPlayer Mini for sound clips) and Bluetooth (use Wi-Fi with `"wifi": true` and a small web page; when the sketch serves one, print the address in `loop()` every few seconds, because the Pico's USB serial port only appears after the sketch starts). Examples: `examples/pico-plant-waterer.json`, `examples/pico-obstacle-car.json`.

## Arduino Nano and Uno pin rules (`"arduino-nano"`, `"arduino-uno"`)

Both use the ATmega328P: 5V pins, programmed from the Arduino IDE (no package to add). The Nano (about 43 x 18 mm, two rows of 15 pins 15.24 mm apart) plugs into the left end of the breadboard, USB end at column 1, legs in rows c and g, columns 1 to 15. The Uno R3 (68.6 x 53.3 mm) sits behind the breadboard like the Pi, and wires plug into its female header sockets.

Nano printed pins, USB end first. Far row: `D12` `D11` `D10` `D9` `D8` `D7` `D6` `D5` `D4` `D3` `D2` `GND` `RST` `RX0` `TX1`. Near row: `D13` `3V3` `AREF` `A0` to `A7` `5V` `RST` `GND` `VIN`. Uno headers: `D0` to `D13`, `GND`, `AREF`, `SDA`, `SCL` (the same pins as A4 and A5) on the digital side; `IOREF` `RESET` `3V3` `5V` `GND` `GND` `VIN` and `A0` to `A5` on the other.

| Use | Pins |
|---|---|
| 5V out (from USB, through a 500 mA fuse) | `5V` |
| 3.3V out, small loads only (Nano about 50 mA, Uno about 150 mA) | `3V3` |
| Battery input, 7 to 12V | `VIN` (not an output) |
| Analogue in | `A0` to `A7` on the Nano (`A6` and `A7` are analogue only), `A0` to `A5` on the Uno |
| I2C | `A4` SDA, `A5` SCL (on the Uno also the `SDA` and `SCL` sockets) |
| PWM (`analogWrite`, motor speed) | `D3` `D5` `D6` `D9` `D10` `D11` |
| Servos (Servo library, any pin; it uses timer 1, so `D9` and `D10` lose PWM) | `D9` `D10` and up |
| General use, pick these first | `D2` to `D12` |
| Avoid | `D0` and `D1` (USB upload), `D13` for inputs (onboard LED) |

Rules:

- The pins are 5V. A 5V sensor (HC-SR04, PIR, most hobby modules) connects straight. 3.3V signals into an Arduino input are fine.
- A 5V output into a part that takes 3.3V signals (radio modules, many 3.3V sensors, anything with `"max_v"` 3.6 or less) needs a level shifter module between them.
- Each pin gives 20 mA safely (40 mA at the very most), 200 mA for all pins together. An LED with its resistor is about 10 mA.
- One servo may run from `5V`; two or more need their own 5 to 6V supply with grounds joined.
- Power: USB from a power bank or 5V USB supply, or 7 to 12V on `VIN` (6 x AA, or a 9V pack). 4 x AA (6V) is too low for `VIN`.
- Each Nano pin has two free holes on the far side and three on the near side; each Uno socket takes one wire.
- Code: an Arduino sketch. Tools > Board "Arduino Nano" (processor "ATmega328P", or "ATmega328P (Old Bootloader)" for most clones; CH340 USB driver for clones) or "Arduino Uno". No I2S: for sound use a DFPlayer Mini.

## Detailed parts

The pin numbers and code below are for the Pi. On the ESP32 the amplifier and microphone take any free output pins (name them in the steps and set the same pins in the sketch's I2S set-up); servos use the ESP32Servo library; buttons and LEDs use `pinMode`, `digitalRead` and `digitalWrite`. On an Arduino use the Servo library, `pinMode` and `digitalWrite`, and a DFPlayer Mini for sound.

### MAX98357A amplifier (`max98357a`)

- Power: `VIN` to 5V rail, `GND` to ground. Its inputs accept 3.3V signals.
- Signals: `BCLK` to pin 12, `LRC` to pin 35, `DIN` to pin 40.
- Speaker: `SPK+` and `SPK-` to the speaker's two wires. Leave `GAIN` and `SD` unconnected.
- Use a 4 ohm 3W or 8 ohm speaker.
- Config: `dtoverlay=max98357a` for the amplifier alone. With an INMP441 as well, use `dtoverlay=googlevoicehat-soundcard`, which handles both.
- Play: `aplay -D plughw:0 file.wav`. The card number can differ: check with `aplay -l`.

### INMP441 microphone (`inmp441`)

- Power: `VDD` to the 3.3V rail only. `GND` to ground. `LR` to ground for the left channel.
- Signals: `SCK` shares the bit clock (pin 12) and `WS` shares the word clock (pin 35). `SD` to pin 38.
- With an amplifier, wire the clocks to the amplifier first, then add a second wire from the amplifier's `BCLK` and `LRC` pins to the microphone's `SCK` and `WS`.
- Without an amplifier, wire pins 12 and 35 straight to `SCK` and `WS`.
- Config: `dtoverlay=googlevoicehat-soundcard`.
- Record: `arecord -D plughw:0 -f S16_LE -r 16000 -c 1 -d 4 out.wav`. Check the card with `arecord -l`.

### Push button (`button`)

- `A` to a general-use GPIO pin, `B` to ground. No resistor: the board's built-in pull-up is used (`INPUT_PULLUP` in a sketch). Not on ESP32 D34, D35, VP or VN, or Nano A6 and A7: they have no pull-up.
- Code: `from gpiozero import Button; b = Button(17); b.when_pressed = fn`.

### LED with resistor (`led`)

- `IN` to a general-use GPIO pin, `GND` to ground. The 330 ohm resistor is part of the placed part.
- Code: `from gpiozero import LED; led = LED(27); led.on()`.

### SG90 micro servo (`servo`)

- `5V` (the middle wire, red) to the 5V rail, `GND` (the darkest wire, brown or black) to the bottom ground rail, `signal` (the lightest wire: orange, white or yellow) to pin 33 or pin 32. Write the steps the same way, so they fit any make of servo.
- For a third servo, or when I2S audio is not used, any general-use pin works with a little jitter.
- More than two servos, or servos that must move smoothly: use a PCA9685 servo driver as a `module`.
- Code: `from gpiozero import AngularServo; s = AngularServo(13, min_angle=0, max_angle=90)`.
- Start with small angles so nothing strains.

### Speaker (`speaker`)

- Two wires to the amplifier's `SPK+` and `SPK-` (or the DFPlayer's `SPK_1` and `SPK_2`). Never wire a speaker straight to a GPIO pin.

### DFPlayer Mini MP3 module (`dfplayer`)

Plays MP3 files from a micro SD card through a small speaker (up to 3W). The sound part for an Arduino; it also works on the ESP32 and the Pi.

- 20 x 20 mm, two rows of 8 pins across the centre gap. `col` is the column of pin 1 (`VCC`). Far row: `VCC` `RX` `TX` `DAC_R` `DAC_L` `SPK_1` `GND` `SPK_2`. Near row from the same end: `BUSY` `USB-` `USB+` `ADKEY_2` `ADKEY_1` `IO_2` `GND_2` `IO_1`.
- Power: `VCC` 3.2 to 5V (the 5V rail), `GND` to ground.
- Serial at 9600 baud: board TX to `RX` through a 1k ohm resistor in series (the checker adds a watch line), `TX` to a board RX pin. Arduino: two free pins with SoftwareSerial (`SoftwareSerial mp3(10, 11);` = RX D10, TX D11). ESP32: `Serial2` on `RX2`/`TX2` (`Serial2.begin(9600, SERIAL_8N1, 16, 17);`).
- Speaker: its two wires to `SPK_1` and `SPK_2`. Leave the other pins unconnected.
- Library: DFRobotDFPlayerMini. Files named 0001.mp3, 0002.mp3 on the card.

## Common modules to place as `module`

Give the pins in the order printed on the board, left to right, and tell the person to confirm that order on their own board.

| Module | Pins (typical) | Wiring | Notes |
|---|---|---|---|
| SSD1306 OLED display, I2C | `GND` `VCC` `SCL` `SDA` | VCC to 3.3V, SCL to pin 5, SDA to pin 3 | `max_v`: none needed. Config `dtparam=i2c_arm=on`. |
| PCA9685 servo driver | `GND` `OE` `SCL` `SDA` `VCC` `V+`, then `CH0` `CH1` ... one per servo used (up to `CH15`) | VCC to 3.3V, SCL to pin 5, SDA to pin 3. V+ to 5V for one or two servos; for more, V+ from a separate 5-6V supply (UBEC or 4 x AA) with grounds joined. Leave OE unconnected | Set `"max_v": {"VCC": 3.6, "V+": 6.0}`, roles `OE` free, `CHn` load. Each servo is a `device` with one pin `plug` (role load, `"shape": "servo"`, `"from"` its supply, `"ma": 450`), wired to its channel; describe plugging it on in the step text (see `examples/walking-robot.json`). More than 16 servos: add a second PCA9685 with its A0 pads bridged (address 0x41) on the same SDA/SCL, and say so. Config `dtparam=i2c_arm=on`. |
| PIR motion sensor (HC-SR501) | `VCC` `OUT` `GND` | VCC to 5V, OUT to a general-use pin | Its output is 3.3V, so it is safe for a GPIO pin. |
| DHT22 temperature module (3-pin board) | `+` `OUT` `-` | + to 3.3V, OUT to a general-use pin | Use the board version, which has its resistor fitted. |
| Active buzzer module | `VCC` `I/O` `GND` | VCC to 3.3V, I/O to a general-use pin | Simple beeps only. |
| DS18B20 temperature module | `GND` `DQ` `VCC` | VCC to 3.3V, DQ to pin 7 (GPIO4) | Config `dtoverlay=w1-gpio`. |
| Relay module, 3.3V logic | `VCC` `GND` `IN` | VCC to 5V, IN to a general-use pin | Low-voltage loads only. Do not design mains wiring. |

## Any other part: describe it with roles

The build is not limited to the parts above. Any board goes on the breadboard as a `module`, and anything that sits off the board (a motor, a pump, a battery pack, a fan, a solenoid, a strip of lights with its own supply) is a `device`. Give each pin a role so the checker knows what it is:

| Role | Meaning | Checked |
|---|---|---|
| `power` | Needs a supply | Must reach a supply. Add `"max_v": {"PIN": volts}` for its limit |
| `gnd` | Ground | Must reach the board's ground, so every supply shares it |
| `signal` | Logic input or output | Must be wired. Never above 3.3V on a Pi or ESP32 pin, or 5V on an Arduino pin |
| `analog` | An analogue output (a soil sensor's `AOUT`, a potentiometer's wiper) | Must reach an analogue input: an ESP32 ADC pin (ADC1 with Wi-Fi), Arduino A0 to A7. Refused on the Pi |
| `load` | Output to or input from another part (motor leads, a pump's wires) | Must be wired to something |
| `source:<volts>` | A supply output, for example `"+": "source:6"` on a 4 x AA pack | Never reaches a GPIO pin; above 5V it never reaches the Pi's power pins |
| `free` | Leave unconnected, or a duplicate pin joined inside the board | Not checked |

- `"joined": [["IN-", "OUT-"]]` marks two pins that are connected inside the part, such as a converter's grounds.
- `"from": "batt"` on a part says which supply powers it, so its current counts against that supply and not the board's. Give the supply `"max_a"`.
- `device` also takes `"shape"`: `box` (default), `motor` (gear motor with wheel), `battery`, `stepper`, `pump`, and `"size": [width, height, depth]` in millimetres.
- Copy the pin names printed on the real board, and tell the person to confirm them.

### Common parts written this way

| Part | Type | Pins and roles |
|---|---|---|
| TB6612FNG motor driver | module | `VM` power (max 13.5V), `VCC` power (3.3V), `GND` gnd, `AIN1` `AIN2` `PWMA` `BIN1` `BIN2` `PWMB` `STBY` signal, `AO1` `AO2` `BO1` `BO2` load |
| DRV8833 motor driver | module | `VCC`/`VM` power, `GND` gnd, `IN1`-`IN4` signal, `OUT1`-`OUT4` load. Check whether the board has a separate logic pin |
| TT gear motor | device, shape motor | `+` `-` load, `from` the motor supply, `ma` 1000 |
| 28BYJ-48 stepper with ULN2003 board | module (driver) + device, shape stepper | Driver `IN1`-`IN4` signal, `+` power from 5V, `-` gnd |
| 4 x AA holder with switch | device, shape battery | `+` source:6, `-` gnd, `max_a` 2.5 |
| 5V buck converter (USB power bank instead is simpler) | device | `IN+` power, `IN-` gnd, `OUT+` source:5, `OUT-` gnd, `joined` IN- with OUT- |
| Small 5V pump or fan through a relay or driver | device, shape pump | `+` `-` load |
| HC-SR04P / RCWL-1601 3.3V ultrasonic | module | `VCC` power, `TRIG` `ECHO` signal, `GND` gnd |
| HC-SR04 ultrasonic, 5V (Arduino only) | module | `VCC` power from 5V, `TRIG` `ECHO` signal, `GND` gnd. Fine on a 5V Arduino; refused on the Pi and ESP32 |
| Capacitive soil moisture sensor v1.2 | module | `GND` gnd, `VCC` power (3.3V on the ESP32), `AOUT` analog |
| Potentiometer or light sensor module with `AO` | module | `VCC` power, `GND` gnd, `AO` analog (ESP32 or Arduino only) |
| MOSFET switch module (D4184 / IRLZ44N type) | device | `TRIG` signal, `GND` gnd, `VIN+` power, `VIN-` gnd, `OUT+` `OUT-` load; `joined` GND with VIN-; works with 3.3V and 5V logic |
| Logic level shifter (4 channel) | module | `HV` power (5V), `LV` power (3.3V), `GND` gnd, `HV1`-`HV4` and `LV1`-`LV4` signal: the Arduino side to HV, the 3.3V part to LV |

Motors, pumps and fans never take power from a GPIO pin. They always go through a driver board or relay, on their own supply, with grounds joined.

### Parts that come on a cable or with edge pins: place them off the breadboard

- **E-paper modules (Waveshare 2.9 inch and similar)** come with an 8-wire cable that ends in sockets. Place them as a `device` labelled "E-paper display" with pins VCC GND DIN CLK CS DC RST BUSY: the guide draws the module with its cable, and each step reads "the cable's DIN wire". Push a male-to-male jumper into each cable socket.
- **Relay modules**: place as a `device` labelled "Relay module" with pins VCC, GND, IN for the control side; for what it switches, give the device the pins COM and NO as well and wire the low-voltage load through them (`"roles": {"COM": "load", "NO": "load"}`). NC is used only when the load must be on until the relay switches.
- **DS3231 clock modules and ULN2003 stepper boards** have a right-angle header or a pin row that does not fit a breadboard: place them as a `device` and wire them with female-to-male jumpers.
- **Buttons**: a 4-leg tactile button straddles the centre gap; the guide uses the two legs on the same side, in columns `col` and `col+2` (a 6 x 6 mm button: legs 6.5 mm apart across the gap, which are joined inside, and 4.5 mm apart along the row, which the button connects when pressed). The page names both holes.

## Not supported in this version

Say so and offer the alternative.

| Request | Why | Offer instead |
|---|---|---|
| HC-SR04 ultrasonic sensor on the Pi or ESP32 | Its echo pin outputs 5V, which would damage a 3.3V pin | The 3.3V version (HC-SR04P or RCWL-1601) as a `module` powered from 3.3V, or an Arduino |
| Potentiometers, light sensors and other analogue parts on the Pi | The Pi has no analogue inputs | An ESP32 or Arduino, which read them directly, or a digital sensor module |
| MAX98357A amplifier or INMP441 microphone on an Arduino | No I2S and too little memory | A DFPlayer Mini for sound clips; an ESP32 or a Pi to record a voice |
| Two boards together (a Pi with an Arduino helper) | Not designed in this version | One board that covers the build |
| ESP32 boards other than the DevKit V1 30-pin, ESP32-S3 DevKitC, XIAO ESP32C3 and LOLIN S2 Mini; Arduino Mega, Leonardo, Nano Every, Nano ESP32 | Not drawn yet | The closest supported board |
| Plain 12V LED strips (not addressable) | Need a 12V supply and a high-current switch | A 5V addressable WS2812B strip on its own 5V supply |
| Mains-powered loads, bare lithium cells, home-made battery packs | Safety | A certified ready-made product, an AA holder, or a ready-made pack with built-in protection |
| Switching a mains lamp, heater or other appliance ("control my mains lamp") | Mains can kill, and the scripts reject it | A certified smart plug the Pi or ESP32 controls over the network with its local API (no wiring to the Pi), or a USB or battery LED lamp switched through the relay module. Keep the rest of the build (voice, button, sensor) as asked |

## Power

- The ESP32 needs up to about 250 mA with Wi-Fi, a Nano about 40 mA, an Uno about 50 mA: a USB power bank is plenty, unless servos or motors run from the board's 5V.
- The Pi alone needs about 0.5A. An amplifier at full volume adds up to about 0.6A, and each stalled micro servo up to about 0.65A.
- Recommend a 5V 3A supply whenever there is an amplifier or a servo.
- The build script adds the estimate and the warnings to the guide.
