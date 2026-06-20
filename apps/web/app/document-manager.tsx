"use client";

import { FormEvent, useMemo, useRef, useState } from "react";

export type DocumentItem = {
  id: string;
  filename: string;
  status: string;
  chunk_count: number;
  size_bytes: number;
  updated_at: string;
  error?: string | null;
};

type Props = {
  initialDocuments: DocumentItem[];
  apiBaseUrl: string;
};

export function DocumentManager({ initialDocuments, apiBaseUrl }: Props) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>(initialDocuments);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [message, setMessage] = useState<string>("");
  const [error, setError] = useState<string>("");

  const supportedHint = useMemo(() => "支持 .md / .txt / .docx / .pdf，同名上传会自动替换", []);

  async function refreshDocuments() {
    const response = await fetch(`${apiBaseUrl}/api/documents`, { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`文档列表接口返回 ${response.status}`);
    }
    setDocuments((await response.json()) as DocumentItem[]);
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError("请先选择一个文档");
      setMessage("");
      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      const response = await fetch(`${apiBaseUrl}/api/documents`, {
        method: "POST",
        body: formData,
      });
      if (!response.ok) {
        const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
        throw new Error(payload?.detail ?? `上传接口返回 ${response.status}`);
      }
      await refreshDocuments();
      setMessage(`已上传：${selectedFile.name}`);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "上传失败");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(document: DocumentItem) {
    setDeletingId(document.id);
    setError("");
    setMessage("");

    try {
      const response = await fetch(`${apiBaseUrl}/api/documents/${document.id}`, {
        method: "DELETE",
      });
      if (!response.ok) {
        const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
        throw new Error(payload?.detail ?? `删除接口返回 ${response.status}`);
      }
      await refreshDocuments();
      setMessage(`已删除：${document.filename}`);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "删除失败");
    } finally {
      setDeletingId(null);
    }
  }

  async function handleRefresh() {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await refreshDocuments();
      setMessage("文档列表已刷新");
    } catch (refreshError) {
      setError(refreshError instanceof Error ? refreshError.message : "刷新失败");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="document-manager">
      <form className="upload-row" onSubmit={handleUpload}>
        <label className="file-field">
          <span>选择文档</span>
          <input
            ref={fileInputRef}
            accept=".md,.markdown,.txt,.docx,.pdf"
            type="file"
            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
          />
        </label>
        <button disabled={busy || !selectedFile} type="submit">
          {busy ? "处理中" : "上传"}
        </button>
        <button disabled={busy} type="button" onClick={handleRefresh}>
          刷新
        </button>
      </form>

      <p className="muted">{selectedFile ? selectedFile.name : supportedHint}</p>
      {message ? <div className="notice success">{message}</div> : null}
      {error ? <div className="notice danger">{error}</div> : null}

      <table>
        <thead>
          <tr>
            <th>文件名</th>
            <th>状态</th>
            <th>Chunks</th>
            <th>大小</th>
            <th>更新时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {documents.length === 0 ? (
            <tr>
              <td colSpan={6}>暂无文档</td>
            </tr>
          ) : (
            documents.map((document) => (
              <tr key={document.id}>
                <td>
                  <strong>{document.filename}</strong>
                  {document.error ? <p className="danger-text">{document.error}</p> : null}
                </td>
                <td>
                  <span className={`status status-${document.status}`}>{document.status}</span>
                </td>
                <td>{document.chunk_count}</td>
                <td>{formatBytes(document.size_bytes)}</td>
                <td>{formatTime(document.updated_at)}</td>
                <td>
                  <button
                    className="button-danger"
                    disabled={deletingId === document.id}
                    type="button"
                    onClick={() => handleDelete(document)}
                  >
                    {deletingId === document.id ? "删除中" : "删除"}
                  </button>
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

function formatBytes(bytes: number) {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
