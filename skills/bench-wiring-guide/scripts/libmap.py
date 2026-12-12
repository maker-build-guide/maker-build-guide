"""Which Arduino Library Manager entry provides each #include, so the Code tab never misses a library."""
import re

CORE = {'Arduino.h', 'SPI.h', 'Wire.h', 'WiFi.h', 'WebServer.h', 'HTTPClient.h', 'Preferences.h', 'EEPROM.h', 'SoftwareSerial.h', 'Servo.h',
        'esp_sleep.h', 'time.h', 'sys/time.h', 'ESP_I2S.h', 'driver/i2s.h', 'driver/i2s_std.h', 'WiFiClientSecure.h', 'WiFiClient.h', 'esp_now.h',
        'BluetoothSerial.h', 'ArduinoOTA.h', 'ESPmDNS.h', 'FS.h', 'SD.h', 'SD_MMC.h', 'LittleFS.h', 'SPIFFS.h', 'WiFiS3.h', 'Arduino_LED_Matrix.h',
        'math.h', 'string.h', 'stdlib.h', 'stdio.h', 'avr/pgmspace.h', 'pgmspace.h', 'WiFiUdp.h', 'DNSServer.h', 'Update.h', 'esp_wifi.h',
        'LiquidCrystal.h', 'Stepper.h', 'BLEDevice.h', 'BLEServer.h', 'BLEUtils.h', 'BLE2902.h', 'NimBLEDevice.h' if False else 'BLEScan.h',
        'esp_camera.h', 'base64.h', 'mbedtls/base64.h', 'esp_task_wdt.h', 'freertos/FreeRTOS.h', 'Ticker.h', 'WiFiMulti.h', 'NetworkClientSecure.h',
        'esp_http_server.h', 'soc/soc.h', 'soc/rtc_cntl_reg.h', 'driver/rtc_io.h', 'esp_adc_cal.h', 'SPIFFS.h', 'USB.h', 'PDM.h', 'I2S.h'}
