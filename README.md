# 公司内部 AI 助手「小苏」

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Backend](https://img.shields.io/badge/FastAPI-Backend-009688.svg)](./apps/api)
[![Frontend](https://img.shields.io/badge/Next.js-Frontend-111111.svg)](./apps/web)
[![Tests](https://img.shields.io/badge/tests-52%20passed-brightgreen.svg)](./验收清单.md)
[![Agent Eval](https://img.shields.io/badge/agent%20eval-20%2F20-brightgreen.svg)](./验收清单.md)

[需求文档](./需求文档.md) · [验收清单](./验收清单.md) · [AI 使用说明](./AI_USAGE.md) · [Docker 部署](./DOCKER_DEPLOY.md) · [飞书接入](./docs/飞书接入说明.md) · [自评](./自评.md)

「小苏」是一个公司内部 AI 助手 Demo。员工通过 IM 平台提问，系统自动选择文档知识库或内部工具；管理员通过 Web 后台维护文档、查看对话日志、查看工具调用和 IM 接入状态。

## 功能状态

已完成：

- 文档知识库：Markdown / TXT / DOCX / PDF 上传、列表、删除、同名替换、chunk 检索。
- RAG 问答：基于文档回答、引用来源、拒答机制、多轮上下文、流式接口骨架、OpenAI-compatible LLM 接口。
- 工具调用：员工、考勤、订单汇总、当前时间、计算器。
- IM 集成：钉钉和飞书 webhook 适配层、消息解析、会话隔离、错误兜底。
- Web 管理后台：调试对话、文档上传、删除、状态展示、对话日志、工具调用、IM 状态。
- 工程化：一条命令启动、日志落盘、环境变量模板、统一脚本、自动化测试、Mock LLM 和 OpenAI-compatible LLM mock 请求测试。

## 架构

```text
钉钉/飞书 webhook
      |
      v
IM Adapter -> Agent Service -> Tool Registry -> Mock 内部 API
                 |
                 v
              RAG Service -> Document Index -> 上传文档 chunks
                 |
                 v
             Chat Memory / Tool Call Log
                 |
                 v
             Admin API -> Next.js 管理后台
```

## 技术栈

- 后端：FastAPI、Pydantic、uv
- 前端：Next.js 15、React 19、TypeScript、pnpm
- 存储：本地 JSON 索引、内存会话日志
- 文档解析：Markdown、TXT、DOCX、PDF
- 测试：pytest、Mock LLM、OpenAI-compatible LLM mock 请求、Mock Agent Planner

## 目录结构

```text
apps/api       FastAPI 后端
apps/web       Next.js 管理后台
mock_data      员工、考勤、订单 mock 数据
data/uploads   上传文档目录
data/vectorstore 预留向量库目录
logs           日志目录
scripts        启动和测试脚本
```

## 快速开始

复制环境变量：

```bash
cp .env.example .env
```

启动后端：

```bash
./scripts/start_api.sh
```

一条命令启动后端和前端：

```bash
./scripts/start.sh
```

启动前端：

```bash
./scripts/start_web.sh
```

运行后端测试：

```bash
./scripts/test_api.sh
```

运行飞书 webhook 本地验收：

```bash
./scripts/test_feishu_webhook.sh
```

运行 20 条 Agent 自动评测：

```bash
./scripts/eval_agent.sh
```

运行结构检查：

```bash
./scripts/check.sh
```

运行最终检查：

```bash
./scripts/final_check.sh
```

Docker 部署见 [DOCKER_DEPLOY.md](DOCKER_DEPLOY.md)。

## 环境变量

见 [.env.example](.env.example)。

重要约束：

- `.env` 不允许提交。
- LLM Key、Base URL、模型名、IM 凭证必须通过环境变量配置。
- API 请求日志和启动日志会写入 `logs/` 目录。
- 当前 Demo 默认使用 Mock LLM 和 Mock Agent Planner，不依赖真实模型 API。
- 设置 `LLM_PROVIDER=openai_compatible` 后，可通过 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 接入 OpenAI-compatible chat completions。
- 设置 `AGENT_PLANNER=llm` 后，Agent 会通过 LLM tool calling 自主选择工具；默认 `mock` 便于离线测试。

## API 清单

### 健康检查

- `GET /health`

### Mock 内部 API

- `GET /api/employees`
- `GET /api/employee/{emp_id}`
- `GET /api/attendance`
- `GET /api/orders`
- `GET /api/orders/summary`

### 文档知识库

- `POST /api/documents`
- `GET /api/documents`
- `DELETE /api/documents/{document_id}`
- `GET /api/documents/search?query=年假`

### RAG 问答

- `POST /api/chat`
- `POST /api/chat/stream`

### Agent 工具调用

- `POST /api/agent`
- `GET /api/agent/tool-calls`

内置工具：

- `get_employee`
- `get_attendance`
- `summarize_orders`
- `current_time`
- `calculator`
- `document_search`

### IM 集成

- `POST /api/im/dingtalk/webhook`
- `POST /api/im/feishu/webhook`
- `GET /api/im/status`

钉钉 webhook 示例：

```json
{
  "senderStaffId": "u001",
  "conversationId": "group001",
  "text": {"content": "@小苏 员工 001 是哪个部门的？"}
}
```

飞书 URL verification 示例：

```json
{
  "type": "url_verification",
  "challenge": "challenge-code"
}
```

飞书消息事件本地测试示例：

```json
{
  "event": {
    "sender": {"sender_id": {"open_id": "ou_001"}},
    "message": {
      "chat_id": "oc_group",
      "content": "{\"text\":\"@小苏 员工 001 是哪个部门的？\"}"
    }
  }
}
```

### 管理后台

- `GET /api/admin/dashboard`
- `GET /api/admin/conversations`
- `GET /api/admin/tool-calls`

## 验收问题

可通过 `/api/agent` 或 `/api/im/dingtalk/webhook` 测试：

- “员工 001 是哪个部门的？”
- “他上周来上班几天？”
- “上周一共多少订单？”
- “现在几点？”
- “报销发票需要什么材料？”
- “CEO 的家庭住址是什么？”

## 测试结果

当前后端测试：

```text
52 passed
```

当前 Agent 自动评测：

```text
20/20 passed
```

覆盖：

- 文档上传、删除、同名替换、检索
- RAG 引用、拒答、多轮追问、流式输出
- Agent 工具调用、工具日志、多轮代词
- IM webhook、会话隔离、错误兜底
- 飞书 webhook、URL verification、消息解析
- 飞书 tenant_access_token 获取和消息 reply API mock 测试
- OpenAI-compatible LLM Provider mock 请求
- LLM tool calling planner mock 请求
- 管理后台聚合接口
- CORS 配置。
- 20 条 eval 覆盖基础问答、工具调用、多轮、拒答和边界问题。

## 已知限制

- 真实钉钉/飞书平台尚未完成外网回调联调；飞书 verification token 校验、URL verification、reply API 客户端和本地 webhook 验收脚本已实现。
- RAG 使用本地关键词检索，不是生产级向量检索。
- 默认 LLM 使用 Mock LLM；OpenAI-compatible Provider 已预留并通过 DeepSeek 接口调试过，真实 API Key 需通过 `.env` 配置且不得提交。
- Web 后台已通过 `corepack pnpm build` 构建验收。
- 对话日志和工具日志当前以内存保存，重启后会丢失。

## Roadmap

1. 接入真实 LLM function calling 的多步工具循环和最终总结。
2. 替换为 SQLite + 向量数据库。
3. 接入真实钉钉/飞书机器人签名校验和外网回调。
4. Web 后台补引用点击定位和对话详情页。
5. 增加 Langfuse / OpenTelemetry。
6. 增加生产部署脚本和服务守护。
