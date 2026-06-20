from typing import Protocol

import httpx

from xiaosu_api.chat_schemas import Citation, ChatMessage
from xiaosu_api.config import get_settings
from xiaosu_api.tool_schemas import ToolPlan


class LLMProvider(Protocol):
    def generate_answer(
        self,
        question: str,
        citations: list[Citation],
        history: list[ChatMessage],
    ) -> str:
        ...


class MockLLM:
    def generate_answer(
        self,
        question: str,
        citations: list[Citation],
        history: list[ChatMessage],
    ) -> str:
        if not citations:
            return "文档里没有找到相关信息，我不能编造答案。"

        context_hint = ""
        if _is_follow_up(question) and history:
            previous = next((item for item in reversed(history) if item.role == "assistant"), None)
            if previous:
                context_hint = f"结合上一轮回答，{previous.content[:80]}。"

        source = citations[0]
        answer = f"{context_hint}根据《{source.filename}》第 {source.position + 1} 段：{source.text}"
        if not answer.endswith("。"):
            answer += "。"
        return answer


class OpenAICompatibleLLM:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: int = 30,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate_answer(
        self,
        question: str,
        citations: list[Citation],
        history: list[ChatMessage],
    ) -> str:
        if not self.api_key or not self.base_url or not self.model:
            raise ValueError("LLM API key, base URL, and model must be configured")
        messages = _build_messages(question, citations, history)
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def plan_tool(self, question: str, history: list[ChatMessage]) -> ToolPlan:
        if not self.api_key or not self.base_url or not self.model:
            raise ValueError("LLM API key, base URL, and model must be configured")
        payload = {
            "model": self.model,
            "messages": _build_tool_planning_messages(question, history),
            "tools": _tool_schemas(),
            "tool_choice": "auto",
            "temperature": 0,
        }
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
        message = response.json()["choices"][0]["message"]
        calls = message.get("tool_calls") or []
        if not calls:
            return ToolPlan(tool_name="document_search", reason="模型未选择工具，回退文档检索")
        call = calls[0]
        function = call.get("function", {})
        name = function.get("name", "document_search")
        arguments = _parse_json_object(function.get("arguments", "{}"))
        return ToolPlan(tool_name=name, arguments=arguments, reason="LLM tool calling")


def create_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "openai_compatible":
        return OpenAICompatibleLLM(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    return MockLLM()


def estimate_token_usage(text: str) -> int:
    return max(1, len(text) // 2)


def _build_messages(
    question: str,
    citations: list[Citation],
    history: list[ChatMessage],
) -> list[dict[str, str]]:
    system = (
        "你是公司内部 AI 助手小苏。只能基于给定引用和工具结果回答。"
        "如果资料不足，明确说文档里没有找到，不要编造。"
    )
    context = "\n\n".join(
        f"[{index + 1}] 文件：{item.filename}，段落：{item.position + 1}\n{item.text}"
        for index, item in enumerate(citations)
    )
    history_messages = [
        {"role": item.role, "content": item.content}
        for item in history[-6:]
        if item.role in {"user", "assistant"}
    ]
    return [
        {"role": "system", "content": system},
        *history_messages,
        {
            "role": "user",
            "content": f"问题：{question}\n\n引用材料：\n{context or '无'}",
        },
    ]


def _build_tool_planning_messages(question: str, history: list[ChatMessage]) -> list[dict[str, str]]:
    system = (
        "你是公司内部 AI 助手小苏的工具规划器。"
        "请根据用户问题选择一个最合适的工具。"
        "如果问题适合查公司制度或知识库，选择 document_search。"
        "如果是员工信息，选择 get_employee。"
        "如果是考勤，选择 get_attendance。"
        "如果是订单或销售额汇总，选择 summarize_orders。"
        "如果问当前时间，选择 current_time。"
        "如果是简单算术，选择 calculator。"
        "多轮追问时可参考历史消息中的员工 ID。"
    )
    history_text = "\n".join(f"{item.role}: {item.content}" for item in history[-6:])
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"历史：\n{history_text or '无'}\n\n当前问题：{question}"},
    ]


def _tool_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": "get_employee",
                "description": "查询员工基础信息，例如部门、姓名、职级、岗位。",
                "parameters": {
                    "type": "object",
                    "properties": {"emp_id": {"type": "string", "description": "员工 ID，例如 001"}},
                    "required": ["emp_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_attendance",
                "description": "查询员工考勤记录和上班天数。",
                "parameters": {
                    "type": "object",
                    "properties": {"emp_id": {"type": "string", "description": "员工 ID，例如 001"}},
                    "required": ["emp_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "summarize_orders",
                "description": "汇总订单数量和金额，适合订单、销售额问题。",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "current_time",
                "description": "获取当前时间。",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "calculator",
                "description": "计算简单算术表达式。",
                "parameters": {
                    "type": "object",
                    "properties": {"expression": {"type": "string"}},
                    "required": ["expression"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "document_search",
                "description": "查询公司制度、员工手册、FAQ 等知识库。",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]


def _parse_json_object(raw: str) -> dict:
    import json

    try:
        parsed = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _is_follow_up(question: str) -> bool:
    return any(term in question for term in ["再", "详细", "换种", "继续", "它", "这个", "刚才"])
