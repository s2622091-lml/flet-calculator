import asyncio
from pathlib import Path

import flet as ft
import httpx

from forecast import load_forecast, load_regions

BACKGROUND = "#EEF4F8"
SURFACE = "#FFFFFF"
INK = "#172C3C"
MUTED = "#50697B"
BLUE = "#12678A"
ASSETS = Path(__file__).resolve().parent / "assets"

# 配布されたアイコンを共有する天気コード。一覧にない場合は基本の天気を使う。
ICON_GROUPS = {
    "100": "123 124 130 131",
    "101": "132",
    "102": "103 106 107 108 120 121 140",
    "104": "105 160 170",
    "110": "111",
    "112": "113 114 118 119 122 125 126 127 128",
    "115": "116 117 181",
    "200": "209 231",
    "201": "223",
    "202": "203 206 207 208 220 221 240",
    "204": "205 250 260 270",
    "210": "211",
    "212": "213 214 218 219 222 224 225 226",
    "215": "216 217 228 229 230 281",
    "300": "304 306 328 329 350",
    "303": "309 322",
    "311": "316 320 323 324 325",
    "313": "317 321",
    "314": "315 326 327",
    "400": "340 405 425 426 427 450",
    "403": "409",
    "406": "407",
    "411": "361 420",
    "413": "371 421",
    "414": "422 423",
}
ICON_CODES = {
    code: icon_id for icon_id, group in ICON_GROUPS.items() for code in group.split()
}
BASIC_WEATHER = {"1": "晴れ", "2": "くもり", "3": "雨", "4": "雪"}
ICON_WEATHER = {
    "101": "晴れ時々くもり", "102": "晴れ一時雨", "104": "晴れ一時雪",
    "110": "晴れのちくもり", "112": "晴れのち雨", "115": "晴れのち雪",
    "201": "くもり時々晴れ", "202": "くもり一時雨", "204": "くもり一時雪",
    "210": "くもりのち晴れ", "212": "くもりのち雨", "215": "くもりのち雪",
    "301": "雨時々晴れ", "302": "雨時々くもり", "303": "雨時々雪",
    "308": "強い雨", "311": "雨のち晴れ", "313": "雨のちくもり", "314": "雨のち雪",
    "401": "雪時々晴れ", "402": "雪時々くもり", "403": "雪時々雨",
    "406": "大雪", "411": "雪のち晴れ", "413": "雪のちくもり", "414": "雪のち雨",
}


