#!/usr/bin/env python3
"""
每日天气推送脚本
从 Open-Meteo 获取天气数据，通过 PushPlus 推送到微信

使用方式:
  python weather_push.py              # 控制台输出
  python weather_push.py --push       # 推送到微信（需先配置 PUSHPLUS_TOKEN）
  python weather_push.py --city 上海   # 查询指定城市
"""

import json
import sys
import os
from datetime import datetime
import requests

# ============================================================
# 配置区 —— 改这里就行
# ============================================================

# 默认城市坐标（北京）
# 去 https://www.openstreetmap.org 搜索你的城市，URL 里就有经纬度
DEFAULT_LAT = 39.9042
DEFAULT_LON = 116.4074

# PushPlus Token —— 微信推送用的
# 1. 打开 https://www.pushplus.plus/ 用微信扫码登录
# 2. 点左侧"一对一推送"，复制你的 token
# 3. 把 token 粘到这里
PUSHPLUS_TOKEN = "d038d83608834e0b9a4c227a61f018c1"

# 其他城市坐标速查
CITY_COORDS = {
    "北京": (39.9042, 116.4074),
    "上海": (31.2304, 121.4737),
    "广州": (23.1291, 113.2644),
    "深圳": (22.5431, 114.0579),
    "杭州": (30.2741, 120.1551),
    "成都": (30.5728, 104.0668),
    "武汉": (30.5928, 114.3055),
    "南京": (32.0603, 118.7969),
    "西安": (34.3416, 108.9398),
    "重庆": (29.4316, 106.9123),
}

# ============================================================
# WMO 天气码 → 文字 + 图标
# ============================================================

WMO_MAP = {
    0: ("晴天", "☀️"),
    1: ("少云", "🌤️"),
    2: ("多云", "⛅"),
    3: ("阴天", "☁️"),
    45: ("雾", "🌫️"),
    48: ("霜雾", "🌫️"),
    51: ("小毛毛雨", "🌦️"),
    53: ("毛毛雨", "🌦️"),
    55: ("大毛毛雨", "🌧️"),
    61: ("小雨", "🌧️"),
    63: ("中雨", "🌧️"),
    65: ("大雨", "🌧️"),
    71: ("小雪", "🌨️"),
    73: ("中雪", "🌨️"),
    75: ("大雪", "❄️"),
    77: ("雪粒", "🌨️"),
    80: ("阵雨", "🌦️"),
    81: ("中阵雨", "🌧️"),
    82: ("大阵雨", "🌧️"),
    85: ("小阵雪", "🌨️"),
    86: ("大阵雪", "❄️"),
    95: ("雷阵雨", "⛈️"),
    96: ("冰雹雷暴", "⛈️"),
    99: ("强雷暴", "⛈️"),
}


def get_weather(lat, lon):
    """从 Open-Meteo 拉天气数据"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "weather_code,wind_speed_10m"
        ),
        "daily": (
            "temperature_2m_max,temperature_2m_min,weather_code,"
            "precipitation_probability_max"
        ),
        "timezone": "Asia/Shanghai",
        "forecast_days": 2,
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json()



WEATHER = {
    0:  "晴天",
    1:  "少云",
    2:  "多云",
    3:  "阴天",
    45: "雾",
    48: "霜雾",
    51: "小毛毛雨",
    53: "毛毛雨",
    55: "大毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    77: "雪粒",
    80: "阵雨",
    81: "中阵雨",
    82: "大阵雨",
    85: "小阵雪",
    86: "大阵雪",
    95: "雷阵雨",
    96: "冰雹雷暴",
    99: "强雷暴",
}


def format_message(data, city_name):
    current = data["current"]
    daily = data["daily"]

    # today
    wmo_today = daily["weather_code"][0]
    desc_today = WEATHER.get(wmo_today, f"\u672a\u77e5({wmo_today})")

    # tomorrow
    wmo_tomorrow = daily["weather_code"][1]
    desc_tomorrow = WEATHER.get(wmo_tomorrow, f"\u672a\u77e5({wmo_tomorrow})")
    t_min = daily["temperature_2m_min"][1]
    t_max = daily["temperature_2m_max"][1]
    rain = daily["precipitation_probability_max"][1]

    temp = current["temperature_2m"]
    humidity = current["relative_humidity_2m"]

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    return "\n".join([
        f"{city_name} \u5929\u6c14  |  {now}",
        "",
        f"  \u5f53\u524d: {temp}\u00b0C, {desc_today}",
        f"  \u6e7f\u5ea6: {humidity}%",
        "",
        f"  \u660e\u5929: {desc_tomorrow}",
        f"  \u6c14\u6e29: {t_min}\u00b0C ~ {t_max}\u00b0C",
        f"  \u964d\u96e8\u6982\u7387: {rain}%",
        "",
        "  \u81ea\u52a8\u63a8\u9001",
    ])
def push_to_wechat(message):
    """通过 PushPlus 推送到微信"""
    token = os.environ.get("PUSHPLUS_TOKEN", PUSHPLUS_TOKEN)
    if not token:
        print("⚠️ 未配置 PUSHPLUS_TOKEN，跳过微信推送")
        return False

    url = "https://www.pushplus.plus/send"
    payload = {
        "token": token,
        "title": "明天天气",
        "content": message,
        "template": "txt",
    }
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()
    result = resp.json()
    if result.get("code") == 200:
        print("✅ 已推送到微信")
        return True
    else:
        print(f"❌ 推送失败: {result}")
        return False


def main():
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    # 解析命令行参数
    args = sys.argv[1:]
    city_name = "上海"
    lat, lon = DEFAULT_LAT, DEFAULT_LON
    do_push = False

    i = 0
    while i < len(args):
        if args[i] == "--push":
            do_push = True
        elif args[i] == "--city" and i + 1 < len(args):
            city_name = args[i + 1]
            if city_name in CITY_COORDS:
                lat, lon = CITY_COORDS[city_name]
            else:
                print(f"⚠️ 城市 '{city_name}' 不在速查表里，使用默认坐标")
            i += 1
        i += 1

    try:
        print(f"📡 正在获取 {city_name} 天气...")
        data = get_weather(lat, lon)
        message = format_message(data, city_name)

        print("\n" + "=" * 36)
        print(message)
        print("=" * 36)

        if do_push:
            push_to_wechat(message)
        elif PUSHPLUS_TOKEN or os.environ.get("PUSHPLUS_TOKEN"):
            push_to_wechat(message)

    except requests.exceptions.RequestException as e:
        print(f"❌ 网络错误: {e}")
        sys.exit(1)
    except (KeyError, IndexError, ValueError) as e:
        print(f"❌ 数据解析错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
