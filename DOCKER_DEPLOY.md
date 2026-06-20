# Docker 部署说明

| 项目 | 内容 |
| --- | --- |
| 文档类型 | 部署说明 |
| 项目 | 公司内部 AI 助手「小苏」 |
| License | [MIT](./LICENSE) |
| 相关文档 | [README](./README.md) · [飞书接入说明](./docs/飞书接入说明.md) |

## 1. 准备环境

Windows 服务器安装 Docker Desktop，并确认 Docker Compose 可用：

```powershell
docker --version
docker compose version
```

## 2. 配置环境变量

复制 `.env.example` 为 `.env`，并按域名配置：

```env
PUBLIC_DOMAIN=jinsense.com
PUBLIC_BASE_URL=https://jinsense.com

NEXT_PUBLIC_API_BASE_URL=https://jinsense.com
INTERNAL_API_BASE_URL=http://api:8020
CORS_ORIGINS=https://jinsense.com,http://127.0.0.1:3020

IM_PROVIDER=feishu
FEISHU_APP_ID=你的飞书 App ID
FEISHU_APP_SECRET=你的飞书 App Secret
FEISHU_VERIFICATION_TOKEN=你的 Verification Token
```

## 3. 本地 HTTP 启动

先不接 HTTPS，确认 API 和 Web 容器能启动：

```powershell
docker compose up -d --build api web
```

验证：

```powershell
curl http://127.0.0.1:8020/health
```

浏览器打开：

```text
http://127.0.0.1:3020
```

## 4. HTTPS 域名启动

确认：

- `jinsense.com` A 记录指向服务器公网 IP
- 云服务器安全组开放 80 和 443
- Windows 防火墙允许 Docker Desktop 使用 80 和 443

启动：

```powershell
docker compose --profile https up -d --build
```

验证：

```powershell
curl https://jinsense.com/health
```

飞书事件订阅 URL 填：

```text
https://jinsense.com/api/im/feishu/webhook
```

## 5. 常用命令

查看日志：

```powershell
docker compose logs -f api
docker compose logs -f web
docker compose logs -f caddy
```

重启：

```powershell
docker compose restart
```

停止：

```powershell
docker compose down
```
