import allure
import pytest
from common.assertions import assert_error, assert_fields_diff, assert_ok, assert_schema
from common.data_loader import load_yaml

INV_DATA = load_yaml("data/invoice_cases.yaml")
TAX_CALC_CASES = INV_DATA["tax_calc_cases"]
INVALID_INV_CASES = INV_DATA["invalid_cases"]


@allure.feature("发票与税务")
@allure.title("查询当期增值税申报汇总并校验完整 Schema 契约")
@pytest.mark.smoke
def test_tax_summary_smoke(tax_api, env_config):
    resp = tax_api.summary(company="c1", period="2026-12")
    summary = assert_ok(resp, expected_status=200, max_seconds=env_config["max_response_seconds"])["summary"]
    assert_schema(summary, "tax_summary")


@allure.feature("发票与税务")
@pytest.mark.regression
@pytest.mark.parametrize("case", TAX_CALC_CASES, ids=[c["id"] for c in TAX_CALC_CASES])
def test_invoice_tax_calc_ddt(invoice_api, isolated_period, case):
    allure.dynamic.title(case["title"])
    resp = invoice_api.create({
        "company_id": case["company_id"],
        "period": isolated_period,
        "direction": case["direction"],
        "invoice_type": case["invoice_type"],
        "counterparty": case["counterparty"],
        "amount": case["amount"],
        "tax_rate": case["tax_rate"],
    })
    inv = assert_ok(resp, expected_status=201)["invoice"]
    assert_schema(inv, "invoice")
    assert_fields_diff(
        inv,
        {
            "tax": case["expected_tax"],
            "total": case["expected_total"],
            "status": case["expected_status_text"],
        },
        money_fields=("tax", "total"),
    )


@allure.feature("发票与税务")
@pytest.mark.regression
@pytest.mark.parametrize("case", INVALID_INV_CASES, ids=[c["id"] for c in INVALID_INV_CASES])
def test_invoice_invalid_ddt(invoice_api, isolated_period, case):
    allure.dynamic.title(case["title"])
    payload = {"company_id": "c1", "period": isolated_period, **case["payload"]}
    resp = invoice_api.create(payload)
    assert_error(resp, expected_status=400, contains_msg=case["expected_msg"])


@allure.feature("发票与税务")
@allure.title("数电票一键生凭证 + 防重 + 红冲剔除销项税")
@pytest.mark.regression
def test_invoice_generate_voucher_and_red_flush(invoice_api, tax_api, isolated_period):
    with allure.step("1. 录入销项专票 100.05（13%）"):
        inv = assert_ok(
            invoice_api.create({
                "company_id": "c1",
                "period": isolated_period,
                "direction": "output",
                "invoice_type": "数电专票",
                "counterparty": "自动化测试客户有限公司",
                "amount": "100.05",
                "tax_rate": "0.13",
            }),
            expected_status=201,
        )["invoice"]
        iid = inv["id"]

    with allure.step("2. 一键生成借贷平衡凭证，且禁止重复生成"):
        v = assert_ok(invoice_api.generate_voucher(iid), expected_status=201)["voucher"]
        assert_schema(v, "voucher")
        assert_fields_diff(
            v,
            {"total_debit": "113.06", "total_credit": "113.06", "status": "草稿"},
            money_fields=("total_debit", "total_credit"),
        )
        assert_error(invoice_api.generate_voucher(iid), expected_status=400, contains_msg="已生成凭证")

    with allure.step("3. 红冲发票后当期销项税额归零"):
        rf = assert_ok(invoice_api.red_flush(iid))["invoice"]
        assert rf["status"] == "已红冲"
        summary = assert_ok(tax_api.summary("c1", isolated_period))["summary"]
        assert_fields_diff(summary, {"output_tax": "0.00", "vat_payable": "0.00"}, money_fields=("output_tax", "vat_payable"))


@allure.feature("发票与税务")
@allure.title("业财税联动：进项认证抵扣增值税及全部附加税费（多字段 Diff）")
@pytest.mark.regression
def test_input_certify_reduces_vat_and_surtax(invoice_api, tax_api, isolated_period):
    with allure.step("1. 录入销项 10000(13%) 与待认证进项 2000(13%)"):
        assert_ok(invoice_api.create({
            "company_id": "c1", "period": isolated_period, "direction": "output",
            "counterparty": "甲客户", "amount": "10000", "tax_rate": "0.13",
        }), expected_status=201)
        in_id = assert_ok(invoice_api.create({
            "company_id": "c1", "period": isolated_period, "direction": "input",
            "counterparty": "乙供应商", "amount": "2000", "tax_rate": "0.13",
        }), expected_status=201)["invoice"]["id"]

    with allure.step("2. 认证前汇总校验"):
        s1 = assert_ok(tax_api.summary("c1", isolated_period))["summary"]
        assert_fields_diff(
            s1,
            {"output_tax": "1300.00", "input_tax_pending": "260.00", "input_tax_certified": "0.00", "vat_payable": "1300.00"},
            money_fields=("output_tax", "input_tax_pending", "input_tax_certified", "vat_payable"),
        )

    with allure.step("3. 勾选认证后全量税表字段 Diff 校验"):
        assert_ok(invoice_api.certify(in_id))
        s2 = assert_ok(tax_api.summary("c1", isolated_period))["summary"]
        assert_schema(s2, "tax_summary")
        assert_fields_diff(
            s2,
            {
                "input_tax_certified": "260.00",
                "input_tax_pending": "0.00",
                "vat_payable": "1040.00",
                "vat_credit": "0.00",
                "urban_tax": "72.80",
                "edu_tax": "31.20",
                "local_edu_tax": "20.80",
                "total_tax": "1164.80",
            },
            money_fields=(
                "input_tax_certified", "input_tax_pending", "vat_payable",
                "vat_credit", "urban_tax", "edu_tax", "local_edu_tax", "total_tax",
            ),
        )


@allure.feature("发票与税务")
@allure.title("增值税申报生成回执号且禁止重复申报")
@pytest.mark.regression
def test_tax_declare_and_prevent_duplicate(tax_api, isolated_period):
    s = assert_ok(tax_api.declare("c1", isolated_period))["summary"]
    assert_schema(s, "tax_summary")
    assert s["declared"] is True
    assert s["receipt_no"].startswith("VAT-")

    assert_error(tax_api.declare("c1", isolated_period), expected_status=400, contains_msg="请勿重复提交")
