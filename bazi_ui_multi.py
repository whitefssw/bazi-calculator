"""
八字计算器 Web UI - 中英双语版
支持大洲-国家-城市三级联动选择
支持获取当前位置
"""

import gradio as gr
from bazi_calculator import BaziCalculator
from ui_helpers import format_all
from city_data import (
    ALL_CITIES, CITY_REGIONS, get_city_bilingual_name, get_city_regions_bilingual,
    get_continents, get_countries_by_continent, get_cities_by_continent_country,
    get_coords_by_selection, OVERSEAS_COUNTRY_CITIES, CHINA_CITIES, get_china_region_cities,
    CONTINENTS_EN, COUNTRIES_EN, CITY_NAME_TRANSLATIONS
)

LANG_EN = {
    "title": "🧧 Bazi Calculator",
    "subtitle": "Integrating 'Yuan Hai Zi Ping', 'San Ming Tong Hui', 'Di Tian Sui'",
    "version_badge": "**v2 · 13 fixes applied** (accurate jieqi / qi-yun / equation-of-time)",
    "birth_info": "Birth Information",
    "year": "Year",
    "month": "Month",
    "day": "Day",
    "hour": "Hour (24h)",
    "minute": "Minute",
    "gender": "Gender",
    "male": "Male",
    "female": "Female",
    "continent": "Continent",
    "country": "Country / Region",
    "city": "City",
    "coords": "Coordinates",
    "calculate": "🧭 Calculate",
    "ming_shu": "BaZi Report",
    "liu_nian": "Yearly Analysis",
    "fix_details": "Correction Details (True Solar Time / Da Yun / 13 fixes)",
    "language": "Language",
    "chinese": "中文",
    "english": "English",
    "select_continent": "Select Continent",
    "select_country": "Select Country / Region",
    "select_city": "Select City",
    "current_location": "📍 Get Current Location",
    "location_loading": "Getting location...",
    "location_success": "Location obtained!",
    "location_error": "Failed to get location",
}

LANG_ZH = {
    "title": "🧧 八字计算器",
    "subtitle": "融合《渊海子平》《三命通会》《滴天髓》三书体系",
    "version_badge": "**v2 · 已应用 13 项修复**（精确节气 / 起运 / 均时差）",
    "birth_info": "出生信息",
    "year": "年",
    "month": "月",
    "day": "日",
    "hour": "时（24小时制）",
    "minute": "分",
    "gender": "性别",
    "male": "男",
    "female": "女",
    "continent": "大洲",
    "country": "国家/地区",
    "city": "城市",
    "coords": "坐标",
    "calculate": "🧭 排盘",
    "ming_shu": "命书",
    "liu_nian": "流年分析",
    "fix_details": "修正详情（真太阳时 / 大运 / 13 项修复）",
    "language": "语言",
    "chinese": "中文",
    "english": "English",
    "select_continent": "请选择大洲",
    "select_country": "请选择国家/地区",
    "select_city": "请选择城市",
    "current_location": "📍 获取当前位置",
    "location_loading": "正在获取位置...",
    "location_success": "获取位置成功！",
    "location_error": "获取位置失败",
}

def calculate_bazi(year, month, day, hour, minute, gender, continent, country, city, lang):
    """计算八字并返回命书"""
    try:
        lon, lat = get_coords_by_selection(continent, country, city)

        if gender in ["Male", "Female"]:
            gender_cn = "男" if gender == "Male" else "女"
        else:
            gender_cn = gender

        calc = BaziCalculator(
            year=int(year),
            month=int(month),
            day=int(day),
            hour=int(hour),
            minute=int(minute),
            gender=gender_cn,
            birthplace_lon=float(lon),
            birthplace_lat=float(lat)
        )

        ming_shu_lang = "en" if lang == "English" else "zh"
        ming_shu = calc.generate_ming_shu(lang=ming_shu_lang)

        liu_nian_lang = "en" if lang == "English" else "zh"
        liu_nian = calc.analyze_liu_nian(2024, 10, lang=liu_nian_lang)
        if lang == "English":
            liu_nian_text = "【Yearly Analysis 2024-2033】\n"
            for ln in liu_nian:
                liu_nian_text += f"{ln['年份']} {ln['流年']} {ln['十神']:4s} | {ln['断语']}\n"
        else:
            liu_nian_text = "【流年分析 2024-2033】\n"
            for ln in liu_nian:
                liu_nian_text += f"{ln['年份']}年 {ln['流年']} {ln['十神']:4s} | {ln['断语']}\n"

        # 增强：真太阳时 + 大运排盘 + 修复标记
        fix_details = format_all(calc, lang=ming_shu_lang)

        return ming_shu, liu_nian_text, fix_details
    except Exception as e:
        import traceback
        error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
        return error_msg, "", error_msg

