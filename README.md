# ESP32 CO2 and climate display

This MicroPython project reads CO2 concentration from an SCD40/SCD41 and
temperature and relative humidity from an SHT31. It displays the readings on
a 128x32 SSD1306 OLED.

## Files

Copy all four Python files to the ESP32's filesystem:

| File | Purpose |
|---|---|
| `boot.py` | Sets up the shared I2C bus, sensors, display, and update loop. |
| `scd4x.py` | Minimal SCD40/SCD41 I2C driver. |
| `sht31.py` | Minimal SHT31 I2C driver. |
| `ssd1306.py` | Minimal SSD1306 128x32 OLED driver. |

The drivers use MicroPython's built-in `machine`, `time`, and `framebuf`
modules; no separate Python packages are needed. The OLED driver in this
project is configured for a 128x32 SSD1306, not every OLED controller or size.

## Wiring

All three modules share the ESP32's I2C data and clock lines:

```text
ESP32 DevKit             SCD40/SCD41        SHT31            OLED
-----------              -----------        -----            ----
GPIO 21 (SDA) ----------- SDA -------------- SDA ------------ SDA
GPIO 22 (SCL) ----------- SCL -------------- SCL ------------ SCK (clock)
3V3 --------------------- VCC/VIN ---------- VCC/VIN -------- VCC
GND --------------------- GND -------------- GND ------------ GND
```

In table form:

| ESP32 DevKit | SCD40/SCD41 | SHT31 | OLED |
|---|---|---|---|
| GPIO 21 | SDA | SDA | SDA |
| GPIO 22 | SCL | SCL | SCK (clock) |
| 3V3 | VCC/VIN | VCC/VIN | VCC |
| GND | GND | GND | GND |

Connect the OLED pin marked `SCK` to GPIO 22; it is used as the I2C clock line.
The code uses MicroPython's `scl` parameter for that clock signal. Connect the
modules' SDA pins to GPIO 21 and all grounds together. Power the modules at
3.3V when supported. Make sure I2C pull-ups connect to 3.3V,
not 5V, to keep the ESP32 GPIO voltage safe. The sketch assumes these I2C
addresses:

| Module | Address |
|---|---:|
| SCD40/SCD41 | `0x62` |
| SHT31 | `0x44` |
| SSD1306 OLED | `0x3C` or `0x3D` |

At startup, `boot.py` scans the bus, prints all detected addresses, and selects
the OLED at `0x3C` or `0x3D`. If neither address appears, check the OLED power,
common ground, and SDA/SCL wiring. If a module uses another address, change
the relevant address argument or constant in its driver or in `boot.py`.

## What each function does

### `boot.py`

- `format_readout(co2_ppm, temperature_c, humidity_percent)` creates the
  single-line sensor string, using placeholders until readings are available.
- `main()` creates I2C bus 0 on GPIO 21 (SDA) and GPIO 22 (SCL; the OLED's
  `SCK` clock pin), at 100 kHz to support the SCD4x on the shared bus. It scans
  for devices, initializes the display and sensors, stops any measurement left
  running after a soft reboot, then starts periodic CO2 measurement. It polls
  CO2 every 200 ms and reads the SHT31 every two seconds. The combined
  readout is rendered at 3x text scale (24 pixels tall on the 32-pixel display)
  and scrolls left at 45 pixels per second. The display loop targets 18 frames
  per second; actual refresh rate depends on I2C transfer time and sensor
  reads. Startup checkpoints and updated sensor readouts are printed to the
  serial console. A higher refresh rate would require moving the OLED to a
  separate, faster I2C bus.
- The `if __name__ == "__main__":` block calls `main()` when this file runs as
  the program entry point.

### `scd4x.py`

- `SCD4x.__init__(i2c, address=0x62)` stores the shared I2C bus and sensor
  address.
- `SCD4x._send_command(command)` sends a 16-bit SCD4x command and waits briefly
  for the sensor.
- `SCD4x._crc8(data)` calculates the CRC-8 checksum used by Sensirion sensor
  responses.
- `SCD4x._read_word(data, offset)` checks a two-byte response word's CRC and
  returns its unsigned integer value. It raises `OSError` if the checksum is
  invalid.
- `SCD4x.start_periodic_measurement()` tells the sensor to begin periodic
  measurements.
- `SCD4x.stop_periodic_measurement()` stops periodic measurement and waits for
  the sensor to return to idle mode.
- `SCD4x.data_ready()` checks whether a new measurement is available.
- `SCD4x.read_measurement()` reads and validates the CO2, temperature, and
  humidity words, converts temperature and humidity to engineering units, and
  returns `(co2_ppm, temperature_c, humidity_percent)`. `boot.py` uses the CO2
  value; temperature and humidity on the display come from the SHT31.

### `sht31.py`

- `SHT31.__init__(i2c, address=0x44)` stores the I2C bus and address, sends the
  sensor's reset command, and allows it to settle.
- `SHT31._crc8(data)` calculates the SHT31 response CRC-8.
- `SHT31.measure()` requests a temperature and humidity reading, waits for the
  conversion, validates both checksums, converts the raw values, and returns
  `(temperature_c, humidity_percent)`. It raises `OSError` if either checksum
  is invalid.

### `ssd1306.py`

- `SSD1306.__init__(i2c, width=128, height=32, address=0x3C)` validates the
  display dimensions, creates its framebuffer, initializes the OLED controller,
  clears the screen, and sends the initial blank image.
- `SSD1306._write_command(*commands)` sends one or more controller command
  bytes over I2C.
- `SSD1306.fill(color)` fills the framebuffer; use `0` to clear and `1` to
  light pixels.
- `SSD1306.text(value, x, y, color=1)` draws a text string into the framebuffer
  at pixel position `(x, y)`.
- `SSD1306.text_scaled(value, x, y, scale=2, color=1)` draws enlarged text
  directly into the display framebuffer, clipping it at the screen edges.
- `SSD1306.show()` transfers the framebuffer to the OLED.

## Running

Install MicroPython on the ESP32, copy the four `.py` files to its filesystem,
and reset the board. MicroPython runs `boot.py` on startup. The sensor readings
begin appearing after the sensors have produced their first measurements.
# ESP32_CO2_display
