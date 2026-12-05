import asyncio
import datetime
import json
import traceback
import uuid
from typing import Any

from starlette.responses import JSONResponse
from starlette.websockets import WebSocketState, WebSocketDisconnect
from websockets.exceptions import ConnectionClosed
from classy_fastapi import Routable, get, websocket, post
from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from dateutil.relativedelta import relativedelta

from backend.storage import Laundry
from configuration import Topic
from backend.tools import json_serial, json_deserial, MQTTClient

import logging
logger = logging.getLogger(__name__)
# logger.setLevel(logging.DEBUG)

class PrettyJSONResponse(JSONResponse):

    def render(self, content) -> bytes:
        return json.dumps(content, ensure_ascii=False, allow_nan=False,
                          indent=2, separators=(",", ":")).encode("utf-8")


class ConnectionManager:
    MQTT_SUBSCRIPTIONS = [
        Topic.OnAir.format("+", "+")
    ]

    def __init__(self) -> None:
        self.connections = {}
        self.mqtt = MQTTClient(on_connect=self.on_connect, on_message=self.on_message, on_disconnect=self.on_disconnect)
        self.onair = {}

    def on_start(self):
        self.mqtt.loop_start()
        logger.info("ON START!!!")

    def on_stop(self):
        self.mqtt.disconnect()
        self.mqtt.loop_stop()
        logger.info("ON STOP!!!")

    def on_connect(self, client, userdata, flags, reason_code, properties):
        logger.info(f"Connected with result code: {reason_code}, flags: {flags}, userdata: {userdata}")
        for topic in self.MQTT_SUBSCRIPTIONS:
            client.subscribe(topic)

    def on_disconnect(self, *args, **kwargs):
        logger.info("MQTT disconnected!")

    def on_message(self, client, userdata, msg):
        try:
            decoded = msg.payload.decode()
            if decoded:
                logger.debug("[{}]{}".format(msg.topic, decoded))
                facet, device = Topic.OnAir.parse(msg.topic)
                message = json_deserial(decoded)
                if isinstance(message, dict):
                    message["name"] = device
                #if facet != "live":
                 #   message["live"] = self.onair.get("live") and self.onair["live"].get(device) and self.onair["live"][device]["value"]
                if not self.onair.get(facet):
                    self.onair[facet] = {}
                self.onair[facet][device] = message
                asyncio.run(self.send_message(self.prepare_response(facet), facet))
        except Exception as e:
            logger.fatal("Exception caught! {}".format(e))
            logger.fatal("On message: [{}]{}".format(msg.topic, msg.payload.decode()))
            traceback.print_exc()

    def prepare_response(self, facet: str):
        return json_serial({"status": "OK", "result": list(self.onair[facet].values())})

    async def connect(self, ws: WebSocket, facet: str) -> str:
        await ws.accept()
        id = str(uuid.uuid4())
        logger.debug("Client #{} connected".format(id))
        if not self.connections.get(facet):
            self.connections[facet] = {}
        self.connections[facet][id] = ws
        await ws.send_text(self.prepare_response(facet))
        return id

    async def disconnect(self, id, facet: str) -> None:
        logger.debug("Client #{} removed from manager".format(id))
        del self.connections[facet][id]

    async def send_message(self, message, facet: str) -> None:
        if self.connections.get(facet):
            for id, ws in self.connections[facet].items():
                try:
                    await ws.send_text(message)
                except ConnectionClosed:
                    logger.debug("Client #{} disconnected while send".format(id))
                    await self.disconnect(id, facet)

    async def send_control_message(self, message: dict) -> None:
        topic = Topic.Device.format(message["name"], Topic.Device.Facility.control)
        msg = json_serial(message)
        logger.info("publish - topic: {}, message: {}".format(topic, msg))
        self.mqtt.publish(topic, msg, retain=True)


