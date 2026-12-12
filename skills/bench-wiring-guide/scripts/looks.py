"""Which realistic look the 3D page draws for a module, and how much breadboard it covers.
GENERATED from bench-template.html lookOf()/lookOf2() and measured footprints: regenerate, do not hand-edit (a test checks they agree)."""
import re

LOOKS = ["7segment", "a4988", "bme280", "bmp280", "buck", "buzzer", "dht", "dht11", "dht22", "driver", "drv8833", "ds18b20", "ds3231", "encoder", "epaper", "gps", "gy521", "hall", "hc05", "hc06", "hcsr04", "hx711", "ina219", "ir", "irobs", "joystick", "keypad", "l298n", "laser", "lcd", "lcd1602", "ld2410", "ldr", "ledmatrix", "light", "line", "lm2596", "lora", "matrix", "max7219", "microphone", "mosfet", "mpu6050", "mq", "neo6m", "neopixel", "oled", "pca9685", "pir", "pot", "potentiometer", "rc522", "relay", "rtc", "sdcard", "seg7", "soil", "soilcap", "sound", "ssd1306", "tb6612", "tcrt5000", "tft", "tm1637", "tof", "touch", "ttp223", "uln2003", "water", "ws2812"]
# drawn width in mm: max(W, pins * 2.54 + PAD), centred on the module's pin row
FOOT = {"7segment": [50.0, 19.5, -13.7], "a4988": [15.5, 3.0, -15.2], "bme280": [12.0, 3.0, -7.7], "bmp280": [12.0, 3.0, -7.7], "buck": [22.0, 3.0, -38.7], "buzzer": [12.0, 3.0, -16.7], "dht": [15.5, 0.0, -0.3], "dht11": [15.5, 0.0, -0.3], "dht22": [15.5, 0.0, -0.3], "driver": [20.0, 3.0, -14.7], "drv8833": [20.0, 3.0, -14.7], "ds18b20": [15.2, 3.0, -6.9], "ds3231": [38.0, 7.5, -16.7], "encoder": [19.0, 3.0, -20.7], "epaper": [36.0, 5.5, -74.7], "gps": [31.0, 4.8, -61.2], "gy521": [21.0, 3.0, -10.7], "hall": [14.0, 3.0, -16.7], "hc05": [16.0, 3.0, -38.7], "hc06": [16.0, 3.0, -38.7], "hcsr04": [45.0, 14.5, -9.4], "hx711": [21.0, 3.0, -28.7], "ina219": [22.0, 3.0, -19.7], "ir": [14.0, 3.0, -32.5], "irobs": [14.0, 3.0, -32.5], "joystick": [26.0, 3.0, -28.7], "keypad": [69.0, 38.5, -82.2], "l298n": [44.6, 14.1, -37.7], "laser": [15.0, 3.0, -19.7], "lcd": [80.0, 49.5, -30.7], "lcd1602": [80.0, 49.5, -30.7], "ld2410": [22.0, 3.0, -10.7], "ldr": [14.0, 3.0, -20.7], "ledmatrix": [32.0, 3.0, -44.7], "light": [14.0, 3.0, -20.7], "line": [14.0, 3.0, -24.7], "lm2596": [22.0, 3.0, -38.7], "lora": [26.0, 3.0, -20.7], "matrix": [32.0, 3.0, -44.7], "max7219": [32.0, 3.0, -44.7], "microphone": [15.0, 3.0, -34.6], "mosfet": [24.1, 3.0, -28.7], "mpu6050": [21.0, 3.0, -10.7], "mq": [21.0, 3.0, -27.7], "neo6m": [31.0, 4.8, -61.2], "neopixel": [39.0, 8.5, -37.7], "oled": [27.3, 0.0, -22.5], "pca9685": [62.0, 31.5, -19.7], "pir": [32.0, 1.5, -19.2], "pot": [9.5, 0.0, -7.7], "potentiometer": [9.5, 0.0, -7.7], "rc522": [40.0, 9.5, -54.7], "relay": [26.0, 0.0, -28.7], "rtc": [38.0, 7.5, -16.7], "sdcard": [24.0, 3.0, -36.7], "seg7": [50.0, 19.5, -13.7], "soil": [30.0, 0.0, -70.7], "soilcap": [23.0, 2.0, -126.7], "sound": [15.0, 3.0, -34.6], "ssd1306": [27.3, 0.0, -22.5], "tb6612": [20.0, 3.0, -14.7], "tcrt5000": [14.0, 3.0, -24.7], "tft": [43.0, 12.5, -71.7], "tm1637": [50.0, 19.5, -13.7], "tof": [13.0, 2.0, -12.7], "touch": [15.0, 3.0, -18.7], "ttp223": [15.0, 3.0, -18.7], "uln2003": [32.0, 3.0, -29.7], "water": [20.0, 0.0, -58.2], "ws2812": [39.0, 8.5, -37.7]}


