from typing import Any, Literal

from pydantic import BaseModel, Field


class ImMessage(BaseModel):
    provider: Literal["dingtalk", "feishu"]
    user_id: str
    conversation_id: str
    text: str
    message_id: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class ImReply(BaseModel):
    provider: Literal["dingtalk", "feishu"]
    conversation_id: str
    text: str
    raw: dict[str, Any]


class ImStatus(BaseModel):
    provider: str
    configured: bool
    app_key_present: bool
    app_secret_present: bool
    webhook_token_present: bool
    feishu_app_id_present: bool = False
    feishu_app_secret_present: bool = False
    feishu_verification_token_present: bool = False
