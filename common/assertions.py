from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import jsonschema
from common.data_loader import load_yaml


def _to_money(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def assert_status(resp, expected_status: int):
    assert resp.status_code == expected_status, (
        f"HTTP 状态码不符：期望 {expected_status}，实际 {resp.status_code} "
        f"| {resp.request.method} {resp.url} | 响应：{resp.text}"
    )


def assert_max_time(resp, max_seconds: float):
    elapsed = resp.elapsed.total_seconds()
    assert elapsed <= max_seconds, (
        f"接口响应耗时超标：实际 {elapsed:.3f}s > 阈值 {max_seconds}s | {resp.url}"
    )


def assert_ok(resp, expected_status: int = 200, expected_code: int = 0, max_seconds: float = None):
    assert_status(resp, expected_status)
    if max_seconds is not None:
        assert_max_time(resp, max_seconds)
    data = resp.json()
    if expected_code is not None:
        assert data.get("code") == expected_code, (
            f"业务码不符：期望 {expected_code}，实际 {data.get('code')} | 响应：{resp.text}"
        )
    return data


def assert_error(resp, expected_status: int, contains_msg=None, expected_code: int = None):
    assert_status(resp, expected_status)
    data = resp.json()
    if expected_code is not None:
        assert data.get("code") == expected_code, (
            f"错误业务码不符：期望 {expected_code}，实际 {data.get('code')} | 响应：{resp.text}"
        )
    if contains_msg:
        keywords = [contains_msg] if isinstance(contains_msg, str) else list(contains_msg)
        msg = str(data.get("msg", ""))
        missing = [kw for kw in keywords if kw not in msg]
        assert not missing, f"错误提示缺少关键字 {missing} | 实际 msg='{msg}' | 响应：{resp.text}"
    return data


def assert_schema(instance, schema_name: str):
    schemas = load_yaml("data/schemas.yaml")
    assert schema_name in schemas, f"未在 data/schemas.yaml 中找到契约：{schema_name}"
    try:
        jsonschema.validate(instance=instance, schema=schemas[schema_name])
    except jsonschema.ValidationError as err:
        path = ".".join(str(p) for p in err.absolute_path) or "<root>"
        raise AssertionError(
            f"JSON Schema [{schema_name}] 校验失败 | 字段={path} | 原因={err.message}"
        ) from err


def assert_fields_diff(actual: dict, expected: dict, money_fields=()):
    money_set = set(money_fields)
    diffs = []
    for key, exp_val in expected.items():
        if key not in actual:
            diffs.append(f"  - {key}: 缺少字段（期望={exp_val!r}）")
            continue
        act_val = actual[key]
        if key in money_set:
            try:
                if _to_money(act_val) != _to_money(exp_val):
                    diffs.append(f"  - {key}: 实际={_to_money(act_val)} != 期望={_to_money(exp_val)}")
            except (InvalidOperation, ValueError):
                diffs.append(f"  - {key}: 金额格式非法 实际={act_val!r}，期望={exp_val!r}")
        elif act_val != exp_val:
            diffs.append(f"  - {key}: 实际={act_val!r} != 期望={exp_val!r}")
    assert not diffs, "多字段批量断言发现以下差异：\n" + "\n".join(diffs)
