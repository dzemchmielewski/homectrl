import time
from pathlib import Path

import requests

HERE = Path(__file__).parent


if __name__ == '__main__':

    session = requests.Session()

    for n in range(0, 10):
        for z in range(0, 10):
            for dn in ['d', 'n']:
                url = f"https://meteo.imgw.pl/assets/images/weather-icons/{dn}/n{n}z{z}0.svg"
                resp = session.get(url, timeout=10)
                if resp.status_code != 200:
                    continue
                out = HERE / dn / f"n{n}z{z}0.svg"
                out.write_bytes(resp.content)
                print(f"saved {out.relative_to(HERE)}")
                time.sleep(0.1)
