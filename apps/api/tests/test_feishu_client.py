import httpx

from xiaosu_api.feishu_client import FeishuClient


def test_feishu_client_reply_text_posts_to_reply_api(monkeypatch):
    calls: list[dict] = []

    def fake_post(self, url, headers=None, json=None):
        calls.append({"url": url, "headers": headers or {}, "json": json or {}})
        if url.endswith("/tenant_access_token/internal"):
            return httpx.Response(
                status_code=200,
                request=httpx.Request("POST", url),
                json={"tenant_access_token": "tenant-token"},
            )
        return httpx.Response(
            status_code=200,
            request=httpx.Request("POST", url),
            json={"code": 0, "msg": "ok"},
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    client = FeishuClient(app_id="cli_xxx", app_secret="secret", base_url="https://open.feishu.cn")

    result = client.reply_text("om_001", "你好")

    assert result == {"code": 0, "msg": "ok"}
    assert calls[0]["json"] == {"app_id": "cli_xxx", "app_secret": "secret"}
    assert calls[1]["url"] == "https://open.feishu.cn/open-apis/im/v1/messages/om_001/reply"
    assert calls[1]["headers"]["Authorization"] == "Bearer tenant-token"
    assert calls[1]["json"]["msg_type"] == "text"


def test_feishu_client_without_credentials_returns_unsent() -> None:
    client = FeishuClient(app_id="", app_secret="")

    result = client.reply_text("om_001", "你好")

    assert result["sent"] is False
