from typing import Literal
import requests
import traceback
from requests import Response

from ..base_types import ResponseData
from .errors import EagleError


class EagleApi:
    def __init__(self, port: int = 41595, raise_on_error: bool = False) -> None:
        self.port = port
        self.api_prefix = f"http://localhost:{port}/api/"
        self.raise_on_error = raise_on_error

    def request(
        self,
        endpoint: str,
        method: Literal["GET", "POST"] = "GET",
        payload: dict | None = None,
        raise_on_error: bool | None = False,
    ) -> ResponseData:
        if raise_on_error is None:
            raise_on_error = self.raise_on_error

        try:
            return self._send_request(endpoint, method, payload)
        except requests.RequestException as e:
            message = f"Failed to fetch from Eagle, endpoint: {endpoint}"
            if raise_on_error:
                raise EagleError(message) from e
            else:
                traceback.print_exc()
                print(message)
                return None

    def _send_request(
        self,
        endpoint: str,
        method: Literal["GET", "POST"] = "GET",
        payload: dict | None = None,
    ) -> ResponseData:
        url = self.api_prefix + endpoint

        response: Response
        if method == "GET":
            response = requests.get(url, params=payload)
        elif method == "POST":
            response = requests.post(url, json=payload)

        if response.ok:
            data = response.json().get("data")
            return data

        response.raise_for_status()
