from pathlib import Path

from xiaosu_api.config import get_settings
from xiaosu_api.main import create_app


def test_request_log_written_to_logs_dir(tmp_path: Path, monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("LOG_DIR", str(tmp_path))

    create_app()

    log_path = tmp_path / "api.log"
    assert log_path.exists()
    text = log_path.read_text(encoding="utf-8")
    assert "api_started" in text
    get_settings.cache_clear()
