import os
import uuid
import pytest
from common.api_client import ApiClient


@pytest.fixture(scope="session")
def base_url():
    return os.getenv("BASE_URL", "http://127.0.0.1:5001").rstrip("/")


@pytest.fixture(scope="session")
def user_creds():
    return {
        "phone": os.getenv("API_USER_PHONE", "13800138000"),
        "password": os.getenv("API_USER_PWD", "test123456"),
    }


@pytest.fixture(scope="session")
def anon_client(base_url):
    return ApiClient(base_url)


@pytest.fixture(scope="session")
def auth_client(base_url, user_creds):
    client = ApiClient(base_url)
    resp = client.request("POST", "/api/login", auth=False, json=user_creds)
    assert resp.status_code == 200, f"登录失败: {resp.text}"
    client.token = resp.json()["token"]
    return client


@pytest.fixture
def isolated_period():
    return f"2099-{uuid.uuid4().hex[:6]}"
