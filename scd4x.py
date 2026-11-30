from time import sleep_ms


class SCD4x:
    ADDRESS = 0x62

    def __init__(self, i2c, address=ADDRESS):
        self.i2c = i2c
        self.address = address

    def _send_command(self, command):
        self.i2c.writeto(
            self.address,
            bytes((command >> 8, command & 0xFF)),
        )
        sleep_ms(1)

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

    def _read_word(self, data, offset):
        word = data[offset:offset + 2]
        if self._crc8(word) != data[offset + 2]:
            raise OSError("SCD4x CRC check failed")
        return (word[0] << 8) | word[1]

    def start_periodic_measurement(self):
        self._send_command(0x21B1)

    def stop_periodic_measurement(self):
        self._send_command(0x3F86)
        sleep_ms(500)

    def data_ready(self):
        self._send_command(0xE4B8)
        response = self.i2c.readfrom(self.address, 3)
        status = self._read_word(response, 0)
        return (status & 0x07FF) != 0

    def read_measurement(self):
        self._send_command(0xEC05)
        response = self.i2c.readfrom(self.address, 9)

        co2_ppm = self._read_word(response, 0)
        raw_temperature = self._read_word(response, 3)
        raw_humidity = self._read_word(response, 6)

        temperature_c = -45 + (175 * raw_temperature / 65535)
        humidity_percent = 100 * raw_humidity / 65535
        return co2_ppm, temperature_c, humidity_percent
