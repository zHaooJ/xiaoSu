from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from xiaosu_api.agent_service import agent_service
from xiaosu_api.chat_memory import chat_memory
from xiaosu_api.document_index import index_document, reset_document_index
from xiaosu_api.tool_log import tool_call_log
from xiaosu_api.tool_schemas import AgentRequest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass
class EvalResult:
    case_id: str
    passed: bool
    reasons: list[str]
    answer: str
    status: str
    tools: list[str]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Xiaosu agent eval cases.")
    parser.add_argument(
        "--cases",
        default=str(PROJECT_ROOT / "evals" / "eval_cases.json"),
        help="Path to eval case JSON file.",
    )
    parser.add_argument(
        "--json-output",
        default=str(PROJECT_ROOT / "evals" / "eval_results.json"),
        help="Path to write machine-readable results.",
    )
    args = parser.parse_args()

    with preserve_runtime_data():
        reset_state()
        seed_documents()
        cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
        results = [run_case(case) for case in cases]
    write_results(results, Path(args.json_output))
    print_report(results)
    return 0 if all(result.passed for result in results) else 1


@contextmanager
def preserve_runtime_data():
    data_dir = PROJECT_ROOT / "data"
    index_path = data_dir / "document_index.json"
    upload_dir = data_dir / "uploads"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        backup_index = tmp_dir / "document_index.json"
        backup_uploads = tmp_dir / "uploads"
        if index_path.exists():
            shutil.copy2(index_path, backup_index)
        if upload_dir.exists():
            shutil.copytree(upload_dir, backup_uploads)
        try:
            yield
        finally:
            reset_document_index()
            if backup_index.exists():
                data_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup_index, index_path)
            if backup_uploads.exists():
                upload_dir.mkdir(parents=True, exist_ok=True)
                for path in upload_dir.iterdir():
                    if path.name != ".gitkeep":
                        if path.is_dir():
                            shutil.rmtree(path)
                        else:
                            path.unlink()
                for path in backup_uploads.iterdir():
                    target = upload_dir / path.name
                    if path.is_dir():
                        shutil.copytree(path, target, dirs_exist_ok=True)
                    elif path.name != ".gitkeep":
                        shutil.copy2(path, target)


def reset_state() -> None:
    reset_document_index()
    chat_memory.reset()
    tool_call_log.reset()


def seed_documents() -> None:
    documents = {
        "员工手册.md": """
# 员工手册

## 年假制度
员工每年享有 10 天年假。年假需入职满一年后方可使用，申请时需要提前在系统中提交审批。

## 报销制度
报销发票需要提供发票原件、审批单和付款凭证。出差回来后需在 5 个工作日内提交报销申请。

## 加班制度
加班需要提前申请，并由直属主管审批。未经审批的加班不计入调休。

## 考勤规则
工作日 9:00 前到岗。迟到超过 30 分钟需要在考勤系统中说明原因。
""",
        "新人入职指南.md": """
# 新人入职指南

## 入职第一天
新人入职第一天需要完成账号开通、设备申领、门禁录入和新人培训签到。

## 账号问题
如果新人账号密码忘了，请联系 IT 服务台重置密码。
""",
        "FAQ.txt": """
远程办公需要提前一天在系统中申请，并获得直属主管审批。
员工如遇到办公设备故障，可以在 IT 服务台提交工单。
""",
    }
    for filename, content in documents.items():
        record = index_document(
            filename=filename,
            content=content.strip().encode("utf-8"),
            content_type="text/plain",
        )
        if record.status != "indexed":
            raise RuntimeError(f"Failed to index {filename}: {record.error}")


def run_case(case: dict[str, Any]) -> EvalResult:
    user_id = case.get("user_id", f"eval-user-{case['id']}")
    conversation_id = case.get("conversation_id", f"eval-conv-{case['id']}")
    for pre_message in case.get("pre_messages", []):
        agent_service.answer(
            AgentRequest(
                message=pre_message,
                user_id=user_id,
                conversation_id=conversation_id,
            )
        )

    response = agent_service.answer(
        AgentRequest(
            message=case["message"],
            user_id=user_id,
            conversation_id=conversation_id,
        )
    )
    reasons = validate(case, response.answer, response.status, response.used_tools)
    return EvalResult(
        case_id=case["id"],
        passed=not reasons,
        reasons=reasons,
        answer=response.answer,
        status=response.status,
        tools=response.used_tools,
    )


def validate(case: dict[str, Any], answer: str, status: str, tools: list[str]) -> list[str]:
    reasons: list[str] = []
    expected_status = case.get("expect_status")
    if expected_status and status != expected_status:
        reasons.append(f"status expected {expected_status}, got {status}")

    for tool in case.get("expect_tools", []):
        if tool not in tools:
            reasons.append(f"missing tool {tool}, got {tools}")

    for keyword in case.get("expect_keywords", []):
        if keyword not in answer:
            reasons.append(f"missing keyword {keyword!r}")
    return reasons


def write_results(results: list[EvalResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "id": result.case_id,
            "passed": result.passed,
            "reasons": result.reasons,
            "status": result.status,
            "tools": result.tools,
            "answer": result.answer,
        }
        for result in results
    ]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def print_report(results: list[EvalResult]) -> None:
    passed = sum(1 for result in results if result.passed)
    total = len(results)
    print(f"EVAL_RESULT {passed}/{total} passed")
    for result in results:
        mark = "PASS" if result.passed else "FAIL"
        print(f"{mark} {result.case_id} status={result.status} tools={','.join(result.tools)}")
        if result.reasons:
            for reason in result.reasons:
                print(f"  - {reason}")
            print(f"  answer: {result.answer}")


if __name__ == "__main__":
    sys.exit(main())
