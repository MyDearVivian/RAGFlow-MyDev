# Windows 本地 Docker 部署运维指南

本文档记录 RAGFlow 在 Windows Docker Desktop 环境下的端口配置、启动命令和 MCP Server 配置。

> **当前版本**：v0.26.0（2026-06-16 更新）

---

## 端口一览

| 端口 | 服务 | 说明 |
|------|------|------|
| 80 | Nginx | Web UI 和 API 代理入口 |
| 443 | Nginx HTTPS | HTTPS 入口 |
| 9380 | RAGFlow API | Python API 服务（Nginx 反向代理目标） |
| 9381 | Admin Server | 管理服务 |
| 9382 | MCP Server | MCP 协议服务（供 Claude Desktop / IDE 调用） |
| 9383 | Go Admin | Go 管理服务（hybrid 模式） |
| 9384 | Go API | Go API 服务（hybrid 模式） |
| 1200 | Elasticsearch | 文档搜索引擎 |
| 3306 | MySQL | 关系数据库 |
| 6379 | Redis (Valkey) | 缓存和消息队列 |
| 9000 | MinIO API | 对象存储 |
| 9001 | MinIO Console | 对象存储管理控制台 |

所有端口配置在 `docker/.env` 文件中，修改后需重启容器生效。

---

## 启动命令

### 完整启动（推荐）

v0.26.0 使用 `include` 自动加载基础服务，一个命令即可启动全部：

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml up -d
```

### 停止

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml down
```

### 重启

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml restart
```

### 查看日志

```bash
# 全部服务
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml logs -f

# 仅 RAGFlow
docker logs -f docker-ragflow-cpu-1

# 仅 MCP Server 相关
docker logs docker-ragflow-cpu-1 2>&1 | grep -i "mcp"

# 仅 Elasticsearch
docker logs -f docker-es01-1
```

### 重建容器（配置变更后）

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml up -d --force-recreate
```

> **注意**：v0.26.0 使用 `include` 自动加载 `docker-compose-base.yml`，无需手动指定 `--profile`。

---

## Profile 说明

v0.26.0 使用 `include` 自动加载基础服务，Profile 通过 `docker/.env` 配置，无需命令行指定：

```bash
# docker/.env 中的配置：
DEVICE=${DEVICE:-cpu}                    # cpu 或 gpu
DOC_ENGINE=${DOC_ENGINE:-elasticsearch} # elasticsearch / infinity / opensearch
COMPOSE_PROFILES=${DOC_ENGINE},${DEVICE} # 自动组合
```

| Profile | 包含服务 | 用途 |
|---------|---------|------|
| `cpu` | `ragflow-cpu` | RAGFlow 主服务（CPU 模式） |
| `gpu` | `ragflow-gpu` | RAGFlow 主服务（GPU 模式，需要 NVIDIA 驱动） |

文档引擎选择（修改 `docker/.env` 中的 `DOC_ENGINE`）：
- `DOC_ENGINE=elasticsearch`：Elasticsearch（默认）
- `DOC_ENGINE=infinity`：Infinity
- `DOC_ENGINE=opensearch`：OpenSearch

> **与 v0.25.6 的区别**：不再需要命令行指定 `--profile cpu --profile elasticsearch`，改在 `.env` 中配置即可。

---

## MCP Server 配置

### 已启用的配置参数

在 `docker-compose.yml` 的 `command` 中配置：

```yaml
command:
  - --enable-adminserver
  - --init-model-provider-tables  # v0.26.0 新增，初始化模型提供者表
  - --enable-mcpserver
  - --mcp-host=0.0.0.0
  - --mcp-port=9382
  - --mcp-base-url=http://127.0.0.1:9380
  - --mcp-script-path=/ragflow/mcp/server/server.py
  - --mcp-mode=self-host
  - --mcp-host-api-key=<你的 API Key>
```

| 参数 | 说明 |
|------|------|
| `--init-model-provider-tables` | **v0.26.0 新增**：初始化模型提供者相关的数据库表，首次启动或升级后必需 |
| `--mcp-host=0.0.0.0` | 绑定所有网卡，允许局域网访问。改为 `127.0.0.1` 则仅容器内部可访问 |
| `--mcp-port=9382` | MCP 监听端口，需与 `.env` 中 `SVR_MCP_PORT` 一致 |
| `--mcp-base-url` | MCP 连接 RAGFlow API 的地址（容器内部通信） |
| `--mcp-mode` | `self-host`（单租户）或 `host`（多租户，客户端自带 Key） |
| `--mcp-host-api-key` | self-host 模式下的 API Key |

