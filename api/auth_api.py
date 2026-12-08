from common.api_client import ApiClient


class AuthApi:
    def __init__(self, client: ApiClient):
        self.client = client

    def health(self):
        return self.client.request("GET", "/health", auth=False)

    def login(self, phone: str, password: str):
        return self.client.request(
            "POST", "/api/login", auth=False, json={"phone": phone, "password": password}
        )
