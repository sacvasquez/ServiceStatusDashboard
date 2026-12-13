import platform
import re
import subprocess
import time


def ping_server(address: str, timeout: int = 3):
    address = (address or "").strip()
    if not address or address.startswith("-"):
        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": "Invalid address",
        }

    is_windows = platform.system().lower() == "windows"

    if is_windows:
        command = ["ping", "-n", "1", "-w", str(timeout * 1000), address]
    else:
        command = ["ping", "-c", "1", "-W", str(timeout), address]

    process_timeout = timeout + 2
    start_time = time.perf_counter()

    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=process_timeout
        )
        elapsed = (time.perf_counter() - start_time) * 1000
        output = result.stdout or ""

        # Windows can return 0 for "unreachable", so also require a real reply (TTL=)
        replied = result.returncode == 0 and (not is_windows or "TTL=" in output.upper())

        if replied:
            match = re.search(r"time[=<]\s*([\d.]+)\s*ms", output, re.IGNORECASE)
            response_time = float(match.group(1)) if match else round(elapsed, 2)
            return {
                "status": "Online",
                "response_time": response_time,
                "status_code": None,
                "error_message": None,
            }

        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": "No ICMP response received",
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": "Ping request timed out",
        }

    except Exception as error:
        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": str(error),
        }