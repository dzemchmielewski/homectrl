import asyncio
from analog_multiplexer import InputAnalogMultiplexer
from board.board_shared import Exitable


LEVELS = [14, 6, 10, 2, 12, 4, 8, 0][::-1]
LEVELS_SET = set(LEVELS)
LEFT, MIDDLE, RIGHT = 0, 1, 2

class CarSwitch(Exitable):

    def __init__(self, multiplexer: InputAnalogMultiplexer):
        super().__init__()
        self.on = False
        self.position = 0  # 0, 1, 2 (LEFT, MIDDLE, RIGHT)
        self.up = False
        self.level = 0  # 0-7
        self.event = asyncio.Event()

        self._zip = self.zip()
        self._multiplexer = multiplexer
        self._car_switch_task = None

    def __str__(self) -> str:
        if self.on:
            return f"CarSwitch[ON][position={self.position}, up={self.up}, level={self.level}]"
        else:
            return "CarSwitch[OFF]"

    def start(self):
        self._car_switch_task = asyncio.create_task(self.read())

    def deinit(self):
        self._car_switch_task.cancel()

    def zip(self):
        return [self.on, self.position, self.up, self.level]

    def unzip(self, zipped):
        self.on = zipped[0]
        self.position = zipped[1]
        self.up = zipped[2]
        self.level = zipped[3]

    async def read(self):
        while not self.exit:
            values = self._multiplexer.read_on()
            common = LEVELS_SET.intersection(values)

            zipped = [
                13 in values,
                (
                    RIGHT if 5 in values and 3 in values else (
                    MIDDLE if 5 in values else
                    LEFT)
                ),
                11 in values,
                LEVELS.index(common.pop()) if len(common) > 0 else self.level
            ]

            if self._zip != zipped:
                self._zip = zipped
                self.unzip(zipped)
                self.event.set()

            await asyncio.sleep_ms(200)


if __name__ == "__main__":

    async def main():
        m = InputAnalogMultiplexer([33, 26, 25, 32], signal_pin=35, enable_pin=27)
        switch = CarSwitch(m)
        switch.start()
        try:
            print(str(switch))
            while True:
                await switch.event.wait()
                switch.event.clear()
                print(str(switch))
        except KeyboardInterrupt:
            pass

    asyncio.run(main())
