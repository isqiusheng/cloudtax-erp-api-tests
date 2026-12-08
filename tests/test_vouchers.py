import allure
import pytest


@allure.feature("记账凭证")
@allure.title("查询一般纳税人当期凭证列表")
@pytest.mark.smoke
def test_list_vouchers(anon_client):
    resp = anon_client.request("GET", "/api/vouchers", auth=False, params={"company": "c1", "period": "2026-12"})
    data = resp.json()
    assert resp.status_code == 200
    assert data["code"] == 0
    assert len(data["items"]) >= 1


@allure.feature("记账凭证")
@allure.title("未登录新增凭证返回 401 鉴权拦截")
@pytest.mark.regression
def test_create_voucher_unauthorized(anon_client, isolated_period):
    payload = {
        "company_id": "c1",
        "period": isolated_period,
        "summary": "未授权测试",
        "entries": [
            {"subject": "6602 管理费用", "debit": 100, "credit": 0},
            {"subject": "1002 银行存款", "debit": 0, "credit": 100},
        ],
    }
    resp = anon_client.request("POST", "/api/vouchers", auth=False, json=payload)
    assert resp.status_code == 401


@allure.feature("记账凭证")
@allure.title("借贷不平衡凭证禁止保存并提示差额")
@pytest.mark.regression
def test_create_voucher_unbalanced_blocked(auth_client, isolated_period):
    payload = {
        "company_id": "c1",
        "period": isolated_period,
        "summary": "借贷不平校验",
        "entries": [
            {"subject": "6602 管理费用", "debit": 1000.00, "credit": 0},
            {"subject": "1002 银行存款", "debit": 0, "credit": 999.99},
        ],
    }
    resp = auth_client.request("POST", "/api/vouchers", json=payload)
    data = resp.json()
    assert resp.status_code == 400
    assert "借贷不平衡" in data["msg"]
    assert "0.01" in data["msg"]


@allure.feature("记账凭证")
@allure.title("精度校验：0.10 + 0.20 == 0.30 无浮点误差")
@pytest.mark.regression
def test_create_voucher_decimal_precision(auth_client, isolated_period):
    payload = {
        "company_id": "c1",
        "period": isolated_period,
        "summary": "Decimal 精度测试",
        "entries": [
            {"subject": "6602 管理费用", "debit": "0.10", "credit": 0},
            {"subject": "6401 主营业务成本", "debit": "0.20", "credit": 0},
            {"subject": "1002 银行存款", "debit": 0, "credit": "0.30"},
        ],
    }
    resp = auth_client.request("POST", "/api/vouchers", json=payload)
    data = resp.json()
    assert resp.status_code == 201
    assert data["voucher"]["total_debit"] == 0.3
    assert data["voucher"]["total_credit"] == 0.3


@allure.feature("记账凭证")
@allure.title("凭证状态机闭环：草稿→禁直过账→审核→反审核→过账→禁作废")
@pytest.mark.regression
def test_voucher_lifecycle_flow(auth_client, isolated_period):
    with allure.step("1. 新增草稿凭证"):
        create = auth_client.request("POST", "/api/vouchers", json={
            "company_id": "c1",
            "period": isolated_period,
            "summary": "状态机测试凭证",
            "entries": [
                {"subject": "6602 管理费用", "debit": 5000, "credit": 0},
                {"subject": "1002 银行存款", "debit": 0, "credit": 5000},
            ],
        })
        assert create.status_code == 201
        vid = create.json()["voucher"]["id"]
        assert create.json()["voucher"]["status"] == "草稿"

    with allure.step("2. 草稿禁止直接过账"):
        r = auth_client.request("POST", f"/api/vouchers/{vid}/post")
        assert r.status_code == 400

    with allure.step("3. 审核 → 反审核 → 再次审核 → 过账"):
        assert auth_client.request("POST", f"/api/vouchers/{vid}/audit").json()["voucher"]["status"] == "已审核"
        assert auth_client.request("POST", f"/api/vouchers/{vid}/unaudit").json()["voucher"]["status"] == "草稿"
        assert auth_client.request("POST", f"/api/vouchers/{vid}/audit").json()["voucher"]["status"] == "已审核"
        assert auth_client.request("POST", f"/api/vouchers/{vid}/post").json()["voucher"]["status"] == "已过账"

    with allure.step("4. 已过账凭证禁止直接作废"):
        r = auth_client.request("POST", f"/api/vouchers/{vid}/void")
        assert r.status_code == 400
