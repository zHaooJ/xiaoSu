from fastapi import APIRouter

from xiaosu_api.agent_service import agent_service
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import AgentRequest, AgentResponse, ToolCallRecord

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("", response_model=AgentResponse)
def agent_chat(request: AgentRequest) -> AgentResponse:
    return agent_service.answer(request)


@router.get("/tool-calls", response_model=list[ToolCallRecord])
def list_tool_calls() -> list[ToolCallRecord]:
    return tool_call_log.list()