def get_countries(continent, lang):
    """根据选择的大洲获取国家列表"""
    if not continent:
        return []
    countries = get_countries_by_continent(continent)
    return countries

def get_cities(continent, country, lang):
    """根据选择的大洲和国家获取城市列表"""
    if not continent or not country:
        return []
    cities = get_cities_by_continent_country(continent, country)
    return cities

def show_coords(continent, country, city, lang):
    """显示城市坐标"""
    lon, lat = get_coords_by_selection(continent, country, city)
    if lang == "English":
        return f"Longitude {lon}°, Latitude {lat}°"
    else:
        return f"经度 {lon}°, 纬度 {lat}°"

def switch_language(lang):
    """切换语言时更新界面文本"""
    if lang == "English":
        return LANG_EN
    else:
        return LANG_ZH

def translate_continent_to_zh(continent):
    """将英文大洲名翻译为中文"""
    for zh_name, en_name in CONTINENTS_EN.items():
        if en_name == continent:
            return zh_name
    return continent

def translate_country_to_zh(country):
    """将英文国家名翻译为中文"""
    for zh_name, en_name in COUNTRIES_EN.items():
        if en_name == country:
            return zh_name
    return country

def translate_city_to_zh(city):
    """将英文城市名翻译为中文"""
    for zh_name, en_name in CITY_NAME_TRANSLATIONS.items():
        if en_name == city:
            return zh_name
    return city

import math

def find_nearest_city(lon, lat):
    """根据经纬度查找最近的城市"""
    min_distance = float('inf')
    nearest_city = None
    nearest_continent = None
    nearest_country = None
    
    for continent, countries in ALL_CITIES.items():
        for country, cities in countries.items():
            for city, coords in cities.items():
                city_lon, city_lat = coords
                # 计算球面距离（简化计算）
                distance = math.sqrt((lon - city_lon)**2 + (lat - city_lat)**2)
                if distance < min_distance:
                    min_distance = distance
                    nearest_city = city
                    nearest_country = country
                    nearest_continent = continent
    
    return nearest_continent, nearest_country, nearest_city

def get_city_from_coords(lon, lat):
    """根据经纬度获取城市信息"""
    continent, country, city = find_nearest_city(lon, lat)
    return {
        "continent": continent,
        "country": country,
        "city": city,
        "lon": lon,
        "lat": lat
    }

