# Windows 本地 Docker 部署运维指南

本文档记录 RAGFlow 在 Windows Docker Desktop 环境下的端口配置、启动命令和 MCP Server 配置。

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

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml --profile cpu --profile elasticsearch up -d
```

### 停止

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml --profile cpu --profile elasticsearch down
```

### 重启

```bash
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml --profile cpu --profile elasticsearch restart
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
docker compose -f d:/MyProjects/ragflow/docker/docker-compose.yml --profile cpu --profile elasticsearch up -d --force-recreate
```

> **注意**：`--profile cpu` 和 `--profile elasticsearch` 缺一不可。缺少 `--profile elasticsearch` 会导致 Elasticsearch 不启动，RAGFlow 无法正常工作。

---

## Profile 说明

| Profile | 包含服务 | 用途 |
|---------|---------|------|
| `cpu` | `ragflow-cpu` | RAGFlow 主服务（CPU 模式） |
| `gpu` | `ragflow-gpu` | RAGFlow 主服务（GPU 模式，需要 NVIDIA 驱动） |
| `elasticsearch` | `es01` | Elasticsearch 搜索引擎（默认文档引擎） |
| `infinity` | `infinity` | Infinity 替代搜索引擎 |
| `opensearch` | `opensearch01` | OpenSearch 替代搜索引擎 |
| `kibana` | `kibana` | Elasticsearch 可视化工具 |

常用组合：
- CPU + ES：`--profile cpu --profile elasticsearch`
- GPU + ES：`--profile gpu --profile elasticsearch`

---

## MCP Server 配置

### 已启用的配置参数

在 `docker-compose.yml` 的 `command` 中配置：

```yaml
command:
  - --enable-adminserver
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
如果 ES 未启动，说明缺少 `--profile elasticsearch`。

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
