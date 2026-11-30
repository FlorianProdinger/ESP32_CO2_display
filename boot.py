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



def main():
    i2c = I2C(
        0,
        scl=Pin(I2C_SCL_PIN),
        sda=Pin(I2C_SDA_PIN),
        freq=100000,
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

    display = SSD1306(i2c, width=128, height=32, address=oled_address)
    co2_sensor = SCD4x(i2c)
    temperature_humidity_sensor = SHT31(i2c)

    co2_sensor.start_periodic_measurement()

    co2_ppm = None
    temperature_c = None
    humidity_percent = None
    last_sht31_read = time.ticks_ms()
    last_display_update = time.ticks_ms()

    while True:
        if co2_sensor.data_ready():
            new_co2, _, _ = co2_sensor.read_measurement()
            if new_co2 > 0:
                co2_ppm = new_co2

        now = time.ticks_ms()
        if time.ticks_diff(now, last_sht31_read) >= 2000:
            last_sht31_read = now
            temperature_c, humidity_percent = (
                temperature_humidity_sensor.measure()
            )

        if time.ticks_diff(now, last_display_update) >= 1000:
            last_display_update = now
            display.fill(0)
            display.text("Air monitor", 0, 0)

            if co2_ppm is None:
                display.text("CO2: -- ppm", 0, 8)
            else:
                display.text("CO2: {} ppm".format(co2_ppm), 0, 8)

            if temperature_c is None:
                display.text("Temp: --.- C", 0, 16)
            else:
                display.text("Temp: {:.1f} C".format(temperature_c), 0, 16)

            if humidity_percent is None:
                display.text("RH: --.- %", 0, 24)
            else:
                display.text("RH: {:.1f} %".format(humidity_percent), 0, 24)

            display.show()

        time.sleep_ms(50)


if __name__ == "__main__":
    main()
