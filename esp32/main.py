"""ESP32 端程式：讀取 DHT11 溫濕度，濕度過高時蜂鳴器警報，並以 MQTT 發布資料。"""
import network
import time
import json
import dht
from machine import Pin, PWM
from umqtt.simple import MQTTClient

import wifi_config as cfg  

TOPIC = f"{cfg.STUDENT_ID}/aita/esp32/dht11".encode()

DHT_PIN = 4       
BUZZER_PIN = 25    
HUM_ALARM = 70     
INTERVAL = 5       

dht_sensor = dht.DHT11(Pin(DHT_PIN))
buzzer = PWM(Pin(BUZZER_PIN))
buzzer.duty(0)

wlan = network.WLAN(network.STA_IF)


def beep(freq, sec):
    """讓蜂鳴器以指定頻率發聲一段時間。"""
    buzzer.freq(freq)
    buzzer.duty(512)
    time.sleep(sec)
    buzzer.duty(0)


def alarm():
    """濕度過高的警報聲：高低音交替，約 2 秒。"""
    for _ in range(4):
        beep(2000, 0.15)
        time.sleep(0.1)
        beep(1200, 0.15)
        time.sleep(0.1)


def connect_wifi(timeout=20):
    """連上 Wi-Fi，逾時回傳 False。"""
    wlan.active(True)
    if wlan.isconnected():
        return True
    wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASS)
    start = time.time()
    while not wlan.isconnected():
        if time.time() - start > timeout:
            print("Wi-Fi 連線逾時，請檢查帳號密碼")
            return False
        time.sleep(0.5)
    print("Wi-Fi 已連線:", wlan.ifconfig())
    return True


def connect_mqtt():
    """連上 MQTT broker 並回傳 client。"""
    c = MQTTClient(
        client_id=cfg.STUDENT_ID,
        server=cfg.BROKER,
        port=cfg.PORT,
        user=cfg.MQTT_USER,
        password=cfg.MQTT_PASS,
        keepalive=60,
    )
    c.connect()
    print("MQTT 已連線！")
    return c


def main():
    client = None
    while client is None:
        try:
            if connect_wifi():
                client = connect_mqtt()
            else:
                time.sleep(3)
        except Exception as e:
            print("連線失敗，3 秒後重試:", e)
            time.sleep(3)

    beep(1500, 0.15)  

    while True:
        try:
            dht_sensor.measure()
            temp_val = dht_sensor.temperature()
            hum_val = dht_sensor.humidity()
        except OSError as e:
            print("DHT 讀取失敗:", e)
            time.sleep(INTERVAL)
            continue
        try:
            msg = json.dumps({"sid": cfg.STUDENT_ID, "temp": temp_val, "hum": hum_val})
            client.publish(TOPIC, msg)
            print("已發送:", msg)
        except OSError as e:
            print("MQTT 異常，重連中:", e)
            try:
                connect_wifi()
                client = connect_mqtt()
            except Exception as e2:
                print("重連失敗:", e2)
        if hum_val >= HUM_ALARM:
            print("警報！濕度已達", hum_val, "%")
            alarm()

        time.sleep(INTERVAL)


main()