# SPDX-FileCopyrightText: 2021 Kattni Rembor for Adafruit Industries
# SPDX-License-Identifier: MIT
"""CircuitPython status NeoPixel rainbow example."""
import time
import board
from rainbowio import colorwheel
import neopixel

pixel = neopixel.NeoPixel(board.IO10, 20)
pixel.brightness = 0.15

def rainbow(delay):
    for color_value in range(255):
        for i in range(0,20):
            pixel[i] = colorwheel(color_value)
            time.sleep(delay)


while True:
    rainbow(0.002)
