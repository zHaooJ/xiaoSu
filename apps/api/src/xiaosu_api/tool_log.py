from xiaosu_api.tool_schemas import ToolCallRecord


class ToolCallLog:
    def __init__(self) -> None:
        self._records: list[ToolCallRecord] = []

    def add(self, record: ToolCallRecord) -> None:
        self._records.append(record)

    def list(self) -> list[ToolCallRecord]:
        return list(self._records)

    def reset(self) -> None:
        self._records.clear()


tool_call_log = ToolCallLog()
