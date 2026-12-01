"""
飞机状态消息 UTC 日期时间多源优先级 (需求 S012) 端到端测试

用法 (后端已启动):
    cd backend
    ./venv/Scripts/python.exe tests/test_aircraft_status_utc.py

覆盖场景 (对齐 X-TC-AHMU-飞机状态消息-S012 / OHMS-ER-AHMU-2474~2476):
    S1. FMS 三路 + IMA 同时发送 → 广播 UTC 采用 FMS 左源
    S2. FMS 左源失效 → 采用 FMS 中源 (优先级内部选择)
    S3. FMS 三路均失效 → 采用 IMA (验证点 2)
    S4. FMS + IMA 全部失效 → 回退系统 UTC (兜底)
    S5. FMS 停止发送超过 TTL → 超时失效自动切 IMA
"""
import json
import time
import urllib.request
import urllib.error
from typing import Optional

BASE = "http://127.0.0.1:8443/api/v1"


def call(method: str, path: str, body: Optional[dict] = None) -> dict:
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode("utf-8"))


def assert_cond(cond: bool, msg: str) -> bool:
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {msg}")
    return cond


def inject_utc(source, date, time_, valid=True):
    call("POST", "/aircraft-status/utc",
         {"source": source, "date": date, "time": time_, "valid": valid})
    time.sleep(1.1)  # 等待下一个 1Hz 周期


def get_msg():
    return call("GET", "/aircraft-status")


def main():
    results = []
    print("=" * 60)
    print("飞机状态消息 UTC 日期时间多源优先级 (S012) 测试")
    print("=" * 60)

    # S1. FMS 三路 + IMA 同时发送 → 采用 FMS 左源
    print("\n[S1] FMS 三路 + IMA 同时发送 → 采用 FMS 左源")
    inject_utc("fms_left", "2026-12-01", "06:00:00", True)
    inject_utc("fms_center", "2026-12-01", "06:00:01", True)
    inject_utc("fms_right", "2026-12-01", "06:00:02", True)
    inject_utc("ima", "2026-12-01", "05:59:59", True)
    d = get_msg()
    m = d["message"]
    ok = m["utc_source"] == "fms_left" and m["utc_time"] == "06:00:00" and m["utc_date"] == "2026-12-01"
    results.append(assert_cond(ok, f"UTC 采用 FMS 左源: source={m['utc_source']} {m['utc_date']} {m['utc_time']}"))

    # S2. FMS 左源失效 → 采用中源
    print("\n[S2] FMS 左源失效 → 采用中源")
    inject_utc("fms_left", "2026-12-01", "06:00:00", valid=False)
    d = get_msg()
    m = d["message"]
    ok = m["utc_source"] == "fms_center" and m["utc_time"] == "06:00:01"
    results.append(assert_cond(ok, f"UTC 采用 FMS 中源: source={m['utc_source']} time={m['utc_time']}"))

    # S3. FMS 三路均失效 → 采用 IMA (验证点 2)
    print("\n[S3] FMS 三路均失效 → 采用 IMA")
    inject_utc("fms_center", "2026-12-01", "06:00:01", valid=False)
    inject_utc("fms_right", "2026-12-01", "06:00:02", valid=False)
    d = get_msg()
    m = d["message"]
    ok = m["utc_source"] == "ima" and m["utc_time"] == "05:59:59"
    results.append(assert_cond(ok, f"UTC 采用 IMA: source={m['utc_source']} time={m['utc_time']}"))

    # S4. FMS + IMA 全部失效 → 回退系统 UTC
    print("\n[S4] FMS + IMA 全部失效 → 回退系统 UTC")
    inject_utc("ima", "2026-12-01", "05:59:59", valid=False)
    d = get_msg()
    m = d["message"]
    ok = m["utc_source"] == "system" and m["utc_date"] and m["utc_time"]
    results.append(assert_cond(ok, f"UTC 回退系统: source={m['utc_source']} {m['utc_date']} {m['utc_time']}"))

    # S5. 超时失效: FMS 左源重新有效后停止发送, 超过 TTL(5s) 自动失效切 IMA
    print("\n[S5] 超时失效 (FMS 停止发送 > TTL 自动切 IMA)")
    inject_utc("ima", "2026-12-01", "05:59:59", True)
    inject_utc("fms_left", "2026-12-01", "07:00:00", True)
    d = get_msg()
    m = d["message"]
    assert_cond(m["utc_source"] == "fms_left", f"先确认 FMS 左源生效: source={m['utc_source']}")
    print("  等待 TTL(5s)+1Hz 周期超时...")
    time.sleep(6.5)  # 等待超过 TTL(5s) 且不再注入 fms_left
    d = get_msg()
    m = d["message"]
    ok = m["utc_source"] == "ima"
    results.append(assert_cond(ok, f"超时后切 IMA: source={m['utc_source']} time={m['utc_time']}"))

    # 汇总
    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"测试结果: {passed}/{total} 通过")
    print("=" * 60)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
