import json
import signal
import sys
import time
import paho.mqtt.client as mqtt

BROKER_HOST = "broker.emqx.io"
BROKER_PORT = 1883
TOPIC = "fcu/ai/sensors/#"

stop_flag = False


def handle_sigint(signum, frame):
    global stop_flag
    stop_flag = True


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"[MQTT] 已連線至 {BROKER_HOST}:{BROKER_PORT}，訂閱 {TOPIC}")
        client.subscribe(TOPIC, qos=1)
    else:
        print(f"[MQTT] 連線失敗,reason_code={reason_code}")


def on_message(client, userdata, msg):
    raw_text = msg.payload.decode("utf-8", errors="replace")
    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError:
        print(f"[WARN] 非 JSON 訊息（{msg.topic}):{raw_text}")
        return

    print(f"[RECV] {msg.topic} -> {payload}")

    # 依你的 storage.py / analysis.py 實際函式名稱調整：
    # 例如：
    # from src import storage, analysis
    # storage.append_record(payload)
    # summary = analysis.summarize([payload])
    # print(f"[SUMMARY] {summary}")


def main():
    signal.signal(signal.SIGINT, handle_sigint)

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"fcu_sub_{int(time.time())}",
    )
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()

    try:
        while not stop_flag:
            time.sleep(0.5)
    finally:
        print("[MQTT] 正在關閉連線...")
        client.loop_stop()
        client.disconnect()
        print("[DONE] 已安全結束")


if __name__ == "__main__":
    main()
