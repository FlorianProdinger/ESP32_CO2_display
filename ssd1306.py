import framebuf


class SSD1306:
    def __init__(self, i2c, width=128, height=32, address=0x3C):
        if width <= 0 or height <= 0 or height % 8:
            raise ValueError("OLED height must be a positive multiple of 8")

        self.i2c = i2c
        self.width = width
        self.height = height
        self.address = address
        self.buffer = bytearray(width * height // 8)
        self.framebuffer = framebuf.FrameBuffer(
            self.buffer, width, height, framebuf.MONO_VLSB
        )

        self._write_command(
            0xAE,             # Display off
            0xD5, 0x80,       # Clock divide ratio
            0xA8, height - 1, # Multiplex ratio
            0xD3, 0x00,       # Display offset
            0x40,             # Start line
            0x8D, 0x14,       # Charge pump
            0x20, 0x02,       # Page addressing mode
            0xA1,             # Segment remap
            0xC8,             # COM output scan direction
            0xDA, 0x02,       # COM pin configuration for 128x32
            0x81, 0x8F,       # Contrast
            0xD9, 0xF1,       # Pre-charge period
            0xDB, 0x40,       # VCOMH deselect level
            0xA4,             # Resume display from RAM
            0xA6,             # Normal display
            0xAF,             # Display on
        )
        self.fill(0)
        self.show()

    def _write_command(self, *commands):
        self.i2c.writeto(self.address, b"\x00" + bytes(commands))

    def fill(self, color):
        self.framebuffer.fill(color)

    def text(self, value, x, y, color=1):
        self.framebuffer.text(value, x, y, color)

    def show(self):
        for page in range(self.height // 8):
            self._write_command(0xB0 + page, 0x00, 0x10)
            start = page * self.width
            end = start + self.width
            self.i2c.writeto(
                self.address,
                b"\x40" + self.buffer[start:end],
            )
