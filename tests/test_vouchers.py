import allure
import pytest
from common.assertions import assert_error, assert_fields_diff, assert_ok, assert_schema
from common.data_loader import load_yaml

VOUCHER_CASES = load_yaml("data/voucher_cases.yaml")["create_cases"]


@allure.feature("记账凭证")
@allure.title("查询一般纳税人当期凭证列表并校验 Schema")
@pytest.mark.smoke
def test_list_vouchers(voucher_api, env_config):
    resp = voucher_api.list(company="c1", period="2026-12")
    data = assert_ok(resp, expected_status=200, max_seconds=env_config["max_response_seconds"])
    assert len(data["items"]) >= 1, "预期至少存在 1 条预置凭证"
    assert_schema(data["items"][0], "voucher")


@allure.feature("记账凭证")
@allure.title("未登录新增凭证返回 401 鉴权拦截")
@pytest.mark.regression
def test_create_voucher_unauthorized(voucher_api, isolated_period):
    payload = {
        "company_id": "c1",
        "period": isolated_period,
        "summary": "未授权测试",
        "entries": [
            {"subject": "6602 管理费用", "debit": 100, "credit": 0},
            {"subject": "1002 银行存款", "debit": 0, "credit": 100},
        ],
    }
    resp = voucher_api.create(payload, auth=False)
    assert_error(resp, expected_status=401, expected_code=401)


@allure.feature("记账凭证")
@pytest.mark.regression
@pytest.mark.parametrize("case", VOUCHER_CASES, ids=[c["id"] for c in VOUCHER_CASES])
def test_create_voucher_ddt(voucher_api, isolated_period, case):
    allure.dynamic.title(case["title"])
    payload = {
        "company_id": "c1",
        "period": isolated_period,
        "summary": case["summary"],
        "entries": case["entries"],
    }
    resp = voucher_api.create(payload)
    if case["expected_status"] == 201:
        voucher = assert_ok(resp, expected_status=201)["voucher"]
        assert_schema(voucher, "voucher")
        assert_fields_diff(
            voucher,
            {
                "status": "草稿",
                "total_debit": case["expected_total"],
                "total_credit": case["expected_total"],
            },
            money_fields=("total_debit", "total_credit"),
        )
    else:
        assert_error(resp, expected_status=case["expected_status"], contains_msg=case["expected_msg"])


@allure.feature("记账凭证")
@allure.title("凭证状态机闭环：草稿→禁直过账→审核→反审核→过账→禁作废")
@pytest.mark.regression
def test_voucher_lifecycle_flow(voucher_api, isolated_period):
    with allure.step("1. 新增草稿凭证"):
        create_resp = voucher_api.create({
            "company_id": "c1",
            "period": isolated_period,
            "summary": "状态机测试凭证",
            "entries": [
                {"subject": "6602 管理费用", "debit": 5000, "credit": 0},
                {"subject": "1002 银行存款", "debit": 0, "credit": 5000},
            ],
        })
        voucher = assert_ok(create_resp, expected_status=201)["voucher"]
        vid = voucher["id"]
        assert voucher["status"] == "草稿"

    with allure.step("2. 草稿禁止直接过账"):
        assert_error(voucher_api.post(vid), expected_status=400, contains_msg="先审核")

    with allure.step("3. 审核 → 反审核 → 再次审核 → 过账"):
        assert assert_ok(voucher_api.audit(vid))["voucher"]["status"] == "已审核"
        assert assert_ok(voucher_api.unaudit(vid))["voucher"]["status"] == "草稿"
        assert assert_ok(voucher_api.audit(vid))["voucher"]["status"] == "已审核"
        assert assert_ok(voucher_api.post(vid))["voucher"]["status"] == "已过账"

    with allure.step("4. 已过账凭证禁止直接作废"):
        assert_error(voucher_api.void(vid), expected_status=400, contains_msg="不可直接作废")
