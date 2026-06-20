import json
from functools import lru_cache
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from xiaosu_api.schemas import AttendanceRecord, Employee, Order, OrderSummary

T = TypeVar("T", bound=BaseModel)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _load_json(name: str) -> list[dict]:
    path = _project_root() / "mock_data" / name
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError(f"{name} must contain a JSON array")
    return data


def _load_models(name: str, model: type[T]) -> list[T]:
    return [model.model_validate(item) for item in _load_json(name)]


@lru_cache
def list_employees() -> list[Employee]:
    return _load_models("employees.json", Employee)


@lru_cache
def list_attendance() -> list[AttendanceRecord]:
    return _load_models("attendance.json", AttendanceRecord)


@lru_cache
def list_orders() -> list[Order]:
    return _load_models("orders.json", Order)


def find_employee(emp_id: str) -> Employee | None:
    return next((employee for employee in list_employees() if employee.id == emp_id), None)


def summarize_orders(orders: list[Order]) -> OrderSummary:
    refunded = sum(order.amount for order in orders if order.status == "refunded")
    pending = sum(order.amount for order in orders if order.status == "pending")
    paid = sum(order.amount for order in orders if order.status == "paid")
    gross = sum(order.amount for order in orders)
    return OrderSummary(
        count=len(orders),
        gross_amount=round(gross, 2),
        paid_amount=round(paid, 2),
        refunded_amount=round(refunded, 2),
        pending_amount=round(pending, 2),
    )
