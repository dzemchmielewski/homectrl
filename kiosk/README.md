# HomeCtrl kiosk

Vite + React + TypeScript. Fixed 1024×600 canvas, dark theme, live light states over WebSocket.

    cp .env.example .env     # set VITE_BACKEND_URL (build-time)
    npm install
    npm run dev              # add ?debug to the URL to print light names on the plan
    npm run build            # static files in dist/
    python3 -m http.server -d dist 8080

Kiosk: `chromium --kiosk --noerrdialogs --disable-infobars http://localhost:8080`

Map backend light names to plan positions in `src/lightMap.ts`.

Views: the buttons in the right panel switch the main panel (`src/views.ts`). "Home plan" shows the
floor plan; "Calendar" shows today + the next 6 days from `/ws/calendar` (each message is treated as
the full current event list; multi-day events appear on every day they span).
