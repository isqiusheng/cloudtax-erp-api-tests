import base64
import hashlib
import hmac
import io
import json
import os
import sys
import tarfile
import time
import urllib.parse
import requests


def sign_url(webhook: str, secret: str) -> str:
    if not secret:
        return webhook
    ts = str(round(time.time() * 1000))
    to_sign = f"{ts}\n{secret}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), to_sign, digestmod=hashlib.sha256).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(digest))
    sep = "&" if "?" in webhook else "?"
    return f"{webhook}{sep}timestamp={ts}&sign={sign}"


def parse_allure_tar(raw_bytes: bytes):
    counts = {"passed": 0, "failed": 0, "broken": 0, "skipped": 0}
    failed_names = []
    if not raw_bytes:
        return counts, failed_names
    with tarfile.open(fileobj=io.BytesIO(raw_bytes), mode="r:*") as tf:
        for member in tf.getmembers():
            if not (member.isfile() and member.name.endswith("-result.json")):
                continue
            f = tf.extractfile(member)
            if not f:
                continue
            data = json.loads(f.read().decode("utf-8"))
            st = data.get("status", "")
            if st in counts:
                counts[st] += 1
            if st in ("failed", "broken"):
                failed_names.append(data.get("name") or data.get("fullName") or member.name)
    return counts, failed_names


def main():
    webhook = os.getenv("DINGTALK_WEBHOOK", "").strip()
    secret = os.getenv("DINGTALK_SECRET", "").strip()
    if not webhook:
        print("未配置 DINGTALK_WEBHOOK，跳过钉钉通知")
        return

    raw = b"" if sys.stdin.isatty() else sys.stdin.buffer.read()
    counts, failed_names = parse_allure_tar(raw)

    passed = counts["passed"]
    fail_total = counts["failed"] + counts["broken"]
    skipped = counts["skipped"]
    total = passed + fail_total + skipped
    rate = (passed / total * 100.0) if total > 0 else 0.0

    job = os.getenv("JOB_NAME", "cloudtax-erp-api-tests")
    build_no = os.getenv("BUILD_NUMBER", "-")
    build_url = os.getenv("BUILD_URL", "").strip()
    result = os.getenv("BUILD_RESULT", "UNKNOWN")
    marker = os.getenv("TARGET_MARKER", "-")
    duration = os.getenv("BUILD_DURATION", "-")
    report_url = f"{build_url.rstrip('/')}/allure" if build_url else ""

    icon = "✅" if result == "SUCCESS" else ("⚠️" if result == "UNSTABLE" else "❌")
    status_cn = {"SUCCESS": "构建成功", "FAILURE": "构建失败", "UNSTABLE": "存在不稳定用例"}.get(result, result)

    lines = [
        f"### {icon} ERP测试｜接口自动化{status_cn}",
        "",
        f"- **任务名称**：`{job}` `#{build_no}`",
        f"- **执行范围**：`{marker}`",
        f"- **用例统计**：总计 **{total}** ｜ 通过 **{passed}** ｜ 失败 **{fail_total}** ｜ 跳过 **{skipped}**",
        f"- **通过率**：**{rate:.1f}%**",
        f"- **构建耗时**：{duration}",
    ]
    if failed_names:
        lines.append("- **失败用例（前 5 条）**：")
        for name in failed_names[:5]:
            lines.append(f"  - `{name}`")
    if report_url:
        lines.append(f"- **Allure 报告**：[点击查看详情]({report_url})")

    payload = {
        "msgtype": "markdown",
        "markdown": {
            "title": f"ERP测试 {status_cn} #{build_no}（{passed}/{total}）",
            "text": "  \n".join(lines),
        },
        "at": {"isAtAll": False},
    }

    url = sign_url(webhook, secret)
    resp = requests.post(url, json=payload, timeout=10)
    print(f"钉钉推送 HTTP {resp.status_code}，响应：{resp.text}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"钉钉通知异常（已忽略，不影响构建结果）：{exc}")
