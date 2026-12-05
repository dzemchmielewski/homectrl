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

INSIDE = 'inside'
OUTSIDE = 'outside'


class Inverter(OnAirService):

    def __init__(self):
        super().__init__()
        self.exit = False
        self.stp8Client = None
        self.active_power = deque(maxlen=10)
        self.darkness = {
            INSIDE: None,
            OUTSIDE: None,
        }

    @staticmethod
    def is_darkness(last: list) -> dict:
        return {
            INSIDE: median(last) < 350,
            OUTSIDE: mean(last[-3:]) == 0,
        }

    @staticmethod
    def no_none(val):
        return 0 if val is None else val

    async def setup_stp8client(self):
        if self.stp8Client is None:
            self.stp8Client = AsyncModbusTcpClient(INVERTER_HOST, port=INVERTER_PORT)
        if not self.stp8Client.connected:
            await self.stp8Client.connect()

    async def inverter(self) -> None:
        await self.setup_stp8client()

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
        for where in [INSIDE, OUTSIDE]:
            if self.darkness[where] != dark[where]:
                self.darkness[where] = dark[where]
                logger.info(f"[{where}] darkness switch: {self.darkness[where]}")
                self.mqtt.publish(Topic.Device.format(where, Topic.Device.Facility.data),
                                  json_serial({'darkness': self.darkness[where]}), retain=True)

        logger.debug(f"{result}")
        self.mqtt.publish(Topic.Device.format("inverter", Topic.Device.Facility.data), json_serial(result), retain=True)


    async def daily(self) -> None:
        await self.setup_stp8client()
        production = (await modbus.read(self.stp8Client, 'energy_today_wh', self.no_none)).get('value')
        logger.info(f"Production today (wh): {production}")
        self.mqtt.publish(Topic.Device.format("inverter", Topic.Device.Facility.data),
                          json_serial({'energy': production}), retain=True)


    async def run(self) -> None:
        scheduler = AsyncIOScheduler()

        # every minute
        scheduler.add_job(self.inverter, CronTrigger.from_crontab("*/1 * * * *"), misfire_grace_time=30)

        # every day at 23:30
        scheduler.add_job(self.daily, CronTrigger.from_crontab("30 23 * * *"),  misfire_grace_time=82800)

        scheduler.start()
        await asyncio.Event().wait()
        scheduler.shutdown()
