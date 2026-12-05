#!/usr/bin/env -S bash -c '"$(dirname $(readlink $0 || echo $0))/env/bin/python" "$0" "$@"'
# PYTHON_ARGCOMPLETE_OK
# set environment variable _ARC_DEBUG to debug argcomplete

import argparse, argcomplete
import asyncio
import logging
import time

services = ["onair", "restapi", "attic", "uroom", "charts", "devel", "devel-mqtt"]

parser = argparse.ArgumentParser(description="HomeCtrl service launcher", add_help=True)
parser.add_argument("service",  choices=services, help="Backend service to start")
argcomplete.autocomplete(parser)
args = parser.parse_args()

logging.basicConfig(level=logging.INFO)
# logging.basicConfig(level=logging.DEBUG)
for handler in logging.getLogger().handlers:
    handler.setFormatter(logging.Formatter("[%(asctime)s][%(levelname)s][%(name)s] %(message)s"))


system = args.service

if system == "onair":

    from backend.onair import OnAir

    logging.info("Starting OnAir...")
    onAir = OnAir()
    try:
        onAir.start()
        while True:
            time.sleep(100)
    except KeyboardInterrupt:
        logging.info("Stopping OnAir...")
        onAir.stop()
        logging.info("Stopped OnAir")


elif system == "restapi":
    import uvicorn
    import socket
    from backend.restapi import app, UVICORN_LOG_CONFIG

    if socket.gethostname() == 'pi':
        # bind_to = 'status.home'
        bind_to = '0.0.0.0'
    else:
        bind_to = 'localhost'

    uvicorn.run("backend.restapi:app", host=bind_to, port=8000, workers=1, log_config=UVICORN_LOG_CONFIG,
        ws="websockets", ws_ping_interval=30.0, ws_ping_timeout=10.0)

elif system == "charts":
    from backend.charts import ChartsGenerator
    try:
        ChartsGenerator().start()
    except KeyboardInterrupt:
        pass

elif system == "attic":
    from backend.devices.attic.attic import AtticApplication
    AtticApplication().run()
elif system == "uroom":
    from backend.devices.uroom.uroom import URoomApplication
    URoomApplication().run()

elif system == "devel":
    # put your devel code here
    # that will run with proper python environment

    # from backend.services.meteocmp import MeteoCmp
    # service = MeteoCmp()
    # asyncio.run(service.meteocmp())

    # import json
    # logger = logging.getLogger("onair.meteofcst")
    # logger.setLevel(logging.DEBUG)
    # from backend.services.meteofcst import MeteoForcast
    # service = MeteoForcast()
    # #asyncio.run(service.dojob())
    # data = asyncio.run(service.data())
    # json.dump(data, open("meteofcst_meteopl.json", "w"))

    # logger = logging.getLogger("onair.holidays")
    # logger.setLevel(logging.DEBUG)
    # from backend.services.holidays import Holidays
    # service = Holidays()
    # asyncio.run(service.dojob())

    logger = logging.getLogger("onair.calendar")
    logger.setLevel(logging.DEBUG)
    from backend.services.calendar.googlecalendar import GoogleCalendar
    service = GoogleCalendar()
    asyncio.run(service.events())

elif system == "devel-mqtt":
    logger = logging.getLogger("devel.getmqtt")
    logger.setLevel(logging.DEBUG)
    from devel.getmqtt import GetMQTT
    asyncio.run(GetMQTT().main())

else:
    print("Unknown subsystem: {}".format(system))
    raise SystemExit