class HomeCtrlAPI(Routable):

    def __init__(self) -> None:
        super().__init__(prefix='/homectrl/v1')
        self.connection_manager = ConnectionManager()

    async def ws_facet(self, ws: WebSocket, facet: str):
        id = await self.connection_manager.connect(ws, facet)
        try:
            while ws.application_state == WebSocketState.CONNECTED:
                data = await ws.receive_text()
                logger.debug("Client {} recv data: {}".format(id, data))
                await asyncio.sleep(1)
        except WebSocketDisconnect:
            logger.debug("Client {} disconnected while recv".format(id))
            await self.connection_manager.disconnect(id, facet)
        logger.debug("Client {} has gone".format(id))

    @websocket("/ws/humidity")
    async def humidity(self, ws: WebSocket):
        await self.ws_facet(ws, "humidity")

    @websocket("/ws/temperature")
    async def temperature(self, ws: WebSocket):
        await self.ws_facet(ws, "temperature")

    @websocket("/ws/pressure")
    async def pressure(self, ws: WebSocket):
        await self.ws_facet(ws, "pressure")

    @websocket("/ws/live")
    async def live(self, ws: WebSocket):
        await self.ws_facet(ws, "live")

    @websocket("/ws/light")
    async def light(self, ws: WebSocket):
        await self.ws_facet(ws, "light")

    @websocket("/ws/darkness")
    async def darkness(self, ws: WebSocket):
        await self.ws_facet(ws, "darkness")

    @websocket("/ws/presence")
    async def presence(self, ws: WebSocket):
        await self.ws_facet(ws, "presence")

    @websocket("/ws/radio")
    async def radio(self, ws: WebSocket):
        await self.ws_facet(ws, "radio")

    @websocket("/ws/voltage")
    async def voltage(self, ws: WebSocket):
        await self.ws_facet(ws, "voltage")

    @websocket("/ws/electricity")
    async def electricity(self, ws: WebSocket):
        await self.ws_facet(ws, "electricity")

    @websocket("/ws/doors")
    async def doors(self, ws: WebSocket):
        await self.ws_facet(ws, "doors")

    @websocket("/ws/bell")
    async def bell(self, ws: WebSocket):
        await self.ws_facet(ws, "bell")

    @websocket("/ws/moisture")
    async def moisture(self, ws: WebSocket):
        await self.ws_facet(ws, "moisture")

    @websocket("/ws/activity")
    async def activity(self, ws: WebSocket):
        await self.ws_facet(ws, "activity")

    @websocket("/ws/calendar")
    async def calendar(self, ws: WebSocket):
        await self.ws_facet(ws, "calendar")

    # @get("/chart/{period}/{facet}/{device}")
    # async def get_basic_chart(self, period: str, facet: str, device: str):
    #     cache = Chart.get_last(facet[0].upper() + facet[1:], ChartPeriod.from_str(period), device)
    #     if not cache:
    #         return Response(status_code=status.HTTP_404_NOT_FOUND)
    #     return Response(content=cache.getvalue(), media_type="image/png", status_code=status.HTTP_200_OK)

    @get("/dump", response_class=PrettyJSONResponse)
    async def dump(self):
        return self.connection_manager.onair

    @get("/stats/activity/laundry")
    async def stats_laundry(self):
        result = {}
        report = Laundry.report()

        this_month = datetime.date.today().strftime("%Y-%m")
        result["this_month"] = next((x for x in report if x["month"] == this_month), {'month': this_month, 'count': 0, 'energy': 0})
        last_month = (datetime.date.today() - relativedelta(months=1)).strftime("%Y-%m")
        result["last_month"] = next((x for x in report if x["month"] == last_month), {'month': last_month, 'count': 0, 'energy': 0})

        return result

    @get("/capabilities")
    async def capabilities(self):
        return self.connection_manager.onair.get("capabilities")

    @websocket("/ws/state")
    async def state(self, ws: WebSocket):
        await self.ws_facet(ws, "state")

    @post("/control")
    async def control(self, data: dict):
        logger.info("CONTROL: {}".format(data))
        name = data["name"]
        capabilities = self.connection_manager.onair.get("capabilities")
        if name in capabilities:
            await self.connection_manager.send_control_message(data)
        else:
            raise HTTPException(status_code=400, detail="device name error")

    @get("/health/live")
    async def health_live(self):
        return {"status": "pass"}

    @get("/health/ready")
    async def health_ready(self):
        return {
            "status": "pass",
            "checks": {
                "dummy": {
                    "status": "pass"
                }
            }
        }

    # @get("/pressure")
    # async def get_presence(self):
    #     return self._get_currents(Pressure)
    #
    # @get("/radio")
    # async def get_radio(self):
    #     live = Live.get_last("radio")
    #     result = {"status": "OK"}
    #     radio = Radio.get_last()
    #     result["result"] = radio.__dict__['__data__'] if radio else {}
    #     result["result"]["is_alive"] = live.value if live else False
    #     return result
    #
    #
    # def _get_currents(clazz):
    #     result = [{
    #         "timestamp": obj.create_at,
    #         "name": obj.name_id,
    #         "value": obj.value
    #     }
    #         for obj in clazz.get_currents()
    #     ]
    #     return {"status": "OK", "result": result}


api = HomeCtrlAPI()


@asynccontextmanager
async def lifespan(app: FastAPI):
    api.connection_manager.on_start()
    yield
    api.connection_manager.on_stop()


app = FastAPI(lifespan=lifespan)

app.include_router(api.router)
origins = [
    "http://localhost:3000",
    "http://localhost:8080",
    "http://status.home.arpa:3000",
    "http://status.home.arpa:80",
    "http://status.home.arpa",
    "http://status.home:3000",
    "http://status.home:80",
    "http://status.home",
    "http://kiosk.home:80",
    "http://kiosk.home",
]
app.add_middleware(
    CORSMiddleware, # type: ignore[arg-type]
    allow_origins=origins, # type: ignore[arg-type]
    allow_credentials=True, # type: ignore[arg-type]
    allow_methods=["*"], # type: ignore[arg-type]
    allow_headers=["*"], # type: ignore[arg-type]
)


UVICORN_LOG_CONFIG: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "()": "uvicorn.logging.DefaultFormatter",
            "fmt": "[%(asctime)s][%(levelname)s][%(name)s] %(message)s",
            "use_colors": None,
        },
        "access": {
            "()": "uvicorn.logging.AccessFormatter",
            "fmt": '[%(asctime)s][%(levelname)s][%(name)s] %(client_addr)s - "%(request_line)s" %(status_code)s',  # noqa: E501
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stderr",
        },
        "access": {
            "formatter": "access",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
        "uvicorn.error": {"level": "INFO"},
        "uvicorn.access": {"handlers": ["access"], "level": "INFO", "propagate": False},
    },
}


if __name__ == "__main__":

    import uvicorn

    # if socket.gethostname() == 'pi':
    #     bind_to = '192.168.0.24'
    # else:
    #     bind_to = 'localhost'

    #    bind_to = 'status.home'
    bind_to = '0.0.0.0'

    uvicorn.run("__main__:app", host=bind_to, port=8000, workers=1, log_config=UVICORN_LOG_CONFIG)
