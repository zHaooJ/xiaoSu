from datetime import date

from fastapi import APIRouter, HTTPException, Query

from xiaosu_api.mock_store import (
    find_employee,
    list_attendance,
    list_employees,
    list_orders,
    summarize_orders,
)
from xiaosu_api.schemas import AttendanceRecord, Employee, Order, OrderSummary

router = APIRouter(prefix="/api", tags=["mock-internal-api"])


@router.get("/employees", response_model=list[Employee])
def get_employees(dept: str | None = None, status: str | None = None) -> list[Employee]:
    employees = list_employees()
    if dept:
        employees = [employee for employee in employees if employee.dept == dept]
    if status:
        employees = [employee for employee in employees if employee.status == status]
    return employees


@router.get("/employee/{emp_id}", response_model=Employee)
def get_employee(emp_id: str) -> Employee:
    employee = find_employee(emp_id)
    if employee is None:
        raise HTTPException(status_code=404, detail=f"Employee {emp_id} not found")
    return employee


@router.get("/attendance", response_model=list[AttendanceRecord])
def get_attendance(
    emp_id: str | None = None,
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    status: str | None = None,
) -> list[AttendanceRecord]:
    records = list_attendance()
    if emp_id:
        records = [record for record in records if record.emp_id == emp_id]
    if date_from:
        records = [record for record in records if record.date >= date_from]
    if date_to:
        records = [record for record in records if record.date <= date_to]
    if status:
        records = [record for record in records if record.status == status]
    return records


@router.get("/orders", response_model=list[Order])
def get_orders(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    status: str | None = None,
    customer: str | None = None,
) -> list[Order]:
    orders = list_orders()
    if date_from:
        orders = [order for order in orders if order.date >= date_from]
    if date_to:
        orders = [order for order in orders if order.date <= date_to]
    if status:
        orders = [order for order in orders if order.status == status]
    if customer:
        orders = [order for order in orders if order.customer == customer]
    return orders


@router.get("/orders/summary", response_model=OrderSummary)
def get_order_summary(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
) -> OrderSummary:
    orders = get_orders(date_from=date_from, date_to=date_to)
    return summarize_orders(orders)
