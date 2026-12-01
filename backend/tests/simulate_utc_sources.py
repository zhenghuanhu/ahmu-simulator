"""
模拟 FMS / IMA 成员系统向 AHMU 发送 UTC 日期时间 (需求 S012)

用途:
    通过 UDP (34820, Mock A664 参数信号通道) 发送带 utc 子对象的 JSON 消息,
    验证 AHMU 的 UTC 多源接收与优先级仲裁 (FMS 左→中→右→IMA)。

用法 (后端已启动):
    cd backend
    # 单路发送 (FMS 左源, 1Hz 持续 10 次)
    ./venv/Scripts/python.exe tests/simulate_utc_sources.py \
        --source fms_left --date 2026-12-01 --time 06:00:00 --period 1.0 --count 10

    # 同时发送 FMS 三路 + IMA (各自不同时间, 验证优先级)
    ./venv/Scripts/python.exe tests/simulate_utc_sources.py --send-all

参数:
    --source  UTC 来源 (fms_left / fms_center / fms_right / ima)
    --date    UTC 日期 (YYYY-MM-DD)
    --time    UTC 时间 (HH:MM:SS)
    --period  发送周期秒数 (默认 1.0, 对齐 1Hz)
    --count   发送次数 (0=无限)
    --host    目标地址 (默认 127.0.0.1)
    --port    目标 UDP 端口 (默认 34820)
    --send-all  同时发送 FMS 三路 + IMA (多线程)
    --duration  持续秒数 (0=无限)
"""
import argparse
import json
import logging
import socket
import sys
import threading
import time

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)-7s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("utc-sender")

DEFAULT_PORT = 34820

# 四路来源的默认时间 (用于 --send-all)
ALL_SOURCES = [
    ("fms_left", "2026-12-01", "06:00:00"),
    ("fms_center", "2026-12-01", "06:00:01"),
    ("fms_right", "2026-12-01", "06:00:02"),
    ("ima", "2026-12-01", "05:59:59"),
]


def send_loop(source: str, date: str, time_: str, period: float,
              count: int, duration: float, target):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    seq = 0
    start = time.time()
    try:
        while True:
            payload = {"utc": {"source": source, "date": date, "time": time_, "valid": True}}
            sock.sendto(json.dumps(payload).encode("utf-8"), target)
            seq += 1
            if 0 < count <= seq:
                break
            if 0 < duration <= time.time() - start:
                break
            time.sleep(period)
    except KeyboardInterrupt:
        pass
    finally:
        sock.close()
    logger.info("%s 发送结束: 共 %d 条", source, seq)


def main():
    p = argparse.ArgumentParser(description="模拟 FMS/IMA 发送 UTC 日期时间")
    p.add_argument("--source", default="fms_left",
                   help="UTC 来源 (fms_left/fms_center/fms_right/ima)")
    p.add_argument("--date", default="2026-12-01", help="UTC 日期 YYYY-MM-DD")
    p.add_argument("--time", default="06:00:00", help="UTC 时间 HH:MM:SS")
    p.add_argument("--period", type=float, default=1.0, help="发送周期秒数")
    p.add_argument("--count", type=int, default=0, help="发送次数 (0=无限)")
    p.add_argument("--duration", type=float, default=0, help="持续秒数 (0=无限)")
    p.add_argument("--host", default="127.0.0.1", help="目标地址")
    p.add_argument("--port", type=int, default=DEFAULT_PORT, help="目标 UDP 端口")
    p.add_argument("--send-all", action="store_true", help="同时发送 FMS 三路 + IMA")
    args = p.parse_args()

    target = (args.host, args.port)
    logger.info("=== 模拟 UTC 日期时间发送 ===")
    logger.info("目标=%s:%d (AHMU 参数信号接收端口)", args.host, args.port)

    if args.send_all:
        threads = []
        for source, date, time_ in ALL_SOURCES:
            t = threading.Thread(
                target=send_loop,
                args=(source, date, time_, args.period, args.count, args.duration, target),
                daemon=True,
            )
            t.start()
            threads.append(t)
            logger.info("已启动 %s 发送: %s %s", source, date, time_)
        try:
            for t in threads:
                t.join()
        except KeyboardInterrupt:
            logger.info("收到中断, 停止发送")
    else:
        logger.info("来源=%s %s %s (周期 %.1fs)", args.source, args.date, args.time, args.period)
        send_loop(args.source, args.date, args.time, args.period, args.count, args.duration, target)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
