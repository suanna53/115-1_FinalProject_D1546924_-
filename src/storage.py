import csv
import json
import os

CSV_HEADER = ["time", "sid", "temp", "hum"]


def append_csv(path, record):
    try:
        new_file = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
            if new_file:
                writer.writeheader()
            writer.writerow({k: record.get(k) for k in CSV_HEADER})
        return True
    except OSError as e:
        print(f"寫入 CSV 失敗: {e}")
        return False


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except (OSError, TypeError) as e:
        print(f"寫入 JSON 失敗: {e}")
        return False


if __name__ == "__main__":
    append_csv("test.csv", {"time": "now", "sid": "D1546924", "temp": 26, "hum": 50})
    save_json("test.json", {"ok": True})
    print("測試完成，請查看 test.csv 與 test.json")