from fastapi import APIRouter

from xiaosu_api.im_schemas import ImStatus
from xiaosu_api.im_service import im_service

router = APIRouter(prefix="/api/im", tags=["im"])


@router.get("/status", response_model=ImStatus)
def get_im_status() -> ImStatus:
    return im_service.status()


@router.post("/dingtalk/webhook")
def dingtalk_webhook(payload: dict) -> dict:
    reply = im_service.handle_dingtalk_event(payload)
    return reply.raw


@router.post("/feishu/webhook")
def feishu_webhook(payload: dict) -> dict:
    return im_service.handle_feishu_event(payload)
