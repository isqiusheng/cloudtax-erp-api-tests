import os
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False

VALID_PHONE = os.getenv("API_USER_PHONE", "13800138000")
VALID_PWD = os.getenv("API_USER_PWD", "test123456")
VALID_TOKEN = "demo-token-2026"

PRODUCTS = [
    {"id": 1, "name": "机械键盘", "price": 299},
    {"id": 2, "name": "无线鼠标", "price": 129},
]
ORDERS = {}
NEXT_ORDER_ID = 1001

INDEX_HTML = """<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>迷你商城 API 演示站</title></head>
<body style="font-family:sans-serif;max-width:680px;margin:40px auto;line-height:1.8;">
  <h1>迷你商城 API 演示站（运行中）</h1>
  <p>专用于 Jenkins + Docker + Pytest + Allure 接口自动化 CI/CD 实战。</p>
  <ul>
    <li><code>GET /health</code> — 健康检查</li>
    <li><code>POST /api/login</code> — 用户登录获取 Token</li>
    <li><code>GET /api/products</code> — 商品列表</li>
    <li><code>POST /api/orders</code> — 创建订单（需 Bearer Token）</li>
    <li><code>GET /api/orders/&lt;id&gt;</code> — 查询订单（需 Bearer Token）</li>
  </ul>
  <button onclick="fetch('/api/products').then(r=>r.json()).then(d=>document.getElementById('out').textContent=JSON.stringify(d,null,2))">点我试调 /api/products</button>
  <pre id="out" style="background:#f5f5f5;padding:12px;border-radius:6px;"></pre>
</body>
</html>"""


def is_authorized():
    return request.headers.get("Authorization") == f"Bearer {VALID_TOKEN}"


@app.get("/")
def index():
    return INDEX_HTML


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/login")
def login():
    body = request.get_json(silent=True) or {}
    if body.get("phone") == VALID_PHONE and body.get("password") == VALID_PWD:
        return jsonify({"code": 0, "msg": "ok", "token": VALID_TOKEN, "phone": VALID_PHONE})
    return jsonify({"code": 401, "msg": "手机号或密码错误"}), 401


@app.get("/api/products")
def list_products():
    return jsonify({"code": 0, "items": PRODUCTS})


@app.post("/api/orders")
def create_order():
    global NEXT_ORDER_ID
    if not is_authorized():
        return jsonify({"code": 401, "msg": "未登录或 Token 无效"}), 401

    body = request.get_json(silent=True) or {}
    product_id = body.get("product_id")
    quantity = body.get("quantity")

    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        return jsonify({"code": 404, "msg": "商品不存在"}), 404
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        return jsonify({"code": 400, "msg": "购买数量必须为正整数"}), 400

    order = {
        "order_id": NEXT_ORDER_ID,
        "product_id": product["id"],
        "product_name": product["name"],
        "unit_price": product["price"],
        "quantity": quantity,
        "total_amount": product["price"] * quantity,
    }
    ORDERS[NEXT_ORDER_ID] = order
    NEXT_ORDER_ID += 1
    return jsonify({"code": 0, "order": order}), 201


@app.get("/api/orders/<int:order_id>")
def get_order(order_id):
    if not is_authorized():
        return jsonify({"code": 401, "msg": "未登录或 Token 无效"}), 401
    order = ORDERS.get(order_id)
    if not order:
        return jsonify({"code": 404, "msg": "订单不存在"}), 404
    return jsonify({"code": 0, "order": order})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
