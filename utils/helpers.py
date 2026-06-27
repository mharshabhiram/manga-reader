import requests
from config import USER_AGENT, REQUEST_TIMEOUT


def safe_request(url: str, headers: dict = None, **kwargs) -> requests.Response:
    default_headers = {"User-Agent": USER_AGENT}
    if headers:
        default_headers.update(headers)
    try:
        resp = requests.get(
            url, headers=default_headers, timeout=REQUEST_TIMEOUT, **kwargs
        )
        resp.raise_for_status()
        return resp
    except requests.RequestException as e:
        raise Exception(f"Request failed for {url}: {str(e)}")


def normalize_title(title: str) -> str:
    return title.strip() if title else "Unknown"
