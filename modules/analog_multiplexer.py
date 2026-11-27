from machine import Pin


class AnalogMultiplexer:

    def __init__(self,
                 setup_pins: list[int],
                 enable_pin: int | None = None,
                 channels_range: int | None = None):
        self.pins = setup_pins
        self.pinsIO = [Pin(p, Pin.OUT) for p in self.pins]
        for p in self.pinsIO:
            p.off()

        self.enable_pin = Pin(enable_pin, Pin.OUT) if enable_pin else None

        self.channels_range = min(channels_range, pow(2, len(self.pins))) if channels_range else pow(2, len(self.pins))
        self.bin_format = f"{{:0{len(self.pins)}b}}"
        self.log("AnalogMultiplexer {}-channel initialization  ({}) <-> GPIO BCM({})".format(
            self.channels_range,
            " ".join(["s{}".format(i) for i in reversed(range(0, len(self.pins)))]),
            " ".join(["{}".format(x) for x in self.pins])
        ))

    def log(self, message):
        # print(message)
        pass

    def set_channel(self, channel: int):
        if channel < 0 or channel > self.channels_range - 1:
            raise ValueError("Channel number must be an integer between 0 and {}. Provided: {}".format(self.channels_range - 1, channel))

        bin_channel = self.bin_format.format(channel)
        self.log("CHANNEL: {}, PIN inputs ({}): {}".format(channel, " ".join(["s{}".format(i) for i in reversed(range(0, len(self.pins)))]), bin_channel))

        for i in range(0, len(bin_channel)):
            signal = 1 if bin_channel[i:i + 1] == "1" else 0
            self.pinsIO[i].value(signal)
            self.log("s{} GPIO{} -> {}".format(3-i, self.pins[i], signal))

    def turn_on(self):
        if self.enable_pin:
            self.enable_pin.off()

    def turn_off(self):
        if self.enable_pin:
            self.enable_pin.on()


class InputAnalogMultiplexer(AnalogMultiplexer):

    def __init__(self,
                 setup_pins: list[int],
                 enable_pin: int | None = None,
                 signal_pin: int | None = None,
                 channels_range: int | None = None):
        AnalogMultiplexer.__init__(self, setup_pins, enable_pin, channels_range)
        self.signal_pin = Pin(signal_pin, Pin.IN, Pin.PULL_DOWN)

    def read_on(self) -> list[int]:
        result = []
        for i in range(self.channels_range):
            self.turn_off()
            self.set_channel(i)
            self.turn_on()
            if self.signal_pin.value():
                result.append(i)
        return result

class OutputAnalogMultiplexer(AnalogMultiplexer):

    def __init__(self,
                 setup_pins: list[int],
                 signal_pin: int | Pin,
                 enable_pin: int | None = None,
                 channels_range: int | None = None):
        AnalogMultiplexer.__init__(self, setup_pins, enable_pin, channels_range)
        if isinstance(signal_pin, Pin):
            self.signal_pin = signal_pin
        else:
            self.signal_pin = Pin(signal_pin, Pin.OUT)

    def set_on(self, channel):
        self.set_channel(channel)
        if self.signal_pin:
            self.signal_pin.on()


if __name__ == "__main__":
    import time
    m = InputAnalogMultiplexer([0, 1, 2, 3], signal_pin=21, enable_pin=20)

    try:
        while True:
            num = m.read_on()
            #print(f"{mapping[num[0]] if len(num) > 0 else 'ERROR!'}")
            print(f"{num}")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
