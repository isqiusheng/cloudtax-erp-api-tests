# CloudTax ERP 接口自动化测试框架

基于 **Python + Pytest + Requests + PyYAML + JSON Schema + Allure + Docker + Jenkins** 构建的独立接口自动化测试项目，与待测业财税系统 [`cloudtax-erp`](https://github.com/isqiusheng/cloudtax-erp) 完全分库解耦。

## CI/CD 联动架构

```text
[cloudtax-erp 仓库]                             [cloudtax-erp-api-tests 仓库]
  Jenkins: cloudtax-erp-deploy                    Jenkins: cloudtax-erp-api-tests
    1. 构建并启动 cloudtax-erp-test                 1. 构建 erp-api-test 镜像（分层缓存）
    2. /health 健康检查                             2. 加入共享网络 erp-test-net（内置 DNS）
    3. 触发下游测试 (wait + propagate 门禁) ──────▶ 3. 冒烟(4条) → 全量回归(24条)
                                                    4. Allure 报告 + 钉钉战报推送 + 清理
```

## 目录分层

```text
cloudtax-erp-api-tests/
├── config/
│   └── env.yaml               多环境配置（local / dev / test / staging）
├── common/
│   ├── api_client.py          requests.Session 连接池复用、鉴权注入、脱敏、日志、Allure 附件
│   ├── assertions.py          统一断言（状态码/耗时/业务码/错误文案/Decimal/多字段 Diff/Schema）
│   └── data_loader.py         YAML 加载器（lru_cache 缓存）
├── api/
│   ├── auth_api.py            健康检查与认证接口封装
│   ├── voucher_api.py         记账凭证接口封装
│   └── invoice_tax_api.py     发票与税务申报接口封装
├── data/
│   ├── voucher_cases.yaml     记账凭证数据驱动用例（7 组）
│   ├── invoice_cases.yaml     数电票算税与异常数据驱动用例（11 组）
│   └── schemas.yaml           响应 JSON Schema 契约定义
├── tests/
│   ├── conftest.py            --env 参数、Session 级客户端复用与 yield 清理、独立期间隔离
│   ├── test_auth_health.py    健康检查与登录认证（3 条）
│   ├── test_vouchers.py       记账凭证：鉴权 / DDT / 状态机闭环（10 条）
│   └── test_invoices_tax.py   发票与税务：税表契约 / 算税 DDT / 生凭证 / 认证 / 申报（15 条）
├── scripts/
│   └── notify_dingtalk.py     解析 allure-raw 统计通过率，支持关键词 & HMAC-SHA256 加签推钉钉
├── pytest.ini                 实时日志、pythonpath、严格标签校验
├── requirements.txt           精确锁定依赖版本
├── Dockerfile                 依赖与代码分层打包
└── Jenkinsfile                声明式流水线（含公共执行函数、Allure、钉钉通知）
```

## 核心特性

- **6 层高复用架构**：配置、客户端/断言、API 对象、YAML 数据/契约、用例、通知脚本完全解耦。
- **连接池与日志**：基于 `requests.Session()` 复用 TCP 连接，控制台实时输出请求路径、状态码与耗时。
- **5 层断言体系**：HTTP 状态码与耗时 → 业务码与错误文案 → JSON Schema 契约 → `Decimal` 精确金额与多字段全量 Diff → 状态机与跨接口一致性。
- **数据隔离与幂等**：写操作用例通过 `uuid` 生成独立虚拟会计期间，重复执行无脏数据污染。
- **安全规范**：测试账号、GitHub Token、钉钉 Webhook 统一托管于 Jenkins Credentials，密码在日志与 Allure 附件中自动脱敏为 `****`。

## 用例覆盖（共 28 条）

- **`smoke` 冒烟（4 条）**：健康检查、正常登录、凭证列表、增值税申报汇总（含耗时与 Schema 校验）
- **`regression` 回归（24 条）**：错密码拦截、未登录鉴权、凭证 `Decimal(0.10+0.20==0.30)` 精度与 5 类异常拦截、凭证审批状态机、6 档税率 `ROUND_HALF_UP` 四舍五入算税、5 类发票异常拦截、一键生凭证防重与红冲、进项认证扣税及附加税费全量 Diff、申报回执与防重

## 运行方式

### 1. 本地运行（连接本地 `127.0.0.1:5001`）

```bash
pip install -r requirements.txt
pytest --env=local
pytest --env=local -m smoke
```

### 2. Docker 运行

```bash
docker build -t erp-api-test:latest .
docker run --rm --network erp-test-net erp-api-test:latest python -m pytest --env=test
```

### 3. Jenkins 参数化构建

| 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `ENV` | `test` | 目标环境（读取 `config/env.yaml`） |
| `BASE_URL` | 空 | 可选覆盖地址（优先级高于 `ENV`） |
| `MARKER` | `smoke or regression` | `smoke`(4条) / `smoke or regression`(28条) / `regression`(24条) |
| `NOTIFY_ON_FAIL_ONLY` | `false` | 勾选后仅失败时推送钉钉，默认成败均推 |

### Jenkins 凭据清单（`Secret text`）

- `user-center-phone`：测试账号手机号
- `user-center-password`：测试账号密码
- `dingtalk-webhook`：钉钉群机器人 Webhook URL（可选 `dingtalk-secret` 开启加签）

## 效果展示

> 可将运行后的 Allure 报告截图与钉钉机器人战报截图放到 `docs/` 目录后在此引用。
