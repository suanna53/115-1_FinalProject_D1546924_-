import time
from datetime import datetime

import paho.mqtt.client as mqtt

from analysis import is_alarm, parse_payload, summarize
from storage import append_csv, save_json

STUDENT_ID = "D1546924"
BROKER = "mqtt.clearsky.idv.tw"
PORT = 1883
MQTT_USER = "aita"
MQTT_PASS = "AITAb109"
TOPIC = f"{STUDENT_ID}/aita/esp32/dht11"

CSV_FILE = "data.csv"
SUMMARY_FILE = "summary.json"


def ask_number(prompt, low, high, default, cast=float):
    while True:
        raw = input(f"{prompt} ({low}~{high}，Enter 預設 {default}): ").strip()
        if raw == "":
            return default
        try:
            value = cast(raw)
        except ValueError:
            print("請輸入數字")
            continue
        if low <= value <= high:
            return value
        print(f"請輸入 {low}~{high} 之間的數字")


def connect_with_retry(client, attempt=1, max_attempts=5, delay=1):
    try:
        client.connect(BROKER, PORT, keepalive=60)
        return True
    except OSError as e:
        if attempt >= max_attempts:
            print(f"連線失敗，已放棄: {e}")
            return False
        print(f"第 {attempt} 次連線失敗 ({e})，{delay} 秒後重試")
        time.sleep(delay)
        return connect_with_retry(client, attempt + 1, max_attempts, delay * 2)


def on_connect(client, state, flags, reason_code, properties=None):
    """連線結果回呼：成功就訂閱 topic。"""
    if reason_code.is_failure:
        print("MQTT 登入失敗:", reason_code)
        return
    print("MQTT 已連線！訂閱:", TOPIC)
    client.subscribe(TOPIC, qos=0)


def on_message(client, state, msg):
    """收到資料回呼：解析、記錄、判斷警報，收滿筆數就結束。"""
    try:
        record = parse_payload(msg.payload)
        if record is None:
            return

        record["time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        state["history"].append(record)
        append_csv(CSV_FILE, record)

        n = len(state["history"])
        flag = "  <== 濕度過高！" if is_alarm(record["hum"], state["threshold"]) else ""
        print(f"[{n}/{state['target']}] 溫度 {record['temp']:.1f} °C, "
              f"濕度 {record['hum']:.1f} %{flag}")

        if n >= state["target"]:
            client.disconnect()
    except Exception as e:  # 外部資料一律防護，不讓程式崩潰
        print("處理訊息時發生錯誤:", e)


def show_summary(history):
    """印出統計結果並存成 JSON。"""
    result = summarize(history)
    if result["count"] == 0:
        print("沒有收到任何資料")
        return
    print("\n===== 統計結果 =====")
    print(f"筆數: {result['count']}")
    print(f"平均溫度: {result['avg_temp']:.2f} °C")
    print(f"平均濕度: {result['avg_hum']:.2f} %")
    print(f"濕度範圍: {result['min_hum']:.1f} ~ {result['max_hum']:.1f} %")
    save_json(SUMMARY_FILE, result)


def main():
    print("=== ESP32 溫濕度監控（電腦端）===")
    threshold = ask_number("濕度警報門檻 (%)", 0, 100, 70)
    target = ask_number("要收幾筆資料後統計", 1, 1000, 10, cast=int)

    state = {"history": [], "threshold": threshold, "target": target}

    # client_id 不能與 ESP32 相同，否則會互相踢線
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=STUDENT_ID + "_pc", userdata=state)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect
    client.on_message = on_message

    if not connect_with_retry(client):
        return

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n使用者中斷")
        client.disconnect()

    show_summary(state["history"])


if __name__ == "__main__":
    main()