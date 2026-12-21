# 115-1 期末專題：ESP32 溫濕度監控與警報系統

- 學號：D1546924
- 姓名：蘇亮慈
- GitHub Repo：(https://github.com/suanna53/115-1_FinalProject_D1546924_-.git)

## 專題動機

濕度對日常生活的影響很大。衣櫃、書本、電子設備放在濕度長時間偏高的環境，容易發霉、受潮或損壞，但人往往沒有察覺，等到發現時已經來不及處理。
一般的溫濕度計只能到現場才看得到數字，也不會主動提醒。因此我想做一個**會自己量測、超標時會主動警報、人不在場也能遠端查看**的系統。

## 問題與目標

**想解決的問題**

1. 要走到現場才看得到溫濕度。
2. 濕度過高時沒有主動提醒。
3. 數據沒有被記錄，看不出一天或一週的變化趨勢。

**專題目標**

1. 使用 ESP32 搭配 DHT11，自動且定時量測溫度與濕度。
2. 濕度達到 70% 以上時，蜂鳴器立即發出警報聲。
3. 透過 MQTT 將資料送到雲端 broker，在 Node-RED Dashboard 即時顯示儀表與歷史圖表。
4. 電腦端程式自動記錄資料並計算統計，方便回頭檢視。

## 使用情境

把裝置放在容易受潮的地方，例如衣櫃、書房、儲藏室或教室：

- **現場**：濕度超過門檻，蜂鳴器響起，提醒附近的人處理（開除濕機、開窗等）。
- **遠端**：用電腦或手機開啟 Node-RED Dashboard，隨時查看目前溫濕度與歷史變化。
- **事後**：從 `data.csv` 與 `summary.json` 查看平均值與最高、最低濕度，了解環境狀況。

## 系統特色

- **主動警報**：不是被動顯示數字，濕度超標會用聲音提醒。
- **即時遠端監看**：資料經 MQTT 發布，多個裝置（電腦程式、Node-RED）可同時訂閱。
- **資料可追溯**：每筆資料寫入 CSV，並產生統計 JSON。
- **低成本、易擴充**：只用 ESP32、DHT11 與蜂鳴器，之後要加感測器或其他致動器都很容易。

## 1. 專題簡介

使用 ESP32 讀取 DHT11 溫濕度感測器，每 5 秒透過 MQTT 發布資料。當濕度達到 70% 以上時，板子上的蜂鳴器會發出警報聲。

電腦端 Python 程式訂閱同一個 Topic，將資料記錄成 CSV、計算統計並輸出 JSON；Node-RED 也訂閱同一個 Topic，在 Dashboard 顯示溫度與濕度的儀表和圖表。

```
┌────────────────┐  publish   ┌──────────────┐  subscribe  ┌────────────────────┐
│ ESP32          │ ─────────▶ │ MQTT Broker  │ ──────────▶ │ 電腦端 Python      │
│ DHT11 + 蜂鳴器 │            │              │             │ (CSV / JSON 統計)  │
└────────────────┘            └──────┬───────┘             └────────────────────┘
                                     │ subscribe
                                     ▼
                              ┌──────────────┐
                              │ Node-RED     │
                              │ Dashboard    │
                              └──────────────┘
## 2. 專案結構
115-1_FinalProject_D1546924_姓名/
├── README.md
├── slides/
│   └── final_project.pdf
├── video/
│   └── demo.mp4
├── src/                      # 電腦端 Python 程式
│   ├── main.py               # 主程式：CLI、MQTT 訂閱、遞迴重試連線
│   ├── analysis.py           # 解析資料、警報判斷、統計
│   ├── storage.py            # 寫入 CSV / JSON
│   ├── pyproject.toml
│   └── uv.lock
├── esp32/                    # 板子端 MicroPython 程式
│   ├── main.py
│   └── wifi_config.example.py
├── node-red/
│   └── flow.json             # Node-RED 匯出的 flow
└── docs/
    ├── exploded_view.png     # 裝置爆炸圖
    ├── architecture.png      # 系統與網路架構圖
    └── topics.md             # MQTT Topic 規劃表
## 3. 硬體與接線

| 元件 | 腳位 | 說明 |
|---|---|---|
| ESP32-WROOM-32E | － | MicroPython v1.29.0 |
| DHT11 溫濕度感測器 | DATA → GPIO4，VCC → 3.3V，GND → GND | 感測輸入 |
| 無源蜂鳴器 MH-FMD | S → GPIO25，另兩腳接 3.3V 與 GND | 致動輸出，PWM 發聲 |

## 4. MQTT 設計

| 項目 | 內容 |
|---|---|
| Broker | `mqtt.clearsky.idv.tw`，Port `1883` |
| Topic | `D1546924/aita/esp32/dht11` |
| ESP32 | 發布（publish） |
| 電腦端 Python、Node-RED | 訂閱（subscribe） |
| QoS | 0 |
| 發送頻率 | 每 5 秒一筆 |

Payload 範例（JSON）：

```json
{"sid": "D1546924", "temp": 26, "hum": 50}
```

**QoS 說明：** 選用 QoS 0（最多送達一次）。感測資料每 5 秒更新一筆，偶爾漏掉一筆不影響趨勢，且 QoS 0 的負擔最小。更完整的規劃表見 `docs/topics.md`。

## 5. 如何重現

### 5.1 電腦端 Python（使用 uv）

先安裝 [uv](https://docs.astral.sh/uv/)，再在專案的 `src/` 資料夾執行：

```bash
cd src
uv sync          # 依 pyproject.toml / uv.lock 建立虛擬環境並安裝套件
uv run main.py   # 啟動電腦端程式
執行後依提示輸入：
```
1. 濕度警報門檻（0～100，Enter 預設 70）
2. 要收幾筆資料後統計（Enter 預設 10）

收滿筆數（或按 Ctrl + C）後，會顯示統計並產生：

- `data.csv`：每一筆收到的資料
- `summary.json`：筆數、平均溫度、平均濕度、濕度最大與最小值

> 請先讓 ESP32 開始發送資料，再啟動電腦端程式。

### 5.2 ESP32（MicroPython）

1. 用 Thonny 將 MicroPython 韌體燒錄到 ESP32。
2. 複製 `esp32/wifi_config.example.py`，改名為 `wifi_config.py`，填入自己的 Wi-Fi 與 MQTT 帳密（此檔已列入 `.gitignore`，不會上傳）。
3. 將 `esp32/main.py` 與 `wifi_config.py` 存到 MicroPython device。
4. 重新開機，序列埠出現 `MQTT 已連線！` 與 `已發送: {...}` 即表示成功。

### 5.3 Node-RED

1. 啟動 Node-RED，開啟編輯畫面。
2. 右上角選單 → **Import** → 選擇 `node-red/flow.json` → Import。
3. 雙擊 MQTT in 節點，確認 Broker 為 `mqtt.clearsky.idv.tw:1883`、Topic 為 `D1546924/aita/esp32/dht11`，必要時填入帳密。
4. 按 **Deploy**，開啟 `http://localhost:1880/ui` 查看 Dashboard。

Dashboard 內容：溫度儀表（gauge）、濕度儀表（gauge）、溫度與濕度的歷史圖表（chart）。

## 6. 對應評分項目

| 項目 | 本專題的實作位置 |
|---|---|
| GitHub 版本控制 | 多次有意義的 commit，附 `.gitignore` |
| uv 虛擬環境 | `src/pyproject.toml`、`src/uv.lock`，重現步驟見 5.1 |
| 基本輸入輸出 | `main.py` 的 `ask_number()`：`input()` 驗證輸入，`print()` 以 f-string 輸出，溫濕度用 `:.1f` 控制精度 |
| 流程控制 | `analysis.is_alarm()` 門檻判斷；`summarize()` 以迴圈處理批次資料 |
| 資料容器 | 一筆讀數用 dict 儲存，歷史資料用 list 儲存 |
| 自訂函式（≥3） | `parse_payload`、`is_alarm`、`summarize`、`append_csv`、`save_json`、`ask_number` 等，皆有參數、回傳值與 docstring |
| 遞迴 | `main.connect_with_retry()`，見 6.1 |
| 模組與套件 | `main.py`、`analysis.py`、`storage.py`，皆使用 `if __name__ == "__main__":` |
| 檔案與例外處理 | `with open` 寫入 CSV / JSON；解析資料、寫檔、MQTT 連線與訊息處理皆有 `try/except` |
| ESP32 感測 + 致動 | DHT11 感測輸入、蜂鳴器致動輸出 |
| MQTT 發布 + 訂閱 | ESP32 發布；電腦端與 Node-RED 訂閱；Topic 與 QoS 見第 4 節 |
| Node-RED | `node-red/flow.json`，Dashboard 有 gauge 與 chart |

### 6.1 為什麼連線重試適合用遞迴

連線失敗後要「等一段時間再試一次，而且每次等得更久」（retry backoff）。每一次重試都是同樣的問題，只是參數變了：嘗試次數加 1、等待秒數加倍。所以可以寫成「函式失敗時，用新的參數呼叫自己」。

- **終止條件明確：** 連線成功就結束；嘗試次數達到上限（預設 5 次）就放棄，不會無限重試。
- **參數記錄狀態：** `attempt` 與 `delay` 直接當作參數往下傳，不需要額外的全域變數。
- 等待時間依序為 1、2、4、8 秒，避免在網路不穩時一直打擾 broker。

## 7. 使用的套件與工具

- ESP32：MicroPython v1.29.0、`umqtt.simple`、`dht`、`machine.PWM`
- 電腦端：Python 3.10 以上、`paho-mqtt`（以 uv 管理）
- Node-RED 與 `node-red-dashboard`
- MQTT Explorer（除錯用）

## 8. 已知限制

- DHT11 的濕度精度約 ±5%，警報觸發點會有些許誤差。
- ESP32 僅支援 2.4GHz Wi-Fi。
- QoS 0 不保證每一筆都送達，因此統計筆數可能比 ESP32 實際發送的少。

## 9. 安全性說明

Wi-Fi 與 MQTT 的帳號密碼不會放進 repo：實際設定寫在 `esp32/wifi_config.py`（已加入 `.gitignore`），repo 內只提供填入假資料的 `wifi_config.example.py` 供參考。