with gr.Blocks(title="八字计算器 / Bazi Calculator") as demo:
    current_lang = gr.State("中文")

    with gr.Row():
        lang_dropdown = gr.Dropdown(
            choices=["中文", "English"],
            value="中文",
            label="语言 / Language",
            interactive=True
        )

    # 样式增强：给「修正详情」区块一个浅绿卡片外观 + 版本号徽章
    gr.HTML("""
    <style>
      .fix-card textarea {
        background: #eef7ee !important;
        border-left: 4px solid #4caf50 !important;
        font-family: Consolas, 'Microsoft YaHei', monospace !important;
        font-size: 12.5px !important;
        line-height: 1.55 !important;
      }
      .fix-card label { color: #2e7d32 !important; font-weight: 600 !important; }
      .version-badge span { color: #2e7d32 !important; font-size: 0.85em !important; }
    </style>
    """)

    title_text = gr.Markdown(LANG_ZH["title"])
    version_text = gr.Markdown(LANG_ZH["version_badge"], elem_classes="version-badge")
    subtitle_text = gr.Markdown(LANG_ZH["subtitle"])

    with gr.Row():
        with gr.Column(scale=1, min_width=300):
            birth_info_text = gr.Markdown("### " + LANG_ZH["birth_info"])

            year = gr.Number(label=LANG_ZH["year"], value=1990, precision=0)
            month = gr.Number(label=LANG_ZH["month"], value=5, precision=0)
            day = gr.Number(label=LANG_ZH["day"], value=15, precision=0)
            hour = gr.Number(label=LANG_ZH["hour"], value=12, precision=0)
            minute = gr.Number(label=LANG_ZH["minute"], value=0, precision=0)

            gender = gr.Radio(
                [LANG_ZH["male"], LANG_ZH["female"]],
                label=LANG_ZH["gender"],
                value=LANG_ZH["male"]
            )

            continent = gr.Dropdown(
                choices=get_continents(),
                value="中国",
                label=LANG_ZH["continent"],
                interactive=True
            )

            country = gr.Dropdown(
                choices=get_countries_by_continent("中国"),
                value="华北",
                label=LANG_ZH["country"],
                interactive=True
            )

            city = gr.Dropdown(
                choices=get_china_region_cities("华北"),
                value="北京",
                label=LANG_ZH["city"],
                interactive=True
            )

            coords_text = gr.Markdown(f"当前城市坐标：<code>{LANG_ZH['coords']}</code>")

            btn = gr.Button(LANG_ZH["calculate"], variant="primary", size="lg")

        with gr.Column(scale=2):
            ming_shu_label = gr.Markdown("### " + LANG_ZH["ming_shu"])
            output_ming = gr.Textbox(lines=38, label="", interactive=False, show_label=False)

            liu_nian_label = gr.Markdown("### " + LANG_ZH["liu_nian"])
            output_liu = gr.Textbox(lines=12, label="", interactive=False, show_label=False)

            fix_label = gr.Markdown("### " + LANG_ZH["fix_details"])
            output_fix = gr.Textbox(
                lines=30, label="", interactive=False, show_label=False,
                elem_classes="fix-card"
            )

    def update_countries(continent, lang):
        lang_code = 'en' if lang == "English" else 'zh'
        continent_zh = translate_continent_to_zh(continent) if lang_code == 'en' else continent
        countries = get_countries_by_continent(continent_zh, lang_code)
        return gr.update(choices=countries, value=countries[0] if countries else None)

    def update_cities_lang(continent, country, lang):
        if not continent or not country:
            return gr.update(choices=[])
        lang_code = 'en' if lang == "English" else 'zh'
        continent_zh = translate_continent_to_zh(continent) if lang_code == 'en' else continent
        country_zh = translate_country_to_zh(country) if lang_code == 'en' else country
        cities = get_cities_by_continent_country(continent_zh, country_zh, lang_code)
        return gr.update(choices=cities, value=cities[0] if cities else None)

    def update_coords(continent, country, city, lang):
        continent_zh = translate_continent_to_zh(continent)
        country_zh = translate_country_to_zh(country)
        city_zh = translate_city_to_zh(city)
        lon, lat = get_coords_by_selection(continent_zh, country_zh, city_zh)
        if lang == "English":
            return f"Coordinates: <code>{lon}°, {lat}°</code>"
        else:
            return f"当前城市坐标：<code>经度 {lon}°, 纬度 {lat}°</code>"

    continent.change(
        fn=update_countries,
        inputs=[continent, lang_dropdown],
        outputs=[country]
    )

    country.change(
        fn=update_cities_lang,
        inputs=[continent, country, lang_dropdown],
        outputs=[city]
    )

    city.change(
        fn=update_coords,
        inputs=[continent, country, city, lang_dropdown],
        outputs=[coords_text]
    )

    def on_lang_change(lang, current_continent, current_country, current_city):
        current_lang.value = lang
        lang_code = 'en' if lang == "English" else 'zh'

        continents = get_continents(lang_code)
        current_continent_zh = translate_continent_to_zh(current_continent) if lang_code == 'en' else current_continent
        countries = get_countries_by_continent(current_continent_zh, lang_code)
        current_country_zh = translate_country_to_zh(current_country) if lang_code == 'en' else current_country
        cities = get_cities_by_continent_country(current_continent_zh, current_country_zh, lang_code)

        if lang == "English":
            continent_en = CONTINENTS_EN.get(current_continent_zh, current_continent)
            country_en = COUNTRIES_EN.get(current_country_zh, current_country)
            city_en = CITY_NAME_TRANSLATIONS.get(current_city, current_city)
            return [
                gr.update(value="### " + LANG_EN["birth_info"]),
                gr.update(label=LANG_EN["year"]),
                gr.update(label=LANG_EN["month"]),
                gr.update(label=LANG_EN["day"]),
                gr.update(label=LANG_EN["hour"]),
                gr.update(label=LANG_EN["minute"]),
                gr.update(choices=[LANG_EN["male"], LANG_EN["female"]], label=LANG_EN["gender"], value=LANG_EN["male"]),
                gr.update(label=LANG_EN["continent"], choices=continents, value=continent_en),
                gr.update(label=LANG_EN["country"], choices=countries, value=country_en),
                gr.update(label=LANG_EN["city"], choices=cities, value=city_en),
                gr.update(value=f"Coordinates: <code>{LANG_EN['coords']}</code>"),
                gr.update(value=LANG_EN["calculate"]),
                gr.update(value="### " + LANG_EN["ming_shu"]),
                gr.update(value="### " + LANG_EN["liu_nian"]),
                gr.update(value="### " + LANG_EN["fix_details"]),
                gr.update(value=LANG_EN["title"]),
                gr.update(value=LANG_EN["version_badge"]),
                gr.update(value=LANG_EN["subtitle"])
            ]
        else:
            return [
                gr.update(value="### " + LANG_ZH["birth_info"]),
                gr.update(label=LANG_ZH["year"]),
                gr.update(label=LANG_ZH["month"]),
                gr.update(label=LANG_ZH["day"]),
                gr.update(label=LANG_ZH["hour"]),
                gr.update(label=LANG_ZH["minute"]),
                gr.update(choices=[LANG_ZH["male"], LANG_ZH["female"]], label=LANG_ZH["gender"], value=LANG_ZH["male"]),
                gr.update(label=LANG_ZH["continent"], choices=continents, value=current_continent_zh),
                gr.update(label=LANG_ZH["country"], choices=countries, value=current_country_zh),
                gr.update(label=LANG_ZH["city"], choices=cities, value=current_city),
                gr.update(value=f"当前城市坐标：<code>{LANG_ZH['coords']}</code>"),
                gr.update(value=LANG_ZH["calculate"]),
                gr.update(value="### " + LANG_ZH["ming_shu"]),
                gr.update(value="### " + LANG_ZH["liu_nian"]),
                gr.update(value="### " + LANG_ZH["fix_details"]),
                gr.update(value=LANG_ZH["title"]),
                gr.update(value=LANG_ZH["version_badge"]),
                gr.update(value=LANG_ZH["subtitle"])
            ]

    lang_dropdown.change(
        fn=on_lang_change,
        inputs=[lang_dropdown, continent, country, city],
        outputs=[
            birth_info_text,
            year, month, day, hour, minute,
            gender,
            continent, country, city,
            coords_text,
            btn,
            ming_shu_label,
            liu_nian_label,
            fix_label,
            title_text,
            version_text,
            subtitle_text
        ]
    )

    btn.click(
        fn=calculate_bazi,
        inputs=[year, month, day, hour, minute, gender, continent, country, city, lang_dropdown],
        outputs=[output_ming, output_liu, output_fix]
    )

if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 7862
    demo.launch(server_port=port, share=False, theme=gr.themes.Soft(), max_threads=10)