def forecast_card(day):
    icon_id = ICON_CODES.get(day.code, day.code)
    basic = BASIC_WEATHER.get(day.code[:1], "天気情報なし")
    if not (ASSETS / "weather" / f"{icon_id}.svg").is_file():
        icon_id = day.code[:1] + "00"
    icon_path = f"weather/{icon_id}.svg"
    weather = day.weather or ICON_WEATHER.get(icon_id, basic)
    icon = (
        ft.Image(src=icon_path, width=70, height=54)
        if (ASSETS / icon_path).is_file()
        else ft.Icon(ft.Icons.CLOUD_OUTLINED, size=48, color=MUTED)
    )
    weekday = "月火水木金土日"[day.date.weekday()]
    low = f"{day.minimum}°" if day.minimum else "–"
    high = f"{day.maximum}°" if day.maximum else "–"
    return ft.Container(
        col={"xs": 6, "sm": 4, "md": 3},
        bgcolor=SURFACE,
        border_radius=16,
        padding=14,
        height=186,
        content=ft.Column(
            [
                ft.Text(f"{day.date.month}/{day.date.day}（{weekday}）",
                        weight=ft.FontWeight.BOLD, color=INK),
                icon,
                ft.Text(weather, color=INK, size=13, text_align=ft.TextAlign.CENTER,
                        max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Row(
                    [ft.Text(f"最低 {low}", color=BLUE), ft.Text(f"最高 {high}", color="#AD472B")],
                    alignment=ft.MainAxisAlignment.CENTER,
                    wrap=True,
                ),
            ],
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )


async def main(page: ft.Page):
    page.title = "天気予報"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BACKGROUND
    page.padding = 18
    page.scroll = ft.ScrollMode.AUTO

    region_content = ft.Column(spacing=4)
    title = ft.Text("地域を選んでください", size=27, weight=ft.FontWeight.BOLD, color=INK)
    details = ft.Text(color=MUTED, size=13, visible=False)
    status = ft.Text(color=MUTED)
    progress = ft.ProgressBar(visible=False, color=BLUE)
    cards = ft.ResponsiveRow(spacing=12, run_spacing=12)
    selected = None
    request_id = 0

    async def show_forecast(code, name):
        nonlocal selected, request_id
        selected = (code, name)
        request_id += 1
        current_request = request_id
        title.value = name
        details.visible = False
        cards.controls.clear()
        status.value = "予報を読み込んでいます…"
        progress.visible = True
        refresh.visible = False
        page.update()
        try:
            area, weekly_area, station, issued, days = await asyncio.to_thread(load_forecast, code)
        except (httpx.HTTPError, ValueError, KeyError, IndexError, StopIteration, TypeError):
            if current_request == request_id:
                status.value = "予報を取得できませんでした。再読み込みをお試しください。"
        else:
            if current_request == request_id:
                labels = [f"地域 {area}", issued.strftime("%m/%d %H:%M 発表")]
                if weekly_area and weekly_area != area:
                    labels.append(f"週間予報 {weekly_area}")
                if station:
                    labels.append(f"気温 {station}（℃）")
                details.value = "  ·  ".join(labels)
                details.visible = True
                cards.controls = [forecast_card(day) for day in days]
                status.value = "" if days else "表示できる予報がありません。"
        finally:
            if current_request == request_id:
                progress.visible = False
                refresh.visible = True
                page.update()

    def region_tile(code, name):
        async def choose(_):
            await show_forecast(code, name)

        return ft.ListTile(title=ft.Text(name, size=14), on_click=choose)

    async def populate_regions(_=None):
        region_content.controls = [ft.Text("地域を読み込んでいます…", color=MUTED)]
        page.update()
        try:
            groups = await asyncio.to_thread(load_regions)
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            region_content.controls = [
                ft.Text("地域を取得できませんでした。", color=MUTED),
                ft.TextButton(content="再読み込み", on_click=populate_regions),
            ]
            page.update()
            return

        region_content.controls = [
            ft.ExpansionTile(
                title=ft.Text(group_name, color=INK, weight=ft.FontWeight.W_500),
                controls=[region_tile(code, name) for code, name in offices],
                expanded=any(code == "130000" for code, _ in offices),
            )
            for group_name, offices in groups
        ]
        page.update()
        tokyo = next((name for _, offices in groups for code, name in offices if code == "130000"), None)
        if tokyo and selected is None:
            await show_forecast("130000", tokyo)

    async def reload_forecast(_):
        if selected:
            await show_forecast(*selected)

    refresh = ft.IconButton(
        icon=ft.Icons.REFRESH, tooltip="予報を再読み込み", on_click=reload_forecast, visible=False
    )
    page.add(
        ft.Container(
            padding=18,
            bgcolor=INK,
            border_radius=16,
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.WB_SUNNY_OUTLINED, color="#FAD27E"),
                    ft.Text("天気予報", size=22, weight=ft.FontWeight.BOLD, color=SURFACE),
                ],
            ),
        ),
        ft.ResponsiveRow(
            [
                ft.Container(
                    col={"xs": 12, "md": 3},
                    bgcolor=SURFACE,
                    border_radius=16,
                    padding=12,
                    content=ft.Column(
                        [
                            ft.Text("地域を選択", size=16, weight=ft.FontWeight.BOLD, color=INK),
                            region_content,
                        ]
                    ),
                ),
                ft.Container(
                    col={"xs": 12, "md": 9},
                    padding=ft.Padding.only(left=4, right=4, top=6),
                    content=ft.Column(
                        [
                            ft.Row([title, refresh], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            details,
                            progress,
                            status,
                            cards,
                            ft.Text("出典　気象庁の天気予報（日本時間）", size=12, color=MUTED),
                        ],
                        spacing=10,
                    ),
                ),
            ],
            spacing=16,
            run_spacing=16,
        ),
    )
    await populate_regions()


if __name__ == "__main__":
    ft.run(main, assets_dir=str(ASSETS))
