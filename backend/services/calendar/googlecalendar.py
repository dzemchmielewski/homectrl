import asyncio
import os
import logging
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from apscheduler.triggers.cron import CronTrigger

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from backend.services.onairservice import OnAirService
from backend.tools import json_serial
from configuration import Topic

SCOPES = ["https://www.googleapis.com/auth/calendar"]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_PATH = os.path.join(BASE_DIR, "token.json")
CREDS_PATH = os.path.join(BASE_DIR, "credentials.json")

logger = logging.getLogger("onair.calendar")

class GoogleCalendar(OnAirService):

    def __init__(self, days: int = 7):
        super().__init__()
        self.days = days
        self.topic = Topic.OnAir.format(Topic.OnAir.Facet.calendar, "events")
        self.previous = None

    def on_connect(self, client, userdata, flags, reason_code, properties):
        logger.info(f"Connected with result code: {reason_code}, flags: {flags}, userdata: {userdata}")
        client.subscribe(self.topic)

    def on_message(self, client, userdata, msg):
        if self.topic == msg.topic:
            self.previous = msg.payload.decode()
            logger.debug(f"INCOMING MSG: {self.previous}")

    @staticmethod
    def _get_calendar_service():
        creds = None
        if os.path.exists(TOKEN_PATH):
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

        # Refresh the token if expired, or run initial login if missing
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                # access_type='offline' and prompt='consent' guarantee a refresh_token is issued
                flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
                creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

            # Save the refreshed/new credentials for the next cron run
            with open(TOKEN_PATH, "w") as token_file:
                token_file.write(creds.to_json())

        return build("calendar", "v3", credentials=creds, cache_discovery=False)

    def _get_events(self, service):
        calendar_list = service.calendarList().list().execute()
        calendars = calendar_list.get('items', [])

        all_events = []

        now = datetime.now().replace(hour=0,minute=0,second=0,microsecond=0)
        now = now.astimezone(ZoneInfo('Europe/Warsaw'))
        end = now + timedelta(days=self.days)

        for calendar in calendars:
            # skip calendars the user has hidden/unchecked in the web UI
            if not calendar.get('selected', False):
                continue

            cal_id = calendar['id']
            cal_name = calendar.get('summary', 'Unnamed Calendar')

            events_result = (
                service.events()
                .list(
                    calendarId=cal_id,
                    timeMin=now.isoformat(),
                    timeMax=end.isoformat(),
                    maxResults=100,
                    singleEvents=True,
                    orderBy="startTime"
                )
                .execute()
            )

            events = events_result.get('items', [])

            for event in events:
                # tag each event with its source calendar name
                event['source_calendar'] = cal_name
                all_events.append(event)

        # Sort all combined events chronologically
        all_events.sort(key=lambda e: e['start'].get('dateTime', e['start'].get('date')))
        return all_events

    def makedate(self, doc: dict) -> datetime:
        value = doc.get('dateTime', doc.get('date'))
        dt = datetime.fromisoformat(str(value))
        if doc.get('timeZone', None) is not None:
            dt = dt.astimezone(ZoneInfo(doc['timeZone']))
        return dt

    async def events(self):
        service = self._get_calendar_service()
        gevents = self._get_events(service)
        events = []

        for event in gevents:
            events.append({
                'id': event['id'],
                'summary': event['summary'],
                'start': self.makedate(event['start']),
                'end': self.makedate(event['end']),
                'calendar': event['source_calendar']
            })

        current = json_serial(events)
        logger.debug(f"CURRENT: {current}")

        start = time.time()
        while self.previous is None and time.time() - start < 10:
            await asyncio.sleep(1)

        if self.previous is None or self.previous != current:
            logger.info(f"New events. List size: {len(events)}")
            self.mqtt.publish(self.topic, current, retain=True)


    async def run(self) -> None:
        scheduler = AsyncIOScheduler()

        # every 5 minutes
        scheduler.add_job(self.events, CronTrigger.from_crontab("*/5 * * * *"), misfire_grace_time=60)
        # scheduler.add_job(self.events, CronTrigger.from_crontab("*/1 * * * *"))

        # run once at startup:
        scheduler.add_job(self.events)

        scheduler.start()
        await asyncio.Event().wait()
        scheduler.shutdown()
