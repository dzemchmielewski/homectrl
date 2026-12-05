import asyncio
import json
import logging
import time

logging.basicConfig(level=logging.DEBUG)
for handler in logging.getLogger().handlers:
    handler.setFormatter(logging.Formatter("[%(asctime)s][%(levelname)s][%(name)s] %(message)s"))

from board.board_application import BoardApplication, Facility
from configuration import Configuration
from machine import Pin, PWM, SoftI2C, UART
from pwm_fade import PWMFade, PWMArray
from ld2410 import LD2410
# from veml7700 import LuxDarkness, VEML7700
from carswitch import CarSwitch
from analog_multiplexer import InputAnalogMultiplexer

POWER_PIN=12
SWITCH_PIN=34
PRESENCE_PIN = 13

COUNTER_PWM_PIN = 21
HI_Z_PIN = 3

PWM_PINS = [19, 18, 5, 17, 16, 15, 4]
SIZE = len(PWM_PINS)

MAX_BRIGHTNESS = 70  # %
DEFAULT_BRIGHTNESS = 30  # %

COUNTER_BRIGHTNESS = {
    (0, 4): 5,
    (5, 5): 20,
    (6, 6): 40,
    (7, 20): 80,
    (21, 21): 60,
    (22, 22): 40,
    (23, 23): 20,
}
DEFAULT_BRIGHTNESS = 80
COUNTER_LIGHT_TIMEOUT = 20_000  # ms

class KLampMode:

    AO = 0  # Almost Off or just Off

    MODE = {
        "left": [1, 1, 0.5, AO, AO, AO, AO],
        "straight": [AO, AO, 0.5, 1, 1, 0.5, AO],
        "right": [AO, AO, AO, AO, AO, 1, 1] ,
        "left-straight": [1, 1, 1, 1, 1, 0.5, AO],
        "straight-right": [AO, AO, 0.5, 1, 1, 1, 1],
        "all": [1, 1, 1, 1, 1, 1, 1],
    }
    KEYS = list(MODE.keys())

    def __init__(self, control: dict):
        self.brightness = [DEFAULT_BRIGHTNESS] * SIZE
        self.apply(control)

    def apply(self, control: dict):
        if control['mode'] == "manual":
            self.brightness = control['brightness']
        else:
            level = control['level']
            wages  = KLampMode.MODE[control['mode']]
            self.brightness = [w * MAX_BRIGHTNESS * (level / 8) for w in wages]

    def apply_carswitch(self, switch: CarSwitch):
        mode = KLampMode.KEYS[switch.position + (3 if switch.up else 0)]
        wages  = KLampMode.MODE[mode]
        self.brightness = [w * MAX_BRIGHTNESS * (switch.level / 8) for w in wages]


class KLampMQTTEvent(asyncio.Event):

    def __init__(self):
        super().__init__()
        self.counter = None
        self.others = False

    def set(self) -> None:
        self.others = True
        super(KLampMQTTEvent, self).set()

    def set_counter(self, value: int):
        self.counter = value
        super(KLampMQTTEvent, self).set()

    def clear(self):
        self.counter = None
        self.others = False
        super(KLampMQTTEvent, self).clear()


