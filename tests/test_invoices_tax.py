import allure
import pytest


@allure.feature("发票与税务")
@allure.title("查询当期增值税申报汇总数据")
@pytest.mark.smoke
def test_tax_summary_smoke(anon_client):
    resp = anon_client.request("GET", "/api/tax/summary", auth=False, params={"company": "c1", "period": "2026-12"})
    summary = resp.json()["summary"]
    assert resp.status_code == 200
    for field in ("output_amount", "output_tax", "input_tax_certified", "vat_payable", "total_tax"):
        assert field in summary


@allure.feature("发票与税务")
@allure.title("数电票四舍五入算税 + 一键生凭证 + 防重 + 红冲剔除")
@pytest.mark.regression
def test_invoice_calc_voucher_and_red_flush(auth_client, isolated_period):
    with allure.step("1. 录入销项专票 100.05 * 13% = 13.0065 → 13.01"):
        r = auth_client.request("POST", "/api/invoices", json={
            "company_id": "c1",
            "period": isolated_period,
            "direction": "output",
            "invoice_type": "数电专票",
            "counterparty": "自动化测试客户有限公司",
            "amount": "100.05",
            "tax_rate": "0.13",
        })
        assert r.status_code == 201
        inv = r.json()["invoice"]
        assert inv["tax"] == 13.01
        assert inv["total"] == 113.06
        iid = inv["id"]

    with allure.step("2. 一键生成借贷平衡凭证，且禁止重复生成"):
        g1 = auth_client.request("POST", f"/api/invoices/{iid}/generate-voucher")
        assert g1.status_code == 201
        v = g1.json()["voucher"]
        assert v["total_debit"] == 113.06
        assert v["total_credit"] == 113.06

        g2 = auth_client.request("POST", f"/api/invoices/{iid}/generate-voucher")
        assert g2.status_code == 400

    with allure.step("3. 红冲发票后当期销项税额归零"):
        rf = auth_client.request("POST", f"/api/invoices/{iid}/red-flush")
        assert rf.status_code == 200
        assert rf.json()["invoice"]["status"] == "已红冲"
        summary = auth_client.request("GET", "/api/tax/summary", params={"company": "c1", "period": isolated_period}).json()["summary"]
        assert summary["output_tax"] == 0.0


@allure.feature("发票与税务")
@allure.title("业财税联动：进项认证后自动抵扣增值税及附加税费")
@pytest.mark.regression
def test_input_certify_reduces_vat_and_surtax(auth_client, isolated_period):
    with allure.step("1. 录入销项 10000(13%, 税1300) 与待认证进项 2000(13%, 税260)"):
        auth_client.request("POST", "/api/invoices", json={
            "company_id": "c1", "period": isolated_period, "direction": "output",
            "counterparty": "甲客户", "amount": "10000", "tax_rate": "0.13",
        })
        in_resp = auth_client.request("POST", "/api/invoices", json={
            "company_id": "c1", "period": isolated_period, "direction": "input",
            "counterparty": "乙供应商", "amount": "2000", "tax_rate": "0.13",
        })
        in_id = in_resp.json()["invoice"]["id"]

    with allure.step("2. 认证前：应纳增值税 1300，待认证 260"):
        s1 = auth_client.request("GET", "/api/tax/summary", params={"company": "c1", "period": isolated_period}).json()["summary"]
        assert s1["vat_payable"] == 1300.0
        assert s1["input_tax_pending"] == 260.0

    with allure.step("3. 勾选认证后：应纳增值税 1040，含附加税费合计 1164.80"):
        c = auth_client.request("POST", f"/api/invoices/{in_id}/certify")
        assert c.status_code == 200
        s2 = auth_client.request("GET", "/api/tax/summary", params={"company": "c1", "period": isolated_period}).json()["summary"]
        assert s2["input_tax_certified"] == 260.0
        assert s2["vat_payable"] == 1040.0
        assert s2["urban_tax"] == 72.8
        assert s2["edu_tax"] == 31.2
        assert s2["local_edu_tax"] == 20.8
        assert s2["total_tax"] == 1164.8


@allure.feature("发票与税务")
@allure.title("增值税申报生成回执号且禁止重复申报")
@pytest.mark.regression
def test_tax_declare_and_prevent_duplicate(auth_client, isolated_period):
    r1 = auth_client.request("POST", "/api/tax/declare", json={"company_id": "c1", "period": isolated_period})
    assert r1.status_code == 200
    s = r1.json()["summary"]
    assert s["declared"] is True
    assert s["receipt_no"].startswith("VAT-")

    r2 = auth_client.request("POST", "/api/tax/declare", json={"company_id": "c1", "period": isolated_period})
    assert r2.status_code == 400
    assert "请勿重复提交" in r2.json()["msg"]
