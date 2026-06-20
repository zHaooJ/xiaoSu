import json
from functools import cached_property

import httpx


class FeishuClient:
    def __init__(
        self,
        app_id: str,
        app_secret: str,
        base_url: str = "https://open.feishu.cn",
        timeout_seconds: int = 10,
    ) -> None:
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def configured(self) -> bool:
        return bool(self.app_id and self.app_secret)

    def reply_text(self, message_id: str, text: str) -> dict:
        if not self.configured():
            return {"sent": False, "reason": "feishu credentials are not configured"}
        if not message_id:
            return {"sent": False, "reason": "message_id is missing"}
        url = f"{self.base_url}/open-apis/im/v1/messages/{message_id}/reply"
        payload = {
            "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False),
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                url,
                headers={"Authorization": f"Bearer {self.tenant_access_token}"},
                json=payload,
            )
            response.raise_for_status()
        return response.json()

    @cached_property
    def tenant_access_token(self) -> str:
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                url,
                json={"app_id": self.app_id, "app_secret": self.app_secret},
            )
            response.raise_for_status()
        data = response.json()
        token = data.get("tenant_access_token")
        if not token:
            raise RuntimeError(f"Failed to get tenant_access_token: {data}")
        return str(token)
