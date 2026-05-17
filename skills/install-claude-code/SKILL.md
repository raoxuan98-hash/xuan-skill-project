---
name: install-claude-code
description: >
  安装 Claude Code 并将 Kimi Code 现有的模型和 API 配置迁移过去。
  当用户要求安装 Claude Code、设置 Claude Code、将 Kimi Code 的配置搬到
  Claude Code、迁移模型配置到 Claude Code 时触发。
---

# 安装 Claude Code 并迁移配置

安装 Claude Code CLI 工具，并自动将 Kimi Code 的 provider 和模型配置翻译为
Claude Code 能使用的格式。

## 操作流程

### 1. 运行迁移脚本

```bash
python3 .kimi/skills/install-claude-code/scripts/migrate_to_claude.py
```

脚本会依次执行：
- 检查 Node.js 环境
- 安装 Claude Code（`npm install -g @anthropic-ai/claude-code`）
- 读取 `~/.kimi/config.toml`
- 将 provider 映射为 Anthropic 兼容的 endpoint
- 写入 `~/.claude/settings.json` 和 `~/.claude.json`

### 2. （可选）仅查看当前 Kimi 配置对应的 Claude Code 配置

```bash
python3 .kimi/skills/install-claude-code/scripts/migrate_to_claude.py --dry-run
```

只输出将要生成的配置，不做任何写入。

### 3. 启动 Claude Code

```bash
cd /path/to/your-project
claude
```

## Provider 映射规则

脚本内置了常见 provider 到 Anthropic 兼容 endpoint 的映射：

| Kimi Provider | Anthropic Base URL |
|---|---|
| `deepseek` | `https://api.deepseek.com/anthropic` |
| `zhipu` / `bigmodel` | `https://open.bigmodel.cn/api/anthropic` |
| `qwen` / `dashscope` | `https://dashscope.aliyuncs.com/apps/anthropic` |
| `anthropic` | `https://api.anthropic.com` |

对于未在映射表中的 provider，脚本会给出提示，需要用户手动配置。

## 安全提示

- API key 直接从 `~/.kimi/config.toml` 读取，**不会**硬编码或上传到任何地方
- 如果 `~/.claude/settings.json` 已存在，脚本会先备份再覆盖
- `~/.claude.json` 如果已存在，仅合并 `hasCompletedOnboarding` 字段
