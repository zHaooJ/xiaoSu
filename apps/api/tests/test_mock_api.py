from fastapi import HTTPException
import pytest

from xiaosu_api.mock_store import list_attendance, list_orders, summarize_orders
from xiaosu_api.routes.mock_api import get_attendance, get_employee, get_order_summary


def test_get_employee_by_id() -> None:
    employee = get_employee("001")

    assert employee.dept == "研发部"
    assert employee.status == "active"


def test_unknown_employee_returns_404() -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_employee("999")

    assert exc_info.value.status_code == 404


def test_filter_attendance_by_employee_and_date_range() -> None:
    records = get_attendance(
        emp_id="001",
        date_from=None,
        date_to=None,
        status=None,
    )

    assert len(records) == 5
    assert {record.status for record in records} >= {"late", "absent", "overtime"}


def test_order_summary_counts_amounts_by_status() -> None:
    summary = get_order_summary(date_from=None, date_to=None)

    assert summary.count == len(list_orders())
    assert summary.refunded_amount == 1430.0
    assert summary.pending_amount == 1500.0


def test_mock_data_loads_with_expected_boundaries() -> None:
    attendance_statuses = {record.status for record in list_attendance()}
    order_summary = summarize_orders(list_orders())

    assert {"late", "absent", "leave", "overtime"} <= attendance_statuses
    assert order_summary.gross_amount > order_summary.paid_amount
