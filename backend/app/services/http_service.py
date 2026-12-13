
import time
import httpx


def check_website(address: str, timeout: int = 10):

    start_time = time.perf_counter()

    try:
        response = httpx.get(
            address,
            timeout=timeout,
            follow_redirects=True
        )

        elapsed = (time.perf_counter() - start_time) * 1000

        status = (
            "Online"
            if response.status_code < 500
            else "Offline"
        )

        return {
            "status": status,
            "response_time": round(elapsed, 2),
            "status_code": response.status_code,
            "error_message": None
        }

    except httpx.TimeoutException:
        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": "HTTP request timed out"
        }

    except httpx.RequestError as error:
        return {
            "status": "Offline",
            "response_time": None,
            "status_code": None,
            "error_message": str(error)
        }
