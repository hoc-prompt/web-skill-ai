"""Cập nhật ngày tạo, ngày cập nhật, giấy phép, mô tả gốc cho từng mục GitHub trong data.json
bằng GitHub API. Chạy:  python update_dates.py
Nếu bị báo 403 (hết lượt gọi), chờ đến giờ được báo rồi chạy lại, hoặc đặt biến môi trường
GITHUB_TOKEN (token chỉ-đọc, chỉ cho kho công khai) trong phiên terminal. Đừng ghi token vào code."""
import json, os, re, sys, urllib.request, urllib.error
from datetime import datetime, timezone

PATH = "data.json"

def fetch(owner_repo):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{owner_repo}",
        headers={"User-Agent": "web-skill-ai", "Accept": "application/vnd.github+json"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def main():
    with open(PATH, encoding="utf-8") as f:
        data = json.load(f)
    ok = fail = 0
    for item in data["items"]:
        if item.get("source_type") == "docs":
            continue  # trang tài liệu không có ngày qua API
        m = re.match(r"https://github\.com/([^/]+/[^/]+)", item["url"])
        if not m:
            print("Bỏ qua (không phải link GitHub):", item["name"])
            continue
        try:
            d = fetch(m.group(1))
        except urllib.error.HTTPError as e:
            fail += 1
            msg = f"Lỗi {e.code} với {item['name']}"
            reset = e.headers.get("X-RateLimit-Reset")
            if e.code in (403, 429) and reset:
                when = datetime.fromtimestamp(int(reset)).strftime("%H:%M %d/%m/%Y")
                msg += f" (hết lượt gọi, thử lại sau {when})"
            print(msg)
            continue
        except Exception as e:
            fail += 1
            print("Lỗi:", item["name"], e)
            continue
        item["released_at"] = d.get("created_at")
        item["updated_at"] = d.get("pushed_at")
        item["description_en"] = d.get("description")
        item["license"] = (d.get("license") or {}).get("spdx_id")
        ok += 1
        print("OK:", item["name"])
    if ok == 0:
        print("Không cập nhật được mục nào, data.json giữ nguyên. Hãy thử lại sau.")
        return 1
    data["site_updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Đã ghi {PATH}: {ok} mục thành công, {fail} mục lỗi.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