### 获取 API Key

Web UI → 设置 → API Token → 创建。

### MCP 传输协议

| 端点 | 协议 | 说明 |
|------|------|------|
| `/mcp` | Streamable HTTP | 新版协议，推荐 |
| `/sse` | SSE (Server-Sent Events) | 旧版协议，兼容性更好 |

可通过以下参数禁用：
- `--no-transport-sse-enabled` 禁用 SSE
- `--no-transport-streamable-http-enabled` 禁用 Streamable HTTP
- `--no-json-response` 禁用 JSON 响应模式（在 Streamable HTTP 传输中，改用 SSE）

> **注意**：`host` 模式需要配合 `--no-transport-streamable-http-enabled` 使用，即 host + streamable-http 暂不支持。

### MCP Client 配置示例

**Claude Desktop** (`~/Library/Application Support/Claude/claude_desktop_config.json`)：

```json
{
  "mcpServers": {
    "ragflow": {
      "url": "http://192.168.31.97:9382/sse"
    }
  }
}
```

**Claude Code**：

```bash
claude mcp add ragflow --transport http http://192.168.31.97:9382/sse
```

**Cursor / Trae**（手动 MCP 配置）：

```json
{
  "mcpServers": {
    "ragflow": {
      "url": "http://192.168.31.97:9382/sse"
    }
  }
}
```

> **注意**：部分 IDE 的 MCP Client 对 Streamable HTTP (`/mcp`) 兼容性不佳，优先使用 SSE (`/sse`) 端点。

### 验证 MCP Server

```bash
# 检查 MCP 启动日志
docker logs docker-ragflow-cpu-1 2>&1 | grep -i "mcp"

# 测试 SSE 端点
curl -s http://192.168.31.97:9382/sse -H "Accept: text/event-stream" --max-time 3

# 测试 Streamable HTTP 端点
curl -s http://192.168.31.97:9382/mcp -X POST \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
```

---

## v0.26.0 新增功能

### 模型管理

- **多 API Key 支持**：同一模型提供者可配置多个 API Key，提高可用性
- **自动填充模型列表**：Ollama、OpenRouter、vLLM、OpenAI-API-Compatible 等支持自动获取可用模型列表
- **动态模型选择**：UI 中的模型下拉列表会自动从远程提供者获取当前可用模型

### 数据源连接器（v0.26.0 新增）

| 连接器 | 说明 |
|--------|------|
| Outlook | 微软邮箱数据源 |
| OneDrive | 微软云存储 |
| Microsoft Teams | 微软团队协作 |
| Slack | 团队通讯工具 |
| SharePoint | 微软企业文档管理 |
| Salesforce | CRM 系统 |
| Azure Blob Storage | 微软对象存储 |

### GraphRAG 改进

- **检查点和恢复**：社区提取和实体解析支持检查点和恢复，避免长时间任务中断后需要重新开始

---

## Windows 防火墙配置

管理员 PowerShell 执行，放行局域网访问：

```powershell
# Web UI + API
New-NetFirewallRule -DisplayName "RAGFlow HTTP" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow

# MCP Server
New-NetFirewallRule -DisplayName "RAGFlow MCP" -Direction Inbound -Protocol TCP -LocalPort 9382 -Action Allow

# Elasticsearch（可选，调试用）
New-NetFirewallRule -DisplayName "RAGFlow ES" -Direction Inbound -Protocol TCP -LocalPort 1200 -Action Allow
```

---

## 服务健康检查

```bash
# 一键检查所有服务状态
docker ps -a --format "table {{.Names}}\t{{.Status}}" --filter "network=docker_ragflow"
```

正常状态应为：

```
NAMES                  STATUS
docker-ragflow-cpu-1   Up x minutes
docker-es01-1          Up x minutes (healthy)
docker-mysql-1         Up x minutes (healthy)
docker-redis-1         Up x minutes (healthy)
docker-minio-1         Up x minutes (healthy)
```

---

## 常见问题

### WebUI 报错 / API 无法使用

检查 Elasticsearch 是否运行：
```bash
docker ps -a --filter "name=es01" --format "{{.Names}}\t{{.Status}}"
```
如果 ES 未启动，检查 `docker-compose-base.yml` 是否正常加载。

