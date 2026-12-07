"""
每隔固定時間（預設 1 秒）對裝置做一次 calibration，並把結果記錄到 log 檔。

calibration 值換算成電阻：R = 75 ohm + calibration * 39 ohm

log 檔是 CSV 格式，每次 calibration 一行：
    timestamp, seq, ohm_0, ohm_1, ...

用法：
    python tests/calibration_logger.py --port COM3
    python tests/calibration_logger.py --port COM3 --interval 1 --count 600 --log my_cal.log
    python tests/calibration_logger.py --port COM3 --gain 8          # ADC gain 設為 GAIN_8（預設 GAIN_1）

這支 script 需要接實體裝置，不是 unittest（檔名刻意不以 test_ 開頭，避免被自動收集）。
"""

import argparse
import queue
import sys
import time
from datetime import datetime
from pathlib import Path

from uart_link import (
    AdcGain,
    CalibrationDataResponse,
    DeviceIdResponse,
    FirmwareVersionResponse,
    GetDeviceIdRequest,
    GetFirmwareVersionRequest,
    SetAdcGainRequest,
    DoCalibrationRequest,
    SerialTransport,
    UartConfig,
    UartLinkClient,
)

BASE_OHM = 75.0
OHM_PER_CODE = 39.0


def calibration_to_ohm(value: int) -> float:
    return BASE_OHM + value * OHM_PER_CODE


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Periodically run calibration and log the results as resistance (ohm)."
    )
    parser.add_argument("--port", help="Serial port, e.g. COM3 (asked interactively if omitted)")
    parser.add_argument("--baudrate", type=int, default=3000000, help="UART baudrate")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between calibrations")
    parser.add_argument(
        "--timeout", type=float, default=0.9,
        help="Seconds to wait for calibration data after each request",
    )
    parser.add_argument(
        "--gain", type=int, default=1, choices=[g.multiplier for g in AdcGain],
        help="ADC gain multiplier applied before calibrating (default: 1, i.e. GAIN_1)",
    )
    parser.add_argument(
        "--adcs", type=int, nargs="+", default=[0, 1],
        help="ADC indices to set the gain on (default: 0 1)",
    )
    parser.add_argument("--count", type=int, default=0, help="Number of calibrations (0 = until Ctrl+C)")
    parser.add_argument(
        "--log", type=Path, default=None,
        help="Log file path (default: tests/logs/calibration_<timestamp>.log)",
    )
    return parser


def wait_for(resp_queue: queue.Queue, resp_type: type, timeout: float):
    """從 queue 等指定型別的 response，其他型別直接丟掉；逾時回傳 None。"""
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        try:
            resp = resp_queue.get(timeout=remaining)
        except queue.Empty:
            return None
        if isinstance(resp, resp_type):
            return resp


def drain(resp_queue: queue.Queue) -> None:
    while not resp_queue.empty():
        resp_queue.get_nowait()


def query(client: UartLinkClient, resp_queue: queue.Queue, request, resp_type: type,
          timeout: float = 1.0, retries: int = 3):
    """送 request 並等對應的 response，失敗會重試，全部失敗回傳 None。"""
    for _ in range(retries):
        drain(resp_queue)
        client.send_request(request)
        resp = wait_for(resp_queue, resp_type, timeout)
        if resp is not None:
            return resp
    return None


def default_log_path() -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if getattr(sys, "frozen", False):
        # 打包成 exe 時 __file__ 在暫存解壓目錄，改放在 exe 旁邊
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    return base / "logs" / f"calibration_{stamp}.log"


def main() -> None:
    args = build_parser().parse_args()
    while not args.port:
        args.port = input("Serial port (e.g. COM7): ").strip()
    log_path: Path = args.log or default_log_path()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    client = UartLinkClient(SerialTransport(UartConfig(port=args.port, baudrate=args.baudrate)))
    resp_queue: queue.Queue = queue.Queue()

    def on_response(resp) -> None:
        if isinstance(resp, (CalibrationDataResponse, DeviceIdResponse, FirmwareVersionResponse)):
            resp_queue.put(resp)

    client.register_response_handler(on_response)
    client.open()

    dev = query(client, resp_queue, GetDeviceIdRequest(), DeviceIdResponse)
    fw = query(client, resp_queue, GetFirmwareVersionRequest(), FirmwareVersionResponse)
    device_id = dev.device_id if dev else "UNKNOWN"
    firmware_version = fw.firmware_version if fw else "UNKNOWN"
    if dev is None:
        print("Warning: failed to read device ID")
    if fw is None:
        print("Warning: failed to read firmware version")

    adc_gain = AdcGain(args.gain.bit_length() - 1)  # 倍率 -> 代碼，例如 8 -> GAIN_8
    for adc in args.adcs:
        client.send_request(SetAdcGainRequest(adc, adc_gain))

    print(f"Port {args.port} @ {args.baudrate}, interval {args.interval}s, logging to {log_path}")
    print(f"Device ID: {device_id}, firmware version: {firmware_version}")
    print(f"ADC {args.adcs} gain set to {adc_gain.name}")
    print("Press Ctrl+C to stop.")

    header_written = False
    seq = 0
    next_time = time.monotonic()
    try:
        with log_path.open("w", encoding="utf-8", newline="") as log:
            log.write(f"# device_id={device_id}\n")
            log.write(f"# firmware_version={firmware_version}\n")
            log.write(f"# adc={args.adcs} gain={adc_gain.name}\n")
            while args.count <= 0 or seq < args.count:
                # 清掉上一輪逾時後才到的舊資料，避免對錯輪次
                drain(resp_queue)

                timestamp = datetime.now().isoformat(timespec="milliseconds")
                client.send_request(DoCalibrationRequest())
                seq += 1

                resp = wait_for(resp_queue, CalibrationDataResponse, args.timeout)
                if resp is None:
                    log.write(f"# {timestamp},{seq},TIMEOUT\n")
                    log.flush()
                    print(f"[{seq}] {timestamp} timeout: no calibration data")
                else:
                    raw = resp.sensor_values
                    ohms = [calibration_to_ohm(v) for v in raw]
                    if not header_written:
                        cols = ["timestamp", "seq"]
                        cols += [f"ohm_{i}" for i in range(len(raw))]
                        log.write(",".join(cols) + "\n")
                        header_written = True
                    fields = [timestamp, str(seq)]
                    fields += [f"{o:g}" for o in ohms]
                    log.write(",".join(fields) + "\n")
                    log.flush()
                    print(
                        f"[{seq}] {timestamp} n={len(raw)} "
                        f"min={min(ohms, default=0):g} max={max(ohms, default=0):g} ohm"
                    )

                next_time += args.interval
                delay = next_time - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
                else:
                    # 落後太多就重新對齊，不要連續狂送
                    next_time = time.monotonic()
    except KeyboardInterrupt:
        pass
    finally:
        client.unregister_response_handler(on_response)
        client.close()
        print(f"Done. {seq} calibration(s) logged to {log_path}")


if __name__ == "__main__":
    main()
