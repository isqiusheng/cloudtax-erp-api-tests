import allure
import pytest
from conftest import send_request


@allure.feature("系统健康")
@allure.title("健康检查接口返回 200")
@pytest.mark.smoke
def test_health(base_url):
    resp = send_request("GET", f"{base_url}/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@allure.feature("用户认证")
@allure.title("正确手机号和密码登录成功")
@pytest.mark.smoke
def test_login_success(base_url, user_creds):
    resp = send_request("POST", f"{base_url}/api/login", json=user_creds)
    data = resp.json()
    assert resp.status_code == 200
    assert data["code"] == 0
    assert data["token"]


@allure.feature("商品模块")
@allure.title("查询商品列表不为空")
@pytest.mark.smoke
def test_list_products(base_url):
    resp = send_request("GET", f"{base_url}/api/products")
    data = resp.json()
    assert resp.status_code == 200
    assert len(data["items"]) >= 2


@allure.feature("用户认证")
@allure.title("错误密码登录返回 401")
@pytest.mark.regression
def test_login_wrong_password(base_url, user_creds):
    bad = {"phone": user_creds["phone"], "password": user_creds["password"] + "_wrong"}
    resp = send_request("POST", f"{base_url}/api/login", json=bad)
    assert resp.status_code == 401
    assert resp.json()["code"] == 401


@allure.feature("订单模块")
@allure.title("未携带 Token 创建订单被拦截返回 401")
@pytest.mark.regression
def test_create_order_unauthorized(base_url):
    resp = send_request("POST", f"{base_url}/api/orders", json={"product_id": 1, "quantity": 1})
    assert resp.status_code == 401


@allure.feature("订单模块")
@allure.title("业务链路：登录后创建订单并查询详情")
@pytest.mark.regression
def test_order_full_flow(base_url, auth_headers):
    with allure.step("1. 创建订单（购买 2 件机械键盘）"):
        create_resp = send_request(
            "POST",
            f"{base_url}/api/orders",
            headers=auth_headers,
            json={"product_id": 1, "quantity": 2},
        )
        assert create_resp.status_code == 201
        order = create_resp.json()["order"]
        assert order["total_amount"] == 598

    with allure.step("2. 按订单号查询订单详情"):
        get_resp = send_request(
            "GET",
            f"{base_url}/api/orders/{order['order_id']}",
            headers=auth_headers,
        )
        assert get_resp.status_code == 200
        assert get_resp.json()["order"]["total_amount"] == 598


@allure.feature("订单模块")
@allure.title("参数校验：购买数量为 0 返回 400")
@pytest.mark.regression
def test_create_order_invalid_quantity(base_url, auth_headers):
    resp = send_request(
        "POST",
        f"{base_url}/api/orders",
        headers=auth_headers,
        json={"product_id": 1, "quantity": 0},
    )
    assert resp.status_code == 400
