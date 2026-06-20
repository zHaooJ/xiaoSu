from xiaosu_api.agent_service import AgentService
from xiaosu_api.tool_schemas import AgentRequest, ToolPlan


class FixedPlanner:
    def __init__(self, plan: ToolPlan) -> None:
        self.fixed_plan = plan

    def plan(self, message: str, user_id: str, conversation_id: str) -> ToolPlan:
        return self.fixed_plan


def test_agent_service_accepts_llm_style_planner() -> None:
    planner = FixedPlanner(ToolPlan(tool_name="get_employee", arguments={"emp_id": "001"}, reason="test"))
    service = AgentService(planner=planner)

    response = service.answer(
        AgentRequest(message="员工 001 是哪个部门的？", user_id="u1", conversation_id="c1")
    )

    assert response.used_tools == ["get_employee"]
    assert "研发部" in response.answer
