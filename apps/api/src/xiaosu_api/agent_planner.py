import re
from typing import Protocol

from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.config import get_settings
from xiaosu_api.llm import OpenAICompatibleLLM
from xiaosu_api.tool_schemas import ToolPlan


class AgentPlanner(Protocol):
    def plan(self, message: str, user_id: str, conversation_id: str) -> ToolPlan:
        ...


class MockAgentPlanner:
    def plan(self, message: str, user_id: str, conversation_id: str) -> ToolPlan:
        emp_id = _extract_employee_id(message) or _last_employee_id(user_id, conversation_id)
        if emp_id and any(term in message for term in ["上班", "出勤", "考勤", "来上班"]):
            return ToolPlan(
                tool_name="get_attendance",
                arguments={"emp_id": emp_id},
                reason="用户询问员工考勤",
            )
        if emp_id and any(term in message for term in ["部门", "员工", "是谁", "信息"]):
            return ToolPlan(
                tool_name="get_employee",
                arguments={"emp_id": emp_id},
                reason="用户询问员工基础信息",
            )
        if any(term in message for term in ["订单", "销售额"]) or (
            "销售" in message and "目标" not in message
        ):
            return ToolPlan(
                tool_name="summarize_orders",
                arguments={},
                reason="用户询问订单或销售汇总",
            )
        if any(term in message for term in ["几点", "时间", "现在"]):
            return ToolPlan(tool_name="current_time", reason="用户询问当前时间")
        if _looks_like_math(message):
            return ToolPlan(
                tool_name="calculator",
                arguments={"expression": message},
                reason="用户输入了算术表达式",
            )
        return ToolPlan(tool_name="document_search", reason="默认回退到文档问答")


class OpenAIToolPlanner:
    def __init__(self, llm: OpenAICompatibleLLM | None = None) -> None:
        settings = get_settings()
        self.llm = llm or OpenAICompatibleLLM(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )

    def plan(self, message: str, user_id: str, conversation_id: str) -> ToolPlan:
        history = chat_memory.get_history(user_id, conversation_id)
        return self.llm.plan_tool(message, history)


def create_agent_planner() -> AgentPlanner:
    settings = get_settings()
    if settings.agent_planner == "llm" and settings.llm_provider == "openai_compatible":
        return OpenAIToolPlanner()
    return MockAgentPlanner()


def _extract_employee_id(message: str) -> str | None:
    match = re.search(r"(?:员工\s*)?(\d{3})", message)
    return match.group(1) if match else None


def _last_employee_id(user_id: str, conversation_id: str) -> str | None:
    history = chat_memory.get_history(user_id, conversation_id)
    for item in reversed(history):
        found = _extract_employee_id(item.content)
        if found:
            return found
    return None


def _looks_like_math(message: str) -> bool:
    stripped = message.strip()
    return bool(re.fullmatch(r"[0-9+\-*/(). ]{3,}", stripped))
