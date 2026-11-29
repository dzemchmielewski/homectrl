# HomeCtrl kiosk

Vite + React + TypeScript. Fixed 1024×600 canvas, dark theme, live light states over WebSocket.

    cp .env.example .env     # set VITE_BACKEND_URL (build-time)
    npm install
    npm run dev              # add ?debug to the URL to print light names on the plan
    npm run build            # static files in dist/
    python3 -m http.server -d dist 8080

Kiosk: `chromium --kiosk --noerrdialogs --disable-infobars http://localhost:8080`

Map backend light names to plan positions in `src/lightMap.ts`.
