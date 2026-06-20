import httpx
import pytest

from xiaosu_api.chat_schemas import Citation
from xiaosu_api.llm import MockLLM, OpenAICompatibleLLM


def test_mock_llm_answers_with_citation() -> None:
    citation = Citation(
        document_id="doc1",
        chunk_id="chunk1",
        filename="员工手册.md",
        position=0,
        text="员工每年享有 10 天年假。",
    )

    answer = MockLLM().generate_answer("员工每年有几天年假？", [citation], [])

    assert "员工手册.md" in answer
    assert "10 天年假" in answer


def test_openai_compatible_llm_requires_config() -> None:
    provider = OpenAICompatibleLLM(api_key="", base_url="", model="")

    with pytest.raises(ValueError):
        provider.generate_answer("问题", [], [])


def test_openai_compatible_llm_calls_chat_completions(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}

    def fake_post(self, url, headers, json):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return httpx.Response(
            status_code=200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": "这是模型回答。"}}]},
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = OpenAICompatibleLLM(
        api_key="sk-test",
        base_url="https://llm.example.com/v1",
        model="test-model",
    )

    answer = provider.generate_answer("现在怎么报销？", [], [])

    assert answer == "这是模型回答。"
    assert captured["url"] == "https://llm.example.com/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer sk-test"
    assert captured["json"]["model"] == "test-model"


def test_openai_compatible_llm_plans_tool_call(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}

    def fake_post(self, url, headers, json):
        captured["json"] = json
        return httpx.Response(
            status_code=200,
            request=httpx.Request("POST", url),
            json={
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "type": "function",
                                    "function": {
                                        "name": "get_employee",
                                        "arguments": "{\"emp_id\":\"001\"}",
                                    },
                                }
                            ]
                        }
                    }
                ]
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = OpenAICompatibleLLM(
        api_key="sk-test",
        base_url="https://llm.example.com/v1",
        model="test-model",
    )

    plan = provider.plan_tool("员工 001 是哪个部门的？", [])

    assert plan.tool_name == "get_employee"
    assert plan.arguments == {"emp_id": "001"}
    assert captured["json"]["tool_choice"] == "auto"
    assert {tool["function"]["name"] for tool in captured["json"]["tools"]} >= {
        "get_employee",
        "document_search",
    }


def test_openai_compatible_llm_plans_document_search_when_no_tool_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_post(self, url, headers, json):
        return httpx.Response(
            status_code=200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": "use docs"}}]},
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    provider = OpenAICompatibleLLM(
        api_key="sk-test",
        base_url="https://llm.example.com/v1",
        model="test-model",
    )

    plan = provider.plan_tool("年假有几天？", [])

    assert plan.tool_name == "document_search"
