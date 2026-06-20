# AI_USAGE

| 项目 | 内容 |
| --- | --- |
| 文档类型 | AI 使用说明 |
| 项目 | 公司内部 AI 助手「小苏」 |
| License | [MIT](./LICENSE) |
| 相关文档 | [README](./README.md) · [需求文档](./需求文档.md) · [验收清单](./验收清单.md) |

## 1. 使用了哪些 AI 工具

本项目由 Codex 辅助完成，主要用于：

- 从招聘笔试题中提取需求并生成需求文档。
- 拆解里程碑和验收标准。
- 生成 FastAPI / Next.js 项目骨架。
- 生成测试用 mock 数据。
- 实现文档知识库、RAG、Agent 工具调用、IM 适配层和管理后台。
- 编写自动化测试，并根据测试失败修正实现。

当前实现刻意保留 Mock LLM 和 Mock Agent Planner，目的是保证核心链路能离线测试，不依赖真实 API Key。

## 2. 一个具体例子

我给 AI 的目标是：

```text
根据需求文档继续执行第 4 步：RAG 问答。实现基于知识库检索的回答、引用来源、拒答机制、多轮上下文和流式接口，并写标准化测试。
```

AI 生成了这些内容：

- `chat_schemas.py`
- `chat_memory.py`
- `llm.py`
- `rag_service.py`
- `routes/chat.py`
- `test_rag_chat.py`

其中大部分结构可以直接使用，但第一次测试失败了。原因是中文检索 tokenizer 把一整段中文当成一个词，导致“员工每年有几天年假？”无法命中“员工每年享有 10 天年假”。

我根据测试结果修改了检索逻辑，在 `_tokenize` 中加入中文 2-4 字 ngram。修复后，“年假”“报销发票”“新人第一天”等短中文问题可以稳定命中。

## 3. AI 把我带偏的一次

在第 2 步 Mock API 阶段，AI 先使用了 `fastapi.testclient.TestClient` 写测试。但当前依赖环境中 `fastapi.testclient` 提示 deprecation，并且测试会卡住。这个问题不是业务逻辑错误，而是测试客户端和当前依赖组合不稳定。

处理方式：

- 先尝试切换到 `httpx.ASGITransport`。
- 发现 pytest 异步 fixture 也引入了额外复杂度。
- 最终把该阶段测试改成同步业务测试，直接验证路由函数、数据加载和汇总逻辑。

这个取舍让测试更稳定，也更符合当前阶段要验证的重点。

## 4. 如何验证 AI 生成代码是对的

每完成一步都做了标准化验收：

- 第 1 步：工程结构、配置安全、健康接口。
- 第 2 步：员工、考勤、订单 mock API。
- 第 3 步：文档上传、删除、同名替换、DOCX 解析、检索。
- 第 4 步：RAG 引用、拒答、多轮上下文、流式输出。
- 第 5 步：Agent 工具调用、工具日志、多轮代词。
- 第 6 步：IM webhook、用户/会话隔离、错误兜底。
- 第 7 步：后台 dashboard、对话日志、工具日志。

当前后端测试结果为：

```text
52 passed
```

同时补了 20 条 Agent 自动评测：

```text
20/20 passed
```

同时做了额外检查：

- `.env` 未提交。
- 未发现 key / pem。
- Docker / Windows 原生部署中发现前端脚本不能使用 Bash 默认值语法后，改成跨平台 Node runner。
- 飞书 webhook 使用本地脚本验证 URL verification、消息回复、多轮上下文和 token 拒绝。
- eval 运行时会备份并恢复 `data/`，避免污染真实上传文档。

## 5. 如果再做一遍会怎么调整

如果再做一遍，我会更早做三件事：

- 先固定 FastAPI / Starlette / httpx 版本，避免测试客户端兼容性波动。
- 第 3 步开始就接 SQLite，避免后续从内存日志迁移。
- 第 4 步直接抽象 LLM Provider 接口，让 Mock LLM 和真实 OpenAI-compatible 模型共用同一个协议。
- 更早把 Windows / Docker 部署纳入验收，因为跨平台脚本、容器内外 API 地址、CORS 这些问题不会在单机开发时暴露。

AI 在项目推进中很适合生成骨架、测试和重复性代码，但关键路径必须用测试约束它，尤其是中文检索、多轮上下文、路由顺序和错误兜底这些容易“看起来能跑、实际验收翻车”的地方。
