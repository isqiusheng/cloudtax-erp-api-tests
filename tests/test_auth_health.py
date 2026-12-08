import allure
import pytest


@allure.feature("系统健康与认证")
@allure.title("健康检查接口返回 200 且服务名正确")
@pytest.mark.smoke
def test_health(anon_client):
    resp = anon_client.request("GET", "/health", auth=False)
    data = resp.json()
    assert resp.status_code == 200
    assert data["status"] == "ok"
    assert data["service"] == "cloudtax-erp"


@allure.feature("系统健康与认证")
@allure.title("正确账号密码登录返回 Bearer Token")
@pytest.mark.smoke
def test_login_success(anon_client, user_creds):
    resp = anon_client.request("POST", "/api/login", auth=False, json=user_creds)
    data = resp.json()
    assert resp.status_code == 200
    assert data["code"] == 0
    assert data["token"]


@allure.feature("系统健康与认证")
@allure.title("错误密码登录被拦截返回 401")
@pytest.mark.regression
def test_login_wrong_password(anon_client, user_creds):
    bad = {"phone": user_creds["phone"], "password": user_creds["password"] + "_wrong"}
    resp = anon_client.request("POST", "/api/login", auth=False, json=bad)
    assert resp.status_code == 401
    assert resp.json()["code"] == 401
