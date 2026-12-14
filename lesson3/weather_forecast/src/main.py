import datetime
import flet as ft
import requests

# 気象庁APIのエンドポイント
AREA_URL = "http://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"

WEATHER_CODE_MAP = {
    "100": ("晴", ft.Icons.WB_SUNNY_ROUNDED, ft.Colors.AMBER_600),
    "101": ("晴時々曇", ft.Icons.WB_CLOUDY_ROUNDED, ft.Colors.ORANGE_500),
    "102": ("晴一時雨", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "104": ("晴一時雪", ft.Icons.AC_UNIT_ROUNDED, ft.Colors.LIGHT_BLUE_400),
    "110": ("晴のち時々曇", ft.Icons.WB_CLOUDY_ROUNDED, ft.Colors.ORANGE_500),
    "112": ("晴のち一時雨", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "200": ("曇", ft.Icons.CLOUD_ROUNDED, ft.Colors.BLUE_GREY_500),
    "201": ("曇時々晴", ft.Icons.WB_CLOUDY_ROUNDED, ft.Colors.ORANGE_400),
    "202": ("曇一時雨", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "204": ("曇一時雪", ft.Icons.AC_UNIT_ROUNDED, ft.Colors.LIGHT_BLUE_400),
    "210": ("曇のち時々晴", ft.Icons.WB_CLOUDY_ROUNDED, ft.Colors.ORANGE_400),
    "212": ("曇のち一時雨", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "300": ("雨", ft.Icons.UMBRELLA_ROUNDED, ft.Colors.INDIGO_500),
    "301": ("雨時々晴", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "302": ("雨時々止む", ft.Icons.WATER_DROP_ROUNDED, ft.Colors.BLUE_500),
    "400": ("雪", ft.Icons.AC_UNIT_ROUNDED, ft.Colors.CYAN_500),
}

WEEKDAYS_JA = ["月", "火", "水", "木", "金", "土", "日"]


def parse_weather_code(code: str):
    if code in WEATHER_CODE_MAP:
        return WEATHER_CODE_MAP[code]
    if code.startswith("1"):
        return "晴", ft.Icons.WB_SUNNY_ROUNDED, ft.Colors.AMBER_600
    elif code.startswith("2"):
        return "曇", ft.Icons.CLOUD_ROUNDED, ft.Colors.BLUE_GREY_500
    elif code.startswith("3"):
        return "雨", ft.Icons.UMBRELLA_ROUNDED, ft.Colors.INDIGO_500
    elif code.startswith("4"):
        return "雪", ft.Icons.AC_UNIT_ROUNDED, ft.Colors.CYAN_500
    return f"天気({code})", ft.Icons.WB_SUNNY_ROUNDED, ft.Colors.AMBER_500


def main(page: ft.Page):
    page.title = "週間天気予報"
    page.padding = 0
    page.bgcolor = "#F1F5F9"
    page.scroll = ft.ScrollMode.AUTO

    centers = {}
    offices = {}
    area_error = None
    try:
        area_data = requests.get(AREA_URL).json()
        centers = area_data["centers"]
        offices = area_data["offices"]
    except Exception as e:
        area_error = str(e)

    selected_center_code = next(iter(centers), None)
    selected_office_code = None

    def fetch_forecast_json(area_code: str):
        """404になる地域コードを自動フォールバックして取得"""
        res = requests.get(FORECAST_URL.format(area_code))
        if res.status_code == 200:
            return res.json()

        known_redirects = {
            "014030": "014100",
            "015000": "016000",
            "460040": "460100",
            "472000": "471000",
        }
        if area_code in known_redirects:
            res2 = requests.get(FORECAST_URL.format(known_redirects[area_code]))
            if res2.status_code == 200:
                return res2.json()

        parent_center = offices.get(area_code, {}).get("parent")
        if parent_center and parent_center in centers:
            for sibling_code in centers[parent_center]["children"]:
                if sibling_code != area_code:
                    res3 = requests.get(FORECAST_URL.format(sibling_code))
                    if res3.status_code == 200:
                        return res3.json()

        res.raise_for_status()

    # UIコンテナ定義
    center_chips_row = ft.Row(wrap=True, spacing=8, run_spacing=8)
    pref_selector_container = ft.Container()
    weather_rows = ft.ResponsiveRow(spacing=12, run_spacing=10)

    selected_area_title = ft.Text(
        "上の地方ボタンから都道府県を選択してください",
        size=22,
        weight=ft.FontWeight.BOLD,
        color="#0F172A",
    )
    selected_area_code_badge = ft.Container(visible=False)

    def load_forecast(area_code: str, area_name: str):
        nonlocal selected_office_code
        selected_office_code = area_code
        render_pref_panel()

        selected_area_title.value = f"{area_name} の週間天気予報"
        selected_area_code_badge.visible = True
        selected_area_code_badge.padding = ft.Padding.symmetric(horizontal=10, vertical=4)
        selected_area_code_badge.border_radius = 20
        selected_area_code_badge.bgcolor = "#DBEAFE"
        selected_area_code_badge.content = ft.Text(
            f"AREA CODE: {area_code}",
            size=12,
            weight=ft.FontWeight.BOLD,
            color="#1D4ED8",
        )

        weather_rows.controls.clear()
        page.update()

        try:
            data = fetch_forecast_json(area_code)
            weekly_series = data[1]["timeSeries"]
            dates = weekly_series[0]["timeDefines"]
            area_weather = weekly_series[0]["areas"][0]

            weathers = area_weather.get("weathers")
            weather_codes = area_weather.get("weatherCodes", [])
            pops = area_weather.get("pops", [])
            reliabilities = area_weather.get("reliabilities", [])

            temps_min = []
            temps_max = []
            if len(weekly_series) > 1 and weekly_series[1]["areas"]:
                temps_min = weekly_series[1]["areas"][0].get("tempsMin", [])
                temps_max = weekly_series[1]["areas"][0].get("tempsMax", [])

            for i in range(len(dates)):
                dt = datetime.date.fromisoformat(dates[i][:10])
                date_main = dt.strftime("%m/%d")
                weekday_str = WEEKDAYS_JA[dt.weekday()]

                if weathers and i < len(weathers):
                    weather_str = weathers[i]
                    if "雪" in weather_str:
                        icon_name, icon_color = ft.Icons.AC_UNIT_ROUNDED, ft.Colors.CYAN_500
                    elif "雨" in weather_str:
                        icon_name, icon_color = ft.Icons.UMBRELLA_ROUNDED, ft.Colors.INDIGO_500
                    elif "晴" in weather_str and "曇" in weather_str:
                        icon_name, icon_color = ft.Icons.WB_CLOUDY_ROUNDED, ft.Colors.ORANGE_500
                    elif "晴" in weather_str:
                        icon_name, icon_color = ft.Icons.WB_SUNNY_ROUNDED, ft.Colors.AMBER_600
                    else:
                        icon_name, icon_color = ft.Icons.CLOUD_ROUNDED, ft.Colors.BLUE_GREY_500
                elif i < len(weather_codes):
                    weather_str, icon_name, icon_color = parse_weather_code(weather_codes[i])
                else:
                    weather_str, icon_name, icon_color = "情報なし", ft.Icons.HELP_OUTLINE, ft.Colors.GREY

                t_min = temps_min[i] if i < len(temps_min) and temps_min[i] != "" else "-"
                t_max = temps_max[i] if i < len(temps_max) and temps_max[i] != "" else "-"
                pop_val = pops[i] if i < len(pops) and pops[i] != "" else "-"
                rel_val = reliabilities[i] if i < len(reliabilities) and reliabilities[i] != "" else "-"

                row_card = ft.Container(
                    col={"xs": 12, "md": 12, "lg": 6},
                    bgcolor=ft.Colors.WHITE,
                    border=ft.Border.all(1, "#E2E8F0"),
                    border_radius=12,
                    padding=ft.Padding.symmetric(horizontal=20, vertical=14),
                    shadow=ft.BoxShadow(
                        blur_radius=6,
                        color=ft.Colors.with_opacity(0.04, ft.Colors.BLACK),
                        offset=ft.Offset(0, 2),
                    ),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Text(
                                        date_main,
                                        size=16,
                                        weight=ft.FontWeight.BOLD,
                                        color="#0F172A",
                                    ),
                                    ft.Container(
                                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                                        border_radius=6,
                                        bgcolor="#FEE2E2" if dt.weekday() == 6 else ("#DBEAFE" if dt.weekday() == 5 else "#F1F5F9"),
                                        content=ft.Text(
                                            weekday_str,
                                            size=12,
                                            weight=ft.FontWeight.BOLD,
                                            color="#DC2626" if dt.weekday() == 6 else ("#2563EB" if dt.weekday() == 5 else "#475569"),
                                        ),
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.Container(
                                        padding=8,
                                        border_radius=10,
                                        bgcolor=ft.Colors.with_opacity(0.12, icon_color),
                                        content=ft.Icon(icon_name, size=24, color=icon_color),
                                    ),
                                    ft.Text(
                                        weather_str,
                                        size=14,
                                        weight=ft.FontWeight.W_600,
                                        color="#1E293B",
                                    ),
                                ],
                            ),
                            ft.Row(
                                spacing=14,
                                controls=[
                                    ft.Row(
                                        spacing=4,
                                        controls=[
                                            ft.Text(
                                                f"{t_min}°",
                                                size=15,
                                                weight=ft.FontWeight.BOLD,
                                                color="#2563EB",
                                            ),
                                            ft.Text("/", size=13, color="#CBD5E1"),
                                            ft.Text(
                                                f"{t_max}°",
                                                size=15,
                                                weight=ft.FontWeight.BOLD,
                                                color="#EA580C",
                                            ),
                                        ],
                                    ),
                                    ft.Container(width=1, height=20, bgcolor="#E2E8F0"),
                                    ft.Column(
                                        spacing=2,
                                        horizontal_alignment=ft.CrossAxisAlignment.END,
                                        controls=[
                                            ft.Row(
                                                spacing=3,
                                                controls=[
                                                    ft.Icon(ft.Icons.WATER_DROP_ROUNDED, size=13, color="#0284C7"),
                                                    ft.Text(f"{pop_val}%", size=12, weight=ft.FontWeight.W_600, color="#334155"),
                                                ],
                                            ),
                                            ft.Text(f"信頼度 {rel_val}", size=11, color="#64748B"),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                )
                weather_rows.controls.append(row_card)

        except Exception as e:
            weather_rows.controls.append(
                ft.Text(f"データの取得に失敗しました: {e}", color=ft.Colors.RED_600)
            )

        page.update()

    def select_center(center_code: str):
        nonlocal selected_center_code
        selected_center_code = center_code
        render_center_chips()
        render_pref_panel()
        page.update()

    def render_center_chips():
        center_chips_row.controls.clear()
        for c_code, c_info in centers.items():
            is_selected = c_code == selected_center_code
            center_chips_row.controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    border_radius=8,
                    bgcolor="#2563EB" if is_selected else "#1E293B",
                    border=ft.Border.all(1, "#3B82F6" if is_selected else "#334155"),
                    on_click=lambda e, code=c_code: select_center(code),
                    content=ft.Text(
                        c_info["name"],
                        size=13,
                        weight=ft.FontWeight.BOLD if is_selected else ft.FontWeight.W_500,
                        color=ft.Colors.WHITE if is_selected else "#CBD5E1",
                    ),
                )
            )

    def render_pref_panel():
        """ExpansionTile と ListTile を使った都道府県選択パネル"""
        if not selected_center_code or selected_center_code not in centers:
            return

        center_info = centers[selected_center_code]
        pref_tiles = []

        for o_code in center_info["children"]:
            if o_code in offices:
                o_name = offices[o_code]["name"]
                is_selected = o_code == selected_office_code
                pref_tiles.append(
                    ft.Container(
                        col={"xs": 12, "sm": 6, "md": 4, "lg": 3},
                        bgcolor="#EFF6FF" if is_selected else "#F8FAFC",
                        border=ft.Border.all(1, "#2563EB" if is_selected else "#E2E8F0"),
                        border_radius=10,
                        content=ft.ListTile(
                            dense=True,
                            leading=ft.Icon(
                                ft.Icons.PLACE_ROUNDED,
                                size=20,
                                color="#2563EB" if is_selected else "#64748B",
                            ),
                            title=ft.Text(
                                o_name,
                                size=13,
                                weight=ft.FontWeight.BOLD if is_selected else ft.FontWeight.W_500,
                                color="#1D4ED8" if is_selected else "#0F172A",
                            ),
                            subtitle=ft.Text(
                                f"コード: {o_code}",
                                size=11,
                                color="#3B82F6" if is_selected else "#94A3B8",
                            ),
                            on_click=lambda e, code=o_code, name=o_name: load_forecast(code, name),
                        ),
                    )
                )

        pref_selector_container.bgcolor = ft.Colors.WHITE
        pref_selector_container.border = ft.Border.all(1, "#E2E8F0")
        pref_selector_container.border_radius = 12
        pref_selector_container.content = ft.ExpansionTile(
            expanded=True,
            icon_color="#2563EB",
            title=ft.Row(
                spacing=8,
                controls=[
                    ft.Icon(ft.Icons.MAP_OUTLINED, size=18, color="#2563EB"),
                    ft.Text(
                        f"{center_info['name']} の都道府県一覧（{selected_center_code}）",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color="#0F172A",
                    ),
                ],
            ),
            controls=[
                ft.Container(
                    padding=ft.Padding.only(left=16, right=16, bottom=16, top=4),
                    content=ft.ResponsiveRow(
                        spacing=8,
                        run_spacing=8,
                        controls=pref_tiles,
                    ),
                )
            ],
        )

    render_center_chips()
    render_pref_panel()

    # 上部ダークナビゲーションヘッダー（地方選択）
    top_header = ft.Container(
        bgcolor="#0F172A",
        padding=ft.Padding.symmetric(horizontal=28, vertical=20),
        content=ft.Column(
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.Icon(ft.Icons.WB_SUNNY_ROUNDED, color="#F59E0B", size=26),
                                ft.Text(
                                    "JAPAN WEATHER FORECAST",
                                    size=18,
                                    weight=ft.FontWeight.BOLD,
                                    color=ft.Colors.WHITE,
                                ),
                            ],
                        ),
                        ft.Text("気象庁防災情報API", size=12, color="#94A3B8"),
                    ],
                ),
                center_chips_row,
            ],
        ),
    )

    # メインコンテンツエリア
    body_container = ft.Container(
        padding=ft.Padding.symmetric(horizontal=28, vertical=22),
        content=ft.Column(
            spacing=18,
            controls=[
                pref_selector_container
                if not area_error
                else ft.Text(f"地域リスト取得エラー: {area_error}", color=ft.Colors.RED),
                ft.Row(
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[selected_area_title, selected_area_code_badge],
                ),
                weather_rows,
            ],
        ),
    )

    page.add(
        ft.Column(
            spacing=0,
            controls=[top_header, body_container],
        )
    )


ft.run(main)