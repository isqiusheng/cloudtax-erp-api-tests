from common.api_client import ApiClient


class InvoiceApi:
    def __init__(self, client: ApiClient):
        self.client = client

    def list(self, company: str = "c1", period: str = "2026-12", direction: str = None, status: str = None):
        params = {"company": company, "period": period}
        if direction:
            params["direction"] = direction
        if status:
            params["status"] = status
        return self.client.request("GET", "/api/invoices", auth=False, params=params)

    def create(self, payload: dict, auth: bool = True):
        return self.client.request("POST", "/api/invoices", auth=auth, json=payload)

    def certify(self, invoice_id: int):
        return self.client.request("POST", f"/api/invoices/{invoice_id}/certify")

    def generate_voucher(self, invoice_id: int):
        return self.client.request("POST", f"/api/invoices/{invoice_id}/generate-voucher")

    def red_flush(self, invoice_id: int):
        return self.client.request("POST", f"/api/invoices/{invoice_id}/red-flush")


class TaxApi:
    def __init__(self, client: ApiClient):
        self.client = client

    def summary(self, company: str = "c1", period: str = "2026-12"):
        return self.client.request(
            "GET", "/api/tax/summary", auth=False, params={"company": company, "period": period}
        )

    def declare(self, company_id: str, period: str, auth: bool = True):
        return self.client.request(
            "POST", "/api/tax/declare", auth=auth, json={"company_id": company_id, "period": period}
        )
