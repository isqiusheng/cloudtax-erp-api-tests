# CloudTax ERP 接口自动化测试项目

基于 `Pytest + Requests + Allure + Docker + Jenkins` 构建的独立接口自动化测试仓库，与待测项目 `cloudtax-erp` 完全解耦。

- 4 条核心冒烟（`smoke`）+ 8 条财税业务回归（`regression`）
- 覆盖：`Decimal` 浮点精度、借贷平衡校验、凭证状态机、数电票算税四舍五入、进项认证抵扣、一键生凭证、红冲、申报防重
- 数据隔离：每条写操作用例使用独立会计期间，支持无限次幂等回归
