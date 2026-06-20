from datetime import date
from typing import Literal

from pydantic import BaseModel


class Employee(BaseModel):
    id: str
    name: str
    dept: str
    level: str
    title: str
    status: Literal["active", "inactive"]


class AttendanceRecord(BaseModel):
    emp_id: str
    date: date
    check_in: str | None
    check_out: str | None
    status: Literal["present", "late", "overtime", "absent", "leave", "inactive"]


class Order(BaseModel):
    id: str
    amount: float
    date: date
    customer: str
    status: Literal["paid", "pending", "refunded"]


class OrderSummary(BaseModel):
    count: int
    gross_amount: float
    paid_amount: float
    refunded_amount: float
    pending_amount: float
