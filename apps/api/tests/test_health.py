from xiaosu_api.main import create_app


def test_app_registers_health_and_mock_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/health" in paths
    assert "/api/employee/{emp_id}" in paths
    assert "/api/orders/summary" in paths
    assert "/api/documents" in paths
    assert "/api/chat" in paths
    assert "/api/agent" in paths
    assert "/api/im/status" in paths
    assert "/api/im/feishu/webhook" in paths
    assert "/api/admin/dashboard" in paths
