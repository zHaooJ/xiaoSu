from datetime import datetime, timezone
from typing import Any, Callable

from xiaosu_api.mock_store import find_employee, list_attendance, list_orders, summarize_orders


ToolFn = Callable[[dict[str, Any]], Any]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolFn] = {}

    def register(self, name: str, fn: ToolFn) -> None:
        self._tools[name] = fn

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        if name not in self._tools:
            raise KeyError(f"Unknown tool: {name}")
        return self._tools[name](arguments)

    def names(self) -> list[str]:
        return sorted(self._tools)


def create_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register("get_employee", _get_employee)
    registry.register("get_attendance", _get_attendance)
    registry.register("summarize_orders", _summarize_orders)
    registry.register("current_time", _current_time)
    registry.register("calculator", _calculator)
    return registry


def _get_employee(arguments: dict[str, Any]) -> dict[str, Any]:
    emp_id = str(arguments.get("emp_id", ""))
    employee = find_employee(emp_id)
    if employee is None:
        return {"found": False, "emp_id": emp_id}
    return {"found": True, **employee.model_dump(mode="json")}


def _get_attendance(arguments: dict[str, Any]) -> dict[str, Any]:
    emp_id = str(arguments.get("emp_id", ""))
    records = [record for record in list_attendance() if record.emp_id == emp_id]
    present_count = sum(1 for record in records if record.status in {"present", "late", "overtime"})
    return {
        "emp_id": emp_id,
        "records": [record.model_dump(mode="json") for record in records],
        "present_days": present_count,
    }


def _summarize_orders(arguments: dict[str, Any]) -> dict[str, Any]:
    status = arguments.get("status")
    orders = list_orders()
    if status:
        orders = [order for order in orders if order.status == status]
    summary = summarize_orders(orders)
    return summary.model_dump(mode="json")


def _current_time(arguments: dict[str, Any]) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    return {"timezone": "UTC", "iso": now.isoformat()}


def _calculator(arguments: dict[str, Any]) -> dict[str, float]:
    expression = str(arguments.get("expression", ""))
    allowed = set("0123456789+-*/(). ")
    if not expression or any(char not in allowed for char in expression):
        raise ValueError("Only simple arithmetic expressions are supported")
    return {"result": float(eval(expression, {"__builtins__": {}}, {}))}
