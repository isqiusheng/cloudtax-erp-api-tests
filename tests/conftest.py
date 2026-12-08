import os
import uuid
import pytest
from api.auth_api import AuthApi
from api.invoice_tax_api import InvoiceApi, TaxApi
from api.voucher_api import VoucherApi
from common.api_client import ApiClient
from common.assertions import assert_ok
from common.data_loader import load_yaml


def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default=os.getenv("TEST_ENV", "test"),
        help="目标环境：local / dev / test / staging",
    )


@pytest.fixture(scope="session")
def env_config(request):
    env_name = request.config.getoption("--env")
    all_envs = load_yaml("config/env.yaml")
    if env_name not in all_envs:
        raise ValueError(f"未知环境 '{env_name}'，可选：{list(all_envs.keys())}")
    cfg = dict(all_envs[env_name])
    cfg["env"] = env_name
    override_url = os.getenv("BASE_URL", "").strip()
    if override_url:
        cfg["base_url"] = override_url
    return cfg


@pytest.fixture(scope="session")
def user_creds():
    return {
        "phone": os.getenv("API_USER_PHONE", "13800138000"),
        "password": os.getenv("API_USER_PWD", "test123456"),
    }


@pytest.fixture(scope="session")
def anon_client(env_config):
    client = ApiClient(env_config["base_url"], timeout=env_config["timeout"])
    yield client
    client.close()


@pytest.fixture(scope="session")
def auth_client(env_config, user_creds):
    client = ApiClient(env_config["base_url"], timeout=env_config["timeout"])
    resp = AuthApi(client).login(user_creds["phone"], user_creds["password"])
    data = assert_ok(resp, expected_status=200)
    client.token = data["token"]
    yield client
    client.close()


@pytest.fixture(scope="session")
def auth_api(anon_client):
    return AuthApi(anon_client)


@pytest.fixture(scope="session")
def voucher_api(auth_client):
    return VoucherApi(auth_client)


@pytest.fixture(scope="session")
def invoice_api(auth_client):
    return InvoiceApi(auth_client)


@pytest.fixture(scope="session")
def tax_api(auth_client):
    return TaxApi(auth_client)


@pytest.fixture
def isolated_period():
    return f"2099-{uuid.uuid4().hex[:6]}"
