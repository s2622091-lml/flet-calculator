from dataclasses import dataclass
from datetime import date, datetime

import httpx

BASE_URL = "https://www.jma.go.jp/bosai"
AREA_URL = f"{BASE_URL}/common/const/area.json"
FORECAST_URL = f"{BASE_URL}/forecast/data/forecast/{{code}}.json"


@dataclass
class Day:
    date: date
    code: str
    weather: str = ""
    minimum: str = ""
    maximum: str = ""


def fetch_json(url):
    response = httpx.get(url, timeout=10, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def load_regions():
    data = fetch_json(AREA_URL)
    offices = data["offices"]
    return [
        (center["name"], [(code, offices[code]["name"]) for code in center["children"]])
        for center in data["centers"].values()
    ]


def dates(series):
    return [datetime.fromisoformat(value) for value in series["timeDefines"]]


def load_forecast(code):
    reports = fetch_json(FORECAST_URL.format(code=code))
    short = reports[0]
    issued_at = datetime.fromisoformat(short["reportDatetime"])
    days = {}

    # 予報区ごとの代表エリアを使い、週間予報の温度は地点名を別に表示する。
    weather_series = next(s for s in short["timeSeries"] if "weatherCodes" in s["areas"][0])
    area = weather_series["areas"][0]
    for time, weather_code, weather in zip(
        dates(weather_series), area["weatherCodes"], area["weathers"]
    ):
        day = time.date()
        days[day] = Day(day, weather_code, " ".join(weather.split()))

    weekly = reports[1]["timeSeries"] if len(reports) > 1 else []
    weekly_area = ""
    station_name = ""
    for series in weekly:
        entry = series["areas"][0]
        if "weatherCodes" in entry:
            weekly_area = entry["area"]["name"]
            for time, weather_code in zip(dates(series), entry["weatherCodes"]):
                if weather_code:
                    day = time.date()
                    days.setdefault(day, Day(day, weather_code))

        if "tempsMin" in entry:
            station_name = entry["area"]["name"]
            for time, low, high in zip(dates(series), entry["tempsMin"], entry["tempsMax"]):
                day = days.get(time.date())
                if day:
                    day.minimum, day.maximum = low, high

    for series in short["timeSeries"]:
        stations = [entry for entry in series["areas"] if "temps" in entry]
        if not stations:
            continue
        station = next(
            (entry for entry in stations if entry["area"]["name"] == station_name),
            None if station_name else stations[0],
        )
        if not station:
            continue
        station_name = station["area"]["name"]
        readings = {}
        for time, temp in zip(dates(series), station["temps"]):
            readings.setdefault(time.date(), []).append(temp)
        for day_date, temps in readings.items():
            day = days.get(day_date)
            if not day:
                continue
            # 気象庁の短期予報は日付ごとに最低・最高の順。当日の最低は表示しない。
            if day_date == issued_at.date():
                day.minimum = ""
                day.maximum = temps[-1] or day.maximum
            elif len(temps) == 2:
                low, high = temps
                day.minimum = low or day.minimum
                day.maximum = high or day.maximum
    ordered_days = sorted(days.values(), key=lambda day: day.date)
    return area["area"]["name"], weekly_area, station_name, issued_at, ordered_days[:7]
