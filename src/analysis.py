import json


def parse_payload(raw):
    try:
        data = json.loads(raw.decode("utf-8"))
        return {
            "sid": str(data["sid"]),
            "temp": float(data["temp"]),
            "hum": float(data["hum"]),
        }
    except (ValueError, KeyError, TypeError) as e:
        print(f"資料格式錯誤，已略過: {e}")
        return None


def is_alarm(hum, threshold):
    return hum >= threshold


def summarize(history):
    if not history:
        return {"count": 0}

    temp_sum = hum_sum = 0.0
    max_hum = min_hum = history[0]["hum"]
    for rec in history:
        temp_sum += rec["temp"]
        hum_sum += rec["hum"]
        max_hum = max(max_hum, rec["hum"])
        min_hum = min(min_hum, rec["hum"])

    n = len(history)
    return {
        "count": n,
        "avg_temp": temp_sum / n,
        "avg_hum": hum_sum / n,
        "max_hum": max_hum,
        "min_hum": min_hum,
    }


if __name__ == "__main__":
    # 簡單自我測試
    print(parse_payload(b'{"sid": "D1546924", "temp": 26, "hum": 50}'))
    print(is_alarm(72, 70))
    print(summarize([{"temp": 25, "hum": 50}, {"temp": 27, "hum": 60}]))