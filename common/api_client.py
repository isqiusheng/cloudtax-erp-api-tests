import json
import allure
import requests


class ApiClient:
    def __init__(self, base_url: str, token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.token = token

    def request(self, method: str, path: str, auth: bool = True, **kwargs):
        url = f"{self.base_url}{path}"
        headers = dict(kwargs.pop("headers", {}) or {})
        if auth and self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        resp = requests.request(method, url, headers=headers, timeout=8, **kwargs)

        req_body = kwargs.get("json")
        if isinstance(req_body, dict) and "password" in req_body:
            req_body = {**req_body, "password": "****"}

        detail = {
            "request": {"method": method, "url": url, "params": kwargs.get("params"), "json": req_body},
            "response": {"status_code": resp.status_code, "body": resp.text},
        }
        allure.attach(
            json.dumps(detail, ensure_ascii=False, indent=2),
            name=f"{method} {path} [{resp.status_code}]",
            attachment_type=allure.attachment_type.JSON,
        )
        return resp