LIB = {
    'Adafruit_GFX.h': 'Adafruit GFX Library', 'Adafruit_SSD1306.h': 'Adafruit SSD1306', 'Adafruit_SH110X.h': 'Adafruit SH110X',
    'Adafruit_ILI9341.h': 'Adafruit ILI9341', 'Adafruit_ST7789.h': 'Adafruit ST7735 and ST7789 Library', 'Adafruit_ST7735.h': 'Adafruit ST7735 and ST7789 Library',
    'Adafruit_BME280.h': 'Adafruit BME280 Library', 'Adafruit_BMP280.h': 'Adafruit BMP280 Library', 'Adafruit_Sensor.h': 'Adafruit Unified Sensor',
    'Adafruit_BusIO_Register.h': 'Adafruit BusIO', 'DHT.h': 'DHT sensor library', 'OneWire.h': 'OneWire', 'DallasTemperature.h': 'DallasTemperature',
    'RTClib.h': 'RTClib', 'Adafruit_NeoPixel.h': 'Adafruit NeoPixel', 'FastLED.h': 'FastLED', 'DFRobotDFPlayerMini.h': 'DFRobotDFPlayerMini',
    'MFRC522.h': 'MFRC522', 'LiquidCrystal_I2C.h': 'LiquidCrystal I2C', 'Adafruit_PWMServoDriver.h': 'Adafruit PWM Servo Driver Library',
    'ESP32Servo.h': 'ESP32Servo', 'AccelStepper.h': 'AccelStepper', 'HX711.h': 'HX711', 'TinyGPS++.h': 'TinyGPSPlus', 'TinyGPSPlus.h': 'TinyGPSPlus',
    'IRremote.h': 'IRremote', 'IRremote.hpp': 'IRremote', 'ArduinoJson.h': 'ArduinoJson', 'PubSubClient.h': 'PubSubClient',
    'GxEPD2_BW.h': 'GxEPD2', 'GxEPD2_3C.h': 'GxEPD2', 'GxEPD2_4C.h': 'GxEPD2', 'GxEPD2_7C.h': 'GxEPD2', 'XPT2046_Touchscreen.h': 'XPT2046_Touchscreen',
    'TFT_eSPI.h': 'TFT_eSPI', 'U8g2lib.h': 'U8g2', 'LoRa.h': 'LoRa', 'RadioLib.h': 'RadioLib', 'Adafruit_VL53L0X.h': 'Adafruit_VL53L0X',
    'VL53L0X.h': 'VL53L0X', 'VL53L1X.h': 'VL53L1X', 'Adafruit_INA219.h': 'Adafruit INA219', 'Keypad.h': 'Keypad', 'Encoder.h': 'Encoder',
    'TM1637Display.h': 'TM1637', 'MD_Parola.h': 'MD_Parola', 'MD_MAX72xx.h': 'MD_MAX72XX', 'LedControl.h': 'LedControl',
    'Adafruit_MPU6050.h': 'Adafruit MPU6050', 'MPU6050.h': 'MPU6050', 'ld2410.h': 'ld2410', 'NewPing.h': 'NewPing', 'Bounce2.h': 'Bounce2',
    'ESPAsyncWebServer.h': 'ESP Async WebServer', 'AsyncTCP.h': 'Async TCP', 'WiFiManager.h': 'WiFiManager',
    'UniversalTelegramBot.h': 'UniversalTelegramBot', 'Adafruit_SHT31.h': 'Adafruit SHT31 Library', 'Adafruit_AHTX0.h': 'Adafruit AHTX0',
    'SensirionI2cScd4x.h': 'Sensirion I2C SCD4x', 'Adafruit_SCD30.h': 'Adafruit SCD30', 'Adafruit_TCS34725.h': 'Adafruit TCS34725',
    'Adafruit_MAX1704X.h': 'Adafruit MAX1704X', 'SparkFun_SCD4x_Arduino_Library.h': 'SparkFun SCD4x Arduino Library',
    'Adafruit_Fingerprint.h': 'Adafruit Fingerprint Sensor Library', 'Adafruit_MCP23X17.h': 'Adafruit MCP23017 Arduino Library',
    'Adafruit_ADS1X15.h': 'Adafruit ADS1X15', 'Adafruit_VEML7700.h': 'Adafruit VEML7700 Library', 'BH1750.h': 'BH1750',
    'Adafruit_LIS3DH.h': 'Adafruit LIS3DH', 'ESP8266Audio.h': 'ESP8266Audio', 'Audio.h': 'ESP32-audioI2S', 'NimBLEDevice.h': 'NimBLE-Arduino',
    'Adafruit_TinyUSB.h': 'Adafruit TinyUSB Library', 'IRremoteESP8266.h': 'IRremoteESP8266', 'Adafruit_MotorShield.h': 'Adafruit Motor Shield V2 Library',
}


def includes(code):
    return re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', re.sub(r'/\*.*?\*/', '', code or '', flags=re.S), re.M)


def needed(code, have):
    """(missing library names to add, unknown includes) for an Arduino sketch, given the spec's "libraries"."""
    have_l = [str(h).lower() for h in have or []]
    add, unknown = [], []
    for inc in includes(code):
        base = inc.split('/')[-1] if inc not in LIB and inc not in CORE else inc
        if inc in CORE or base in CORE:
            continue
        if re.match(r'Fonts/|fonts/', inc):   # Adafruit GFX's own font files
            name = 'Adafruit GFX Library'
            if not any(name.lower() in h for h in have_l) and name not in add:
                add.append(name)
            continue
        name = LIB.get(inc) or LIB.get(base)
        if not name:
            if not any(re.sub(r'\.h(pp)?$', '', base).lower().replace('_', ' ') in h.replace('_', ' ') for h in have_l):
                unknown.append(inc)
            continue
        if not any(name.lower() in h or h.split(' by ')[0].strip().strip('"') == name.lower() for h in have_l) and name not in add:
            add.append(name)
    return add, unknown