### 局域网其他设备无法访问

1. 确认 Windows 防火墙已放行对应端口
2. 确认 `--mcp-host=0.0.0.0`（不是 `127.0.0.1`）
3. 从其他设备测试连通性：`curl http://<Windows IP>:9382/sse`

### Docker Desktop 启动后 MCP 不可用

Docker Desktop 启动容器时会读取 `docker-compose.yml` 中的 `command` 配置，MCP Server 应自动启动。检查日志确认：
```bash
docker logs docker-ragflow-cpu-1 2>&1 | grep -i "mcp"
```

---

## 与上游仓库同步

本项目基于 [infiniflow/ragflow](https://github.com/infiniflow/ragflow) 做二次开发，本地分支 `feat/my-dev` 包含自定义特性。

### 远端仓库配置

| Remote | URL | 用途 |
|--------|-----|------|
| `origin` | `https://github.com/MyDearVivian/RAGFlow-MyDev.git` | 自己的仓库，`git push` 到这里 |
| `upstream` | `https://github.com/infiniflow/ragflow.git` | 官方仓库，同步更新用 |

### 同步步骤（每次同步执行）

```bash
# 1. 拉取官方最新代码
git fetch upstream

# 2. 切到本地 main，合并官方 main
git checkout main
git merge upstream/main

# 3. 切回定制分支，rebase 到最新 main（保证自定义提交在最顶部）
git checkout feat/my-dev
git rebase main
```

> **如果 rebase 出现冲突**：Git 会暂停并标记冲突文件。手动解决冲突后：
> ```bash
> git add <冲突文件>
> git rebase --continue
> ```
> 如果想放弃 rebase：`git rebase --abort`

### 推送到自己的仓库

```bash
git push origin feat/my-dev --force-with-lease
```

> `--force-with-lease` 比 `--force` 更安全，防止覆盖他人推送。

---

## 版本升级指南

### 从 v0.25.x 升级到 v0.26.0

1. **停止当前容器**
   ```bash
   docker compose down
   ```

2. **备份 .env 文件**
   ```bash
   cp docker/.env docker/.env.backup
   ```

3. **切换到新版本代码**
   ```bash
   git fetch origin --tags
   git checkout v0.26.0
   git checkout -b feat/enable-mcp-server-v0.26.0  # 创建新分支
   ```

4. **恢复 .env 并更新版本号**
   ```bash
   cp docker/.env.backup docker/.env
   # 编辑 docker/.env，将 RAGFLOW_IMAGE 中的版本号改为 v0.26.0
   ```

5. **Cherry-pick 自定义提交（如有）**
   ```bash
   git cherry-pick <你的提交 hash>
   ```

6. **添加新版本必需参数**
   
   在 `docker-compose.yml` 的 `command` 中添加：
   ```yaml
   - --init-model-provider-tables
   ```

7. **拉取新镜像并启动**
   ```bash
   docker compose pull
   docker compose up -d
   # 一个命令自动启动所有服务（基础服务 + RAGFlow）
   ```

8. **验证启动**
   ```bash
   docker logs -f docker-ragflow-cpu-1
   # 确认看到 "RAGFlow version: v0.26.0"
   ```

> **重要**：升级时**不要**使用 `docker compose down -v`，`-v` 参数会删除数据卷导致数据丢失。

---

## Windows 作为内网服务器长期运行

### 电源设置

**设置 → 系统 → 电源和睡眠**：

- 屏幕关闭：`10 分钟`
- 睡眠：`从不`

管理员 PowerShell 快速配置：

```powershell
# 关闭睡眠
powercfg /change standby-timeout-ac 0
powercfg /change standby-timeout-dc 0

# 关闭休眠
powercfg /change hibernate-timeout-ac 0
powercfg /change hibernate-timeout-dc 0

# 关闭硬盘自动关闭
powercfg /change disk-timeout-ac 0
powercfg /change disk-timeout-dc 0

# 显示器 10 分钟后关闭
powercfg /change monitor-timeout-ac 10
powercfg /change monitor-timeout-dc 10
```

### 立即关闭屏幕

运行脚本 `docker/screen-off.ps1`，屏幕立即关闭，移动鼠标或按任意键恢复：

```powershell
powershell -ExecutionPolicy Bypass -File d:\MyProjects\ragflow\docker\screen-off.ps1
```

> 如果脚本只黑屏未关闭背光，直接按显示器物理电源按钮最可靠。
