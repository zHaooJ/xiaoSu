import { ChatDebugger } from "./chat-debugger";
import { DocumentManager, type DocumentItem } from "./document-manager";

type Dashboard = {
  documents: DocumentItem[];
  conversations: Array<{
    user_id: string;
    conversation_id: string;
    message_count: number;
    messages: Array<{ role: string; content: string; created_at: string }>;
  }>;
  tool_calls: Array<{
    id: string;
    tool_name: string;
    success: boolean;
    elapsed_ms: number;
    created_at: string;
  }>;
  im_status: {
    provider: string;
    configured: boolean;
    app_key_present: boolean;
    app_secret_present: boolean;
  };
};

async function getDashboard(): Promise<{ data?: Dashboard; error?: string }> {
  const baseUrl =
    process.env.INTERNAL_API_BASE_URL ??
    process.env.NEXT_PUBLIC_API_BASE_URL ??
    "http://127.0.0.1:8020";
  try {
    const response = await fetch(`${baseUrl}/api/admin/dashboard`, {
      cache: "no-store",
    });
    if (!response.ok) {
      return { error: `后台接口返回 ${response.status}` };
    }
    return { data: (await response.json()) as Dashboard };
  } catch (error) {
    return { error: error instanceof Error ? error.message : "无法连接后端 API" };
  }
}

export default async function HomePage() {
  const { data, error } = await getDashboard();
  const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8020";

  if (error || !data) {
    return (
      <main>
        <div className="shell">
          <div className="topbar">
            <div>
              <h1>小苏管理后台</h1>
              <p className="muted">文档管理、对话日志、工具调用和 IM 状态</p>
            </div>
          </div>
          <div className="error">无法加载后台数据：{error}</div>
        </div>
      </main>
    );
  }

  return (
    <main>
      <div className="shell">
        <div className="nav-bar">
          <strong>小苏 / Xiaosu</strong>
          <nav>
            <span>Research</span>
            <span>Knowledge</span>
            <span>Agents</span>
            <span>IM</span>
          </nav>
        </div>

        <header className="hero-panel">
          <div>
            <span className="eyebrow">Internal AI Assistant Control System</span>
            <h1>Building AI to serve every employee.</h1>
            <p>知识库、工具调用、多轮上下文与 IM 机器人接入的统一工作台。</p>
          </div>
          <span className="badge">
            {data.im_status.provider} · {data.im_status.configured ? "已配置" : "未配置"}
          </span>
        </header>

        <section className="grid stats">
          <Stat label="Documents indexed" value={data.documents.length} />
          <Stat label="Conversations" value={data.conversations.length} />
          <Stat label="Tool calls" value={data.tool_calls.length} />
          <Stat label="IM credentials" value={data.im_status.app_key_present ? "Ready" : "Missing"} />
        </section>

        <section className="grid panels">
          <Panel title="调试对话" featured>
            <ChatDebugger apiBaseUrl={apiBaseUrl} />
          </Panel>

          <Panel title="文档管理">
            <DocumentManager initialDocuments={data.documents} apiBaseUrl={apiBaseUrl} />
          </Panel>

          <Panel title="工具调用">
            <table>
              <thead>
                <tr>
                  <th>工具</th>
                  <th>状态</th>
                  <th>耗时</th>
                </tr>
              </thead>
              <tbody>
                {data.tool_calls.map((call) => (
                  <tr key={call.id}>
                    <td>{call.tool_name}</td>
                    <td>{call.success ? "成功" : "失败"}</td>
                    <td>{call.elapsed_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <Panel title="对话日志">
            <div className="list">
              {data.conversations.map((conversation) => (
                <div className="log-item" key={`${conversation.user_id}-${conversation.conversation_id}`}>
                  <strong>{conversation.user_id}</strong>
                  <p className="muted">
                    {conversation.conversation_id} · {conversation.message_count} 条消息
                  </p>
                  <p>{conversation.messages.at(-1)?.content ?? "暂无消息"}</p>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="系统状态">
            <table>
              <tbody>
                <tr>
                  <th>IM 平台</th>
                  <td>{data.im_status.provider}</td>
                </tr>
                <tr>
                  <th>AppKey</th>
                  <td>{data.im_status.app_key_present ? "已设置" : "未设置"}</td>
                </tr>
                <tr>
                  <th>AppSecret</th>
                  <td>{data.im_status.app_secret_present ? "已设置" : "未设置"}</td>
                </tr>
              </tbody>
            </table>
          </Panel>
        </section>
      </div>
    </main>
  );
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="stat">
      <strong>{value}</strong>
      <span className="muted">{label}</span>
    </div>
  );
}

function Panel({ title, children, featured = false }: { title: string; children: React.ReactNode; featured?: boolean }) {
  return (
    <section className={`panel ${featured ? "panel-featured" : ""}`}>
      <h2>{title}</h2>
      {children}
    </section>
  );
}
