# This file is executed on every boot (including wake-boot from deepsleep)
#import esp
#esp.osdebug(None)
#import webrepl
#webrepl.start()

from machine import I2C, Pin
import time

time.sleep(5)

from scd4x import SCD4x
from sht31 import SHT31
from ssd1306 import SSD1306

I2C_SDA_PIN = 21
I2C_SCL_PIN = 22  # Connect the OLED's "SCK" clock pin to this GPIO.
I2C_FREQUENCY = 100000
FRAME_INTERVAL_US = 1000000 // 18
SCROLL_SPEED_PIXELS_PER_SECOND = 45
TEXT_SCALE = 3


def format_readout(co2_ppm, temperature_c, humidity_percent):
    co2_text = "--" if co2_ppm is None else str(co2_ppm)
    temperature_text = (
        "--.-" if temperature_c is None else "{:.1f}".format(temperature_c)
    )
    humidity_text = (
        "--.-" if humidity_percent is None
        else "{:.1f}".format(humidity_percent)
    )
    return "CO2:{}ppm|T:{}C|RH:{}%".format(
        co2_text, temperature_text, humidity_text
    )


def main():
    i2c = I2C(
        0,
        scl=Pin(I2C_SCL_PIN),
        sda=Pin(I2C_SDA_PIN),
        freq=I2C_FREQUENCY,
    )
    addresses = i2c.scan()
    print("I2C devices found:", [hex(address) for address in addresses])

    if 0x3C in addresses:
        oled_address = 0x3C
    elif 0x3D in addresses:
        oled_address = 0x3D
    else:
        raise OSError(
            "SSD1306 OLED not found at 0x3C or 0x3D. "
            "Check OLED power, SDA on GPIO 21, and its SCK/clock pin "
            "on GPIO 22."
        )

    print("Initializing OLED")
    display = SSD1306(i2c, width=128, height=32, address=oled_address)
    print("OLED initialized")

    co2_sensor = SCD4x(i2c)
    temperature_humidity_sensor = SHT31(i2c)

    print("Restarting SCD4x measurement")
    co2_sensor.stop_periodic_measurement()
    co2_sensor.start_periodic_measurement()
    print("SCD4x measurement started")

    co2_ppm = None
    temperature_c = None
    humidity_percent = None
    now_ms = time.ticks_ms()
    last_co2_poll = now_ms
    last_sht31_read = now_ms
    last_frame_us = time.ticks_us()
    scroll_x = 0.0

    readout = format_readout(co2_ppm, temperature_c, humidity_percent)
    print("Starting marquee:", readout)
    readout_width = len(readout) * 8 * TEXT_SCALE
    text_y = (display.height - 8 * TEXT_SCALE) // 2

    while True:
        now = time.ticks_ms()
        if time.ticks_diff(now, last_co2_poll) >= 200:
            last_co2_poll = now
            if co2_sensor.data_ready():
                new_co2, _, _ = co2_sensor.read_measurement()
                if new_co2 > 0:
                    co2_ppm = new_co2

        if time.ticks_diff(now, last_sht31_read) >= 2000:
            last_sht31_read = now
            temperature_c, humidity_percent = (
                temperature_humidity_sensor.measure()
            )

        new_readout = format_readout(
            co2_ppm, temperature_c, humidity_percent
        )
        if new_readout != readout:
            readout = new_readout
            print("Readout:", readout)
            readout_width = len(readout) * 8 * TEXT_SCALE
            if scroll_x < -readout_width:
                scroll_x = float(display.width)

        frame_started_us = time.ticks_us()
        frame_elapsed_us = time.ticks_diff(frame_started_us, last_frame_us)
        if frame_elapsed_us < FRAME_INTERVAL_US:
            time.sleep_us(FRAME_INTERVAL_US - frame_elapsed_us)
            frame_started_us = time.ticks_us()
            frame_elapsed_us = time.ticks_diff(
                frame_started_us, last_frame_us
            )

        last_frame_us = frame_started_us
        scroll_x -= (
            SCROLL_SPEED_PIXELS_PER_SECOND * frame_elapsed_us / 1000000
        )
        if scroll_x < -readout_width:
            scroll_x = float(display.width)

        display.fill(0)
        display.text_scaled(
            readout, int(scroll_x), text_y, scale=TEXT_SCALE
        )
        display.show()


if __name__ == "__main__":
    main()
