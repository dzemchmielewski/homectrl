from ld2410 import LD2410
from machine import UART
radar = LD2410(UART(1, baudrate=256000, bits=8, parity=None, stop=1, tx=23, rx=22, timeout=1))
radar.read_detection_params()

