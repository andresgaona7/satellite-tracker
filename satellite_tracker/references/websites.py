"""Reference sources that read live values from public tracking websites
with Selenium (pip install selenium; needs Chrome).

These match the page layouts of n2yo.com and orbtrack.org as they were in
2024. Websites change their markup without notice, so expect to update the
element ids before using them again. The rest of the comparison tester does
not depend on them.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from ..compare import ReferenceSample


def _browser(url: str, wait_s: float):
    from selenium import webdriver

    browser = webdriver.Chrome()
    browser.get(url)
    time.sleep(wait_s)
    return browser


def _utc_today_at(hms: str) -> datetime:
    h, m, s = (int(float(x)) for x in hms.split(":"))
    now = datetime.now(timezone.utc)
    return now.replace(hour=h, minute=m, second=s, microsecond=0)


def _number(text: str) -> float:
    return float(text.split("°")[0].split(" ")[0])


class N2yoReference:
    """https://www.n2yo.com/?s=<NORAD id>&live=1 (uses the observer location
    the site detects or the one you set on the page)."""

    def __init__(self, norad_id: int, wait_s: float = 15) -> None:
        self.browser = _browser(f"https://www.n2yo.com/?s={norad_id}&live=1", wait_s)

    def sample(self) -> ReferenceSample:
        from selenium.webdriver.common.by import By

        table = self.browser.find_element(By.ID, "tabledata")
        read = lambda eid: table.find_element(By.ID, eid).text  # noqa: E731
        return ReferenceSample(
            time=_utc_today_at(read("utctime")),
            longitude_deg=_number(read("satlng")),
            latitude_deg=_number(read("satlat")),
            altitude_km=_number(read("sataltkm")),
            azimuth_deg=_number(read("sataz")),
            elevation_deg=_number(read("satel")),
        )


class OrbtrackReference:
    """https://www.orbtrack.org/#/?satName=<name>. Click a ground observer on
    the map first; ``observer()`` then returns its latitude and longitude so
    the tracker can use the same station."""

    def __init__(self, sat_name: str, wait_s: float = 5) -> None:
        self.browser = _browser(f"https://www.orbtrack.org/#/?satName={sat_name}", wait_s)

    def _popup(self):
        from selenium.webdriver.common.by import By

        return self.browser.find_element(By.ID, "popup-content")

    def wait_for_observer(self, poll_s: float = 1.0) -> tuple[float, float]:
        from selenium.webdriver.common.by import By

        while self._popup().find_element(By.ID, "obsAzi").text == "":
            print("Select a ground observer on the map.")
            time.sleep(poll_s)
        return self.observer()

    def observer(self) -> tuple[float, float]:
        from selenium.webdriver.common.by import By

        p = self._popup()
        return _number(p.find_element(By.ID, "obsLat").text), _number(p.find_element(By.ID, "obsLon").text)

    def sample(self) -> ReferenceSample:
        from selenium.webdriver.common.by import By

        info = self.browser.find_element(By.ID, "latlon_test")
        p = self._popup()
        return ReferenceSample(
            time=_utc_today_at(self.browser.find_element(By.ID, "satUTC").text.split(" ")[0]),
            longitude_deg=_number(info.find_element(By.ID, "satLon").text),
            latitude_deg=_number(info.find_element(By.ID, "satLat").text),
            altitude_km=_number(info.find_element(By.ID, "satHeight").text),
            azimuth_deg=_number(p.find_element(By.ID, "obsAzi").text),
            elevation_deg=_number(p.find_element(By.ID, "obsEle").text),
        )
