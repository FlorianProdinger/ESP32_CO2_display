from time import sleep_ms


class SHT31:
    ADDRESS = 0x44

    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address
        self.i2c.writeto(self.address, b"\x30\xA2")
        sleep_ms(2)

    @staticmethod
    def _crc8(data):
        crc = 0xFF
        for value in data:
            crc ^= value
            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF
        return crc

    def measure(self):
        self.i2c.writeto(self.address, b"\x24\x00")
        sleep_ms(20)
        response = self.i2c.readfrom(self.address, 6)

        temperature_raw = response[0:2]
        humidity_raw = response[3:5]
        if self._crc8(temperature_raw) != response[2]:
            raise OSError("SHT31 temperature CRC check failed")
        if self._crc8(humidity_raw) != response[5]:
            raise OSError("SHT31 humidity CRC check failed")

        raw_temperature = (temperature_raw[0] << 8) | temperature_raw[1]
        raw_humidity = (humidity_raw[0] << 8) | humidity_raw[1]
        temperature_c = -45 + (175 * raw_temperature / 65535)
        humidity_percent = 100 * raw_humidity / 65535
        return temperature_c, humidity_percent
