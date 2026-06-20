"use client";

import { FormEvent, useMemo, useState } from "react";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  tools?: string[];
  status?: string;
  generating?: boolean;
};

type AgentResponse = {
  answer: string;
  status: string;
  conversation_id: string;
  used_tools: string[];
};

type Props = {
  apiBaseUrl: string;
};

export function ChatDebugger({ apiBaseUrl }: Props) {
  const conversationId = useMemo(() => `web-debug-${Date.now()}`, []);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content: "可以直接问我：员工 001 是哪个部门的？接着问：他上周来上班几天？",
      status: "ready",
    },
  ]);
  const [input, setInput] = useState("员工 001 是哪个部门的？");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text) {
      return;
    }

    setBusy(true);
    setError("");
    setInput("");
    setMessages((current) => [...current, { role: "user", content: text }]);

    try {
      const response = await fetch(`${apiBaseUrl}/api/agent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          user_id: "web-debugger",
          conversation_id: conversationId,
        }),
      });
      if (!response.ok) {
        throw new Error(`对话接口返回 ${response.status}`);
      }
      const data = (await response.json()) as AgentResponse;
      await typeAssistantMessage(data.answer, data.used_tools, data.status);
    } catch (chatError) {
      setError(chatError instanceof Error ? chatError.message : "发送失败");
    } finally {
      setBusy(false);
    }
  }

  function useExample(text: string) {
    setInput(text);
  }

  async function typeAssistantMessage(answer: string, tools: string[], status: string) {
    const messageIndex = messages.length + 1;
    setMessages((current) => [
      ...current,
      {
        role: "assistant",
        content: "",
        generating: true,
      },
    ]);

    for (let index = 0; index < answer.length; index += 1) {
      await delay(20);
      const nextContent = answer.slice(0, index + 1);
      setMessages((current) =>
        current.map((message, currentIndex) =>
          currentIndex === messageIndex
            ? { ...message, content: nextContent }
            : message
        )
      );
    }

    setMessages((current) =>
      current.map((message, currentIndex) =>
        currentIndex === messageIndex
          ? {
              ...message,
              content: answer,
              tools,
              status,
              generating: false,
            }
          : message
      )
    );
  }

  return (
    <div className="chat-debugger">
      <div className="chat-feed">
        {messages.map((message, index) => (
          <div className={`chat-message ${message.role}`} key={`${message.role}-${index}`}>
            <div className="chat-bubble">
              <p>{message.content}</p>
              {message.tools?.length ? (
                <span className="chat-meta">工具：{message.tools.join(", ")}</span>
              ) : message.generating ? (
                <span className="chat-meta">生成中...</span>
              ) : message.status ? (
                <span className="chat-meta">状态：{message.status}</span>
              ) : null}
            </div>
          </div>
        ))}
      </div>

      <div className="quick-prompts">
        {["他上周来上班几天？", "上周一共多少订单？", "现在几点？", "我们公司 CEO 的家庭住址是？"].map(
          (example) => (
            <button key={example} type="button" onClick={() => useExample(example)}>
              {example}
            </button>
          )
        )}
      </div>

      <form className="chat-input-row" onSubmit={sendMessage}>
        <input
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="输入调试问题"
        />
        <button disabled={busy || !input.trim()} type="submit">
          {busy ? "发送中" : "发送"}
        </button>
      </form>
      {error ? <div className="notice danger">{error}</div> : null}
    </div>
  );
}

function delay(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}
