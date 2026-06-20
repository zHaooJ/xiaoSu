from starlette.middleware.cors import CORSMiddleware

from xiaosu_api.main import _parse_cors_origins, create_app


def test_cors_middleware_is_registered() -> None:
    app = create_app()

    assert any(middleware.cls is CORSMiddleware for middleware in app.user_middleware)


def test_cors_origin_parser() -> None:
    assert _parse_cors_origins("http://127.0.0.1:3020, http://localhost:3020") == [
        "http://127.0.0.1:3020",
        "http://localhost:3020",
    ]
