import asyncio
import logging
from collections import deque

import backend.modules.stp8modbus as modbus

from backend.services.onairservice import OnAirService
from configuration import Topic
from backend.tools import json_serial
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from pymodbus.client import AsyncModbusTcpClient
from statistics import median, mean

logger = logging.getLogger("onair.inverter")

INVERTER_HOST = 'inverter.home'
INVERTER_PORT = 502

class Inverter(OnAirService):

    def __init__(self):
        super().__init__()
        self.exit = False
        self.stp8Client = None
        self.active_power = deque(maxlen=10)
        self.darkness = None

    @staticmethod
    def is_darkness(last: list):
        return median(last) < 350

    @staticmethod
    def no_none(val):
        return 0 if val is None else val

    async def inverter(self) -> None:
        if self.stp8Client is None:
            self.stp8Client = AsyncModbusTcpClient(INVERTER_HOST, port=INVERTER_PORT)
        if not self.stp8Client.connected:
            await self.stp8Client.connect()

        result: dict[str, object] = {
            "electricity": {
                "voltage": (await modbus.read(self.stp8Client, 'dc_voltage_1_v', self.no_none)).get('value'),
                "current": (await modbus.read(self.stp8Client, 'dc_current_1_a', self.no_none)).get('value'),
                "active_power": (await modbus.read(self.stp8Client, 'dc_power_1_w', self.no_none)).get('value'),
            }
        }

        self.active_power.append(result['electricity']['active_power'])

        last = list(self.active_power)
        # logger.info(f"Active power mean: {mean(last)}, median: {median(last)}, values: {last}")

        dark = self.is_darkness(last)
        if self.darkness != dark:
            self.darkness = dark
            result['darkness'] = dark
            logger.info(f"Darkness switch: {dark}")

        logger.debug(f"{result}")
        self.mqtt.publish(Topic.Device.format("inverter", Topic.Device.Facility.data), json_serial(result), retain=True)


    async def run(self) -> None:
        scheduler = AsyncIOScheduler()

        scheduler.add_job(self.inverter, CronTrigger.from_crontab("*/1 * * * *"))

        scheduler.start()
        await asyncio.Event().wait()
        scheduler.shutdown()
