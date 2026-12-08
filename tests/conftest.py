import json
import os
import allure
import pytest
import requests


@pytest.fixture(scope="session")
def base_url():
    return os.getenv("BASE_URL", "http://127.0.0.1:5000").rstrip("/")


@pytest.fixture(scope="session")
def user_creds():
    return {
        "phone": os.getenv("API_USER_PHONE", "13800138000"),
        "password": os.getenv("API_USER_PWD", "test123456"),
    }


def send_request(method, url, **kwargs):
    resp = requests.request(method, url, timeout=5, **kwargs)
    req_body = kwargs.get("json")
    if isinstance(req_body, dict) and "password" in req_body:
        req_body = {**req_body, "password": "****"}
    detail = {
        "request": {"method": method, "url": url, "json": req_body},
        "response": {"status_code": resp.status_code, "body": resp.text},
    }
    allure.attach(
        json.dumps(detail, ensure_ascii=False, indent=2),
        name=f"{method} {url}",
        attachment_type=allure.attachment_type.JSON,
    )
    return resp


@pytest.fixture(scope="session")
def auth_headers(base_url, user_creds):
    resp = send_request("POST", f"{base_url}/api/login", json=user_creds)
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}
