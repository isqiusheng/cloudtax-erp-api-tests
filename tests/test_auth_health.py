import allure
import pytest
from common.assertions import assert_error, assert_max_time, assert_ok, assert_schema, assert_status


@allure.feature("系统健康与认证")
@allure.title("健康检查接口返回 200 且符合 Schema 契约")
@pytest.mark.smoke
def test_health(auth_api, env_config):
    resp = auth_api.health()
    assert_status(resp, 200)
    assert_max_time(resp, env_config["max_response_seconds"])
    data = resp.json()
    assert_schema(data, "health")
    assert data["service"] == "cloudtax-erp"


@allure.feature("系统健康与认证")
@allure.title("正确账号密码登录返回 Token 且符合 Schema 契约")
@pytest.mark.smoke
def test_login_success(auth_api, user_creds, env_config):
    resp = auth_api.login(user_creds["phone"], user_creds["password"])
    data = assert_ok(resp, expected_status=200, max_seconds=env_config["max_response_seconds"])
    assert_schema(data, "login")


@allure.feature("系统健康与认证")
@allure.title("错误密码登录被拦截返回 401")
@pytest.mark.regression
def test_login_wrong_password(auth_api, user_creds):
    resp = auth_api.login(user_creds["phone"], user_creds["password"] + "_wrong")
    assert_error(resp, expected_status=401, expected_code=401, contains_msg="手机号或密码错误")