class KLampApplication(BoardApplication):

    def __init__(self):

        BoardApplication.__init__(self, 'klamp', use_mqtt=True)
        (_, self.topic_data, _, _, _) = Configuration.topics(self.name)

        self.publish_mqtt = KLampMQTTEvent()

        self.capabilities = {
            "controls":
                [
                    {
                        "name": f"brightness",
                        "type": "list",
                    },
                    {
                        "name": "mode",
                        "type": "str",
                        "constraints": {
                            "type": "enum",
                            "values": ["manual", "left", "straight", "right", "left-straight", "straight-right", "all"]
                        }
                    },
                    {
                        "name": "level",
                        "type": "int",
                        "constraints": {
                            "type": "range",
                            "values": {
                                "min": 1,
                                "max": 8
                            }
                        }
                    }
                ]}

        self.control = ({
            'brightness': [DEFAULT_BRIGHTNESS] * SIZE,
            'level': 4,
            'mode': "all",
            })
        self._control_task = None
        self._carswitch_task = None

        self.mode = KLampMode(self.control)

        self.switch = Facility("switch", Pin(SWITCH_PIN, Pin.IN), False, register_access=False)
        # self.switch.endpoint.irq(handler=self.click_irq, trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING)
        self.switch.value = self.switch.endpoint.value()

        self.presence = Facility("presence", Pin(PRESENCE_PIN, Pin.IN, Pin.PULL_DOWN), None, register_access=False)
        # self.presence.endpoint.irq(handler=self.presence_irq, trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING)
        self.presence.value = self.presence.endpoint.value()

        # Radar communication added for debug only:
        self.radar = LD2410(UART(1, baudrate=256000, bits=8, parity=None, stop=1, tx=23, rx=22, timeout=1))

        self.power = Facility("power", Pin(POWER_PIN, Pin.OUT, value=0), True, register_access=False)
        self.hiZ = Pin(HI_Z_PIN, Pin.OUT, value=1)
        self.lights = Facility("lights",
                               PWMArray([PWMFade(PWM(Pin(p), 5000)) for p in PWM_PINS], [DEFAULT_BRIGHTNESS] * SIZE),
                               value=False,
                               register_access=False)
        self.counter_light = Facility("counter_light", PWMFade(PWM(Pin(COUNTER_PWM_PIN), 5000)), False)
        self.counter_light.endpoint.pwm.duty(0)

        self.carswitch = CarSwitch(InputAnalogMultiplexer([33, 26, 25, 32], signal_pin=35, enable_pin=27))

        self.mqtt_subscriptions["homectrl/onair/darkness/inside"] = self.darkness_message

        # lux = LuxDarkness(
        #             VEML7700(i2c=SoftI2C(scl=Pin(14), sda=Pin(2), freq=10000), it=100, gain=1/8),
        #                 queue_size=10, threshold=40, oor=30_000)
        # self.lux = Facility("lux", lux, [None, None, None])
        self.darkness = Facility("darkness", register_access=False)


    # def click_irq(self, pin):
    #     self.switch.value = pin.value()

    # def presence_irq(self, pin):
    #     self.presence.value = pin.value()
    #     self.publish_mqtt.set()

    def darkness_message(self, topic, message, retained):
        self.log.info(f"Darkness message received: topic='{topic}', message='{message}', retained={retained}")
        self.darkness.value = bool(json.loads(message)['value'])

    async def switch_task(self):
        while not self.exit:
            await asyncio.sleep_ms(300)
            pin = self.switch.endpoint.value()
            if self.switch.value != pin:
                # for idiots (like me): check if it is a real switch on
                if pin == 1:
                    await asyncio.sleep_ms(500)
                    pin = self.switch.endpoint.value()
                    if self.switch.value != pin:
                        self.log.info(f"switched on confirmed")
                        self.switch.value = pin
                    else:
                        self.log.info(f"switched on rejected")
                else:
                    self.switch.value = pin

    async def presence_task(self):
        while not self.exit:
            await asyncio.sleep_ms(100)
            pin = self.presence.endpoint.value()
            if self.presence.value != pin:
                self.presence.value = pin
                self.publish_mqtt.set()

    def read(self, to_json = True):
        result = ({
                      "is_out": self.lights.endpoint.is_out(),
                      "control": self.control,
                      "brightness": self.mode.brightness,
                      "carswitch": str(self.carswitch),
                  }
                  | self.power.to_dict()
                  | self.switch.to_dict()
                  | self.lights.to_dict()
                  | self.darkness.to_dict()
                  | self.presence.to_dict()
                  | self.counter_light.to_dict()
                  )
        return json.dumps(result) if to_json else result

    def mqttvalues(self):
        return {
            "presence": self.presence.value,
        }

    async def light_task_nothing(self):
        while not self.exit:
            self.power.endpoint.off()
            await asyncio.sleep(1)

    async def light_task(self):
        while not self.exit:

            if self.lights.endpoint.brightness != self.mode.brightness:
                await self.lights.endpoint.chng_brightness(self.mode.brightness, 2)

            if self.switch.value:  # ON!
                if not self.lights.value:
                    self.log.info("LIGHT  ON")
                    self.lights.value = True
                    self.log.info("POWER  ON")
                    self.power.value = True
                    self.hiZ.value(0)
                    self.power.endpoint.on()
                    # await asyncio.sleep_ms(50)

                    # We do not need to publish mode change. That is known externally
                    # self.publish_mqtt.set()
                    await self.lights.endpoint.fadein(2)

            else:  # OFF!
                if self.lights.value:
                    self.log.info("LIGHT OFF")
                    self.lights.value = False

                    # We do not need to publish mode change. That is known externally
                    # self.publish_mqtt.set()
                    await self.lights.endpoint.fadeout(5)

            await asyncio.sleep_ms(200)

            if self.power.value and self.lights.endpoint.is_out():
                self.power.endpoint.off()
                self.power.value = False
                self.hiZ.value(1)
                self.log.info("POWER  OFF")


    async def publish_mqtt_task(self):
        await self.publish_capabilities_task()
        while not self.exit:
            await self.publish_mqtt.wait()
            counter = self.publish_mqtt.counter
            others = self.publish_mqtt.others
            self.publish_mqtt.clear()
            if counter is not None:
                await self.publish(self.topic_data, {"name": "counter", "light": counter}, True)
            if others:
                await self.publish(self.topic_data, self.mqttvalues(), True)

    async def publish_capabilities_task(self):
        while self.mqtt is None or not self.mqtt.is_initially_connected:
            await asyncio.sleep_ms(1000)
        await self.publish(self.topic_state, self.control, True)
        await self.publish(self.topic_capabilities, self.capabilities, True)

    async def control_task(self):
        while not self.exit:
            await self.control_event.wait()
            self.control_event.clear()
            self.mode.apply(self.control)

    # async def lux_task(self):
    #     while not self.exit:
    #         try:
    #             reading = self.lux.endpoint.read()
    #             if self.lux.value[0] != reading[0]:
    #                 self.publish_mqtt.set()
    #                 self.log.info(f"BRIGHTNESS changed: {reading}, queue: {list(self.lux.endpoint.queue)}")
    #                 self.lux.value = [reading[i] for i in range(3)]
    #             else:
    #                 self.lux.value[1] = reading[1]
    #                 self.lux.value[2] = reading[2]
    #         except OSError as e:
    #             self.log.error(e)
    #         finally:
    #             await asyncio.sleep(5)

    @staticmethod
    def _calc_counter_brightness() -> float:
        (hour, minute) = time.localtime()[3:5]
        for (start, end), value in COUNTER_BRIGHTNESS.items():
            if start <= hour <= end:
                return value
        return 0.0

    def is_darkness(self):
        # return self.lux.value[0] is None or self.lux.value[0]
        return self.darkness.value

    async def counter_light_task(self):
        while not self.exit:
            await asyncio.sleep_ms(200)

            if self.is_darkness():

                if not self.counter_light.value:
                    if self.presence.value:
                        self.counter_light.value = True
                        self.publish_mqtt.set_counter(1)
                        brightness = self._calc_counter_brightness()
                        self.log.info(f"calc brightness: {brightness}")
                        self.counter_light.endpoint.start_fade(brightness, brightness / 1)

                else:
                    # The light is already ACTIVE:
                    if not self.presence.value:
                        # but there is no presence. Time to deactivate the light,
                        # but not immediately - wait for 20 seconds:
                        if time.time_ms() - self.presence.set > COUNTER_LIGHT_TIMEOUT:
                            self.counter_light.value = False
                            self.publish_mqtt.set_counter(0)
                            self.counter_light.endpoint.start_fade(0, self.counter_light.endpoint.current / 3)
                    else:
                        #Keep the light ACTIVE
                        self.counter_light.value = True

            else:
                # It is not dark, so the light must be OFF
                if self.counter_light.value:
                    self.counter_light.value = False
                    self.publish_mqtt.set_counter(0)
                    self.counter_light.endpoint.start_fade(0, self.counter_light.endpoint.current / 3)

    async def carswitch_task(self):
        while not self.exit:
            while not self.carswitch.on:
                await asyncio.sleep(1)
            await self.carswitch.event.wait()
            self.carswitch.event.clear()
            self.mode.apply_carswitch(self.carswitch)


    # async def lux_task(self):
    #     while not self.exit:
    #         try:
    #             reading = self.lux.endpoint.read()
    #             if self.lux.value != reading:
    #                 self.lux.value = reading
    #                 await self.publish(self.topic_live,
    #                                    {"live": True, "error": f"R:{reading}"}, True)
    #             await asyncio.sleep(5)
    #         except Exception as e:
    #             await self.publish(self.topic_live, {"live": True, "error": f"E:{str(e)}"}, True)
    #             await asyncio.sleep(5)

    async def start(self):
        await super().start()
        self.lights.task = asyncio.create_task(self.light_task())
        self.publish_mqtt.task = asyncio.create_task(self.publish_mqtt_task())
        self._control_task = asyncio.create_task(self.control_task())
        # self.lux.task = asyncio.create_task(self.lux_task())
        self.presence.task = asyncio.create_task(self.presence_task())
        self.switch.task = asyncio.create_task(self.switch_task())
        self.counter_light.task = asyncio.create_task(self.counter_light_task())
        self.carswitch.start()
        self._carswitch_task = asyncio.create_task(self.carswitch_task())

    def deinit(self):
        super().deinit()
        self.lights.task.cancel()
        self.publish_mqtt.task.cancel()
        self._control_task.cancel()
        # self.lux.task.cancel()
        self.presence.task.cancel()
        self.switch.task.cancel()
        self.counter_light.task.cancel()
        self.lights.endpoint.deinit()
        self.power.endpoint.off()
        self.carswitch.deinit()
        self._carswitch_task.cancel()

if __name__ == "__main__":
    KLampApplication().run()

# Radar initial setup:
#
# from ld2410 import LD2410
# from machine import UART
# radar = LD2410(UART(1, baudrate=256000, bits=8, parity=None, stop=1, tx=23, rx=22, timeout=1))
# radar.read_detection_params()
#
# radar.edit_detection_params(4, 4, 1)
# radar.edit_gate_sensitivity(0, 30, 0)
# radar.edit_gate_sensitivity(1, 30, 0)
# radar.edit_gate_sensitivity(2, 30, 30)
# radar.edit_gate_sensitivity(3, 30, 60)
# radar.edit_gate_sensitivity(4, 30, 30)
# radar.edit_gate_sensitivity(5, 30, 30)
# radar.edit_gate_sensitivity(6, 30, 30)
# radar.edit_gate_sensitivity(7, 30, 30)


# ([4, 4, 1],
# [40, 40, 40, 30, 40, 40, 40, 40],
# [0, 0, 40, 60, 40, 40, 40, 40])
