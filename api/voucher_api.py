from common.api_client import ApiClient


class VoucherApi:
    def __init__(self, client: ApiClient):
        self.client = client

    def list(self, company: str = "c1", period: str = "2026-12", status: str = None, q: str = None, auth: bool = False):
        params = {"company": company, "period": period}
        if status:
            params["status"] = status
        if q:
            params["q"] = q
        return self.client.request("GET", "/api/vouchers", auth=auth, params=params)

    def create(self, payload: dict, auth: bool = True):
        return self.client.request("POST", "/api/vouchers", auth=auth, json=payload)

    def audit(self, voucher_id: int):
        return self.client.request("POST", f"/api/vouchers/{voucher_id}/audit")

    def unaudit(self, voucher_id: int):
        return self.client.request("POST", f"/api/vouchers/{voucher_id}/unaudit")

    def post(self, voucher_id: int):
        return self.client.request("POST", f"/api/vouchers/{voucher_id}/post")

    def void(self, voucher_id: int):
        return self.client.request("POST", f"/api/vouchers/{voucher_id}/void")