def look_of(label, pid='', look='', pins=()):
    if look:
        k = re.sub(r'[^a-z0-9]', '', str(look).lower())
        if k in LOOKS:
            return 'soilcap' if (k == 'soil' and re.search(r'capacitive|v1\.2|v2\.0', (str(label) + ' ' + str(pid)).lower())) else k
    t = (str(label or '') + ' ' + str(pid or '') + ' ' + str(look or '')).lower()
    ps = ' ' + ' '.join(str(x) for x in pins).lower() + ' '

    def has(n):
        return (' ' + n + ' ') in ps
    if re.search(r'hc-?sr04|ultrason|sonar', t) or (has('trig') and has('echo')):
        return 'hcsr04'
    if re.search(r'l298', t) or (has('ena') and has('in1') and has('in4')):
        return 'l298n'
    if re.search(r'pca9685|servo driver|servo board', t) or (has('oe') and has('scl') and has('v+')):
        return 'pca9685'
    if re.search(r'tb6612|drv8833|motor driver', t) or (has('stby') and has('ain1')) or (has('ain1') and has('bin1')):
        return 'driver'
    if re.search(r'ds18b20|temperature probe|waterproof temp', t):
        return 'ds18b20'
    if re.search(r'ld24\d\d|mm-?wave|radar|presence', t):
        return 'ld2410'
    if re.search(r'bm[ep]\d80|sht[234]\d|aht[12]\d|scd[34]\d|air sensor', t):
        return 'bmp280'
    if re.search(r'relay', t):
        return 'relay'
    if re.search(r'\bpir\b|motion', t):
        return 'pir'
    if re.search(r'dht1|dht2|am2302|temperature|humidity', t):
        return 'dht'
    if re.search(r'oled|ssd1306|sh1106', t):
        return 'oled'
    if re.search(r'soil|moisture', t) and re.search(r'capacitive|v1\.2|v2\.0', t):
        return 'soilcap'
    if re.search(r'soil|moisture', t):
        return 'soil'
    if re.search(r'ld24\d\d|mm-?wave|radar|presence', t):
        return 'ld2410'
    if re.search(r'e-?paper|e-?ink|\bepd\b', t):
        return 'epaper'
    if re.search(r'\btft\b|ili9\d\d\d|st77\d\d|gc9a01|touch ?screen|colou?r (screen|display)', t):
        return 'tft'
    if re.search(r'vl53|vl6180|time[- ]of[- ]flight|\btof\b|laser distance|tf-?luna', t):
        return 'tof'
    if re.search(r'ds18b20|temperature probe|waterproof temp', t):
        return 'ds18b20'
    if re.search(r'\blora\b|sx12[67]\d|rfm9\d', t):
        return 'lora'
    if re.search(r'tcrt|line (follow|sensor|track)', t):
        return 'line'
    if re.search(r'\bir\b|infrared|obstacle', t):
        return 'irobs'
    if re.search(r'\bldr\b|light sensor|photoresistor', t):
        return 'ldr'
    if re.search(r'sound|microphone|\bmic\b|clap', t):
        return 'sound'
    if re.search(r'mpu-?6050|gy-?521|gyro|acceleromet|imu', t):
        return 'mpu6050'
    if re.search(r'bmp|bme|pressure', t):
        return 'bmp280'
    if re.search(r'gps|neo-?6m', t):
        return 'gps'
    if re.search(r'rfid|rc522|nfc', t):
        return 'rc522'
    if re.search(r'lcd|1602|2004', t):
        return 'lcd1602'
    if re.search(r'7-?seg|seven seg|tm1637|digit', t):
        return 'seg7'
    if re.search(r'max7219|matrix', t):
        return 'matrix'
    if re.search(r'neopixel|ws2812|led ring|led strip|rgb ring|rgb strip', t):
        return 'neopixel'
    if re.search(r'keypad', t):
        return 'keypad'
    if re.search(r'joystick|thumbstick', t):
        return 'joystick'
    if re.search(r'encoder', t):
        return 'encoder'
    if re.search(r'potentiomet|\bpot\b|knob|dial', t):
        return 'pot'
    if re.search(r'buzzer|beeper', t):
        return 'buzzer'
    if re.search(r'buck|lm2596|step-?down|dc-?dc', t):
        return 'buck'
    if re.search(r'mosfet|irf520|irlz', t):
        return 'mosfet'
    if re.search(r'uln2003|28byj', t) or (re.search(r'stepper', t) and has('in1')):
        return 'uln2003'
    if re.search(r'a4988|drv8825|stepper driver', t):
        return 'a4988'
    if re.search(r'hc-?0[56]|bluetooth', t):
        return 'hc05'
    if re.search(r'rtc|ds3231|ds1307|clock module', t):
        return 'rtc'
    if re.search(r'sd card|micro ?sd', t):
        return 'sdcard'
    if re.search(r'hx711|load cell|scale', t):
        return 'hx711'
    if re.search(r'\bmq-?\d|gas|smoke|alcohol', t):
        return 'mq'
    if re.search(r'touch|ttp223', t):
        return 'touch'
    if re.search(r'water level|rain', t):
        return 'water'
    if re.search(r'hall|magnet', t):
        return 'hall'
    if re.search(r'laser', t):
        return 'laser'
    if re.search(r'ina219|current sens', t):
        return 'ina219'
    if has('din') and has('cs') and has('clk'):
        return 'matrix'
    if has('clk') and has('dio'):
        return 'seg7'
    if has('sda') and has('scl') and has('int'):
        return 'mpu6050'
    if has('in1') and has('in2') and has('in3') and has('in4'):
        return 'uln2003'
    if has('step') and has('dir'):
        return 'a4988'
    if has('dt') and has('sck'):
        return 'hx711'
    if has('clk') and has('dt') and has('sw'):
        return 'encoder'
    if has('vrx') and has('vry'):
        return 'joystick'
    if has('rst') and has('miso') and has('irq'):
        return 'rc522'
    if has('rs') and has('en') and has('d4'):
        return 'lcd1602'
    if re.search(r'display|screen', t):
        return 'oled'
    return ''


def footprint_cols(col, npins, look):
    """First and last breadboard column the drawn module covers (it may be wider than its pins)."""
    if look not in FOOT:
        w = max(12, npins * 2.54 + 4)
    else:
        W, pad = FOOT[look][0], FOOT[look][1]
        w = max(W, npins * 2.54 + pad)
    centre = col + (npins - 1) / 2.0
    half = w / 2.0 / 2.54
    return int(round(centre - half + 0.15)), int(round(centre + half - 0.15))


def covers_top_rails(look):
    """True when the drawn board reaches over the top (far-side) power rails."""
    return look in FOOT and FOOT[look][2] < -19
