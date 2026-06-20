from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from xiaosu_api.agent_planner import AgentPlanner, create_agent_planner
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.chat_schemas import ChatRequest
from xiaosu_api.rag_service import rag_service
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import AgentRequest, AgentResponse, ToolCallRecord
from xiaosu_api.tools import ToolRegistry, create_default_registry


class AgentService:
    def __init__(
        self,
        registry: ToolRegistry | None = None,
        planner: AgentPlanner | None = None,
    ) -> None:
        self.registry = registry or create_default_registry()
        self.planner = planner or create_agent_planner()

    def answer(self, request: AgentRequest) -> AgentResponse:
        plan = self.planner.plan(request.message, request.user_id, request.conversation_id)
        if plan.tool_name == "document_search":
            rag_response = rag_service.answer(
                ChatRequest(
                    message=request.message,
                    user_id=request.user_id,
                    conversation_id=request.conversation_id,
                )
            )
            return AgentResponse(
                answer=rag_response.answer,
                status=rag_response.status,
                conversation_id=request.conversation_id,
                used_tools=rag_response.used_tools,
                tool_calls=[],
            )

        chat_memory.add_user_message(request.user_id, request.conversation_id, request.message)
        record = self._execute_tool(request, plan.tool_name, plan.arguments)
        answer = _format_tool_answer(plan.tool_name, record.result)
        status = "answered" if record.success else "error"
        chat_memory.add_assistant_message(request.user_id, request.conversation_id, answer, citations=[])
        return AgentResponse(
            answer=answer,
            status=status,
            conversation_id=request.conversation_id,
            used_tools=[plan.tool_name],
            tool_calls=[record],
        )

    def _execute_tool(self, request: AgentRequest, tool_name: str, arguments: dict) -> ToolCallRecord:
        start = perf_counter()
        success = True
        error = None
        result = None
        try:
            result = self.registry.execute(tool_name, arguments)
        except Exception as exc:
            success = False
            error = str(exc)
            result = {"error": error}
        record = ToolCallRecord(
            id=uuid4().hex,
            conversation_id=request.conversation_id,
            user_id=request.user_id,
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            success=success,
            error=error,
            elapsed_ms=round((perf_counter() - start) * 1000, 3),
            created_at=datetime.now(timezone.utc),
        )
        tool_call_log.add(record)
        return record


agent_service = AgentService()


def _format_tool_answer(tool_name: str, result) -> str:
    if tool_name == "get_employee":
        if not result.get("found"):
            return f"没有找到员工 {result.get('emp_id')}。"
        return f"员工 {result['id']} 是 {result['dept']} 的 {result['name']}，岗位是 {result['title']}。"
    if tool_name == "get_attendance":
        return f"员工 {result['emp_id']} 共有 {result['present_days']} 天有上班记录。"
    if tool_name == "summarize_orders":
        return (
            f"订单共 {result['count']} 笔，已支付金额 {result['paid_amount']}，"
            f"退款金额 {result['refunded_amount']}，待支付金额 {result['pending_amount']}。"
        )
    if tool_name == "current_time":
        return f"当前时间是 {result['iso']}（{result['timezone']}）。"
    if tool_name == "calculator":
        return f"计算结果是 {result['result']}。"
    return str(result)
