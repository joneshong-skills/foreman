<h1 align="center">Foreman</h1>

<p align="center">
  <a href="README.md"><kbd>English</kbd></a>
  <a href="README.zh.md"><kbd><strong>繁體中文</strong></kbd></a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/joneshong-skills/foreman/main/logo.png" alt="Foreman Logo" width="200"/>
</p>

<p align="center">
  <a href="https://github.com/joneshong-skills/foreman">
    <img alt="GitHub" src="https://img.shields.io/github/stars/joneshong-skills/foreman?style=social">
  </a>
  <a href="https://deepwiki.com/joneshong-skills/foreman">
    <img alt="DeepWiki" src="https://img.shields.io/badge/DeepWiki-docs-blue">
  </a>
  <a href="https://github.com/joneshong-skills/foreman/blob/main/LICENSE">
    <img alt="License" src="https://img.shields.io/badge/license-MIT-green.svg">
  </a>
</p>

<p align="center">
  <strong>Claude Code 子代理工作力管理器</strong>
</p>

<p align="center">
  掃描可用的子代理、將任務匹配到合適的代理，並在 Claude Code 內部協調派遣。
  是 Maestro 跨 CLI 協調的輕量級對應層。
</p>

## 功能特色

- **代理發現** -- 掃描 `~/.claude/agents/` 和 `.claude/agents/` 來盤點你的代理工作力
- **智慧匹配** -- 使用關鍵字重疊評分，對任務描述進行代理排名
- **能力矩陣** -- 一覽所有代理的工具、模型、權限配置
- **Maestro 整合** -- 在 Maestro 流水線中作為輕量派遣層處理唯讀任務
- **任務拆解指引** -- 幫助找到任務拆分的最佳粒度
- **代理 vs CLI 決策支援** -- 清楚的決策表，判斷何時用代理、何時啟動完整 CLI

## 使用方式

觸發詞："派任務給 agent"、"哪個 agent 適合"、"agent 清單"、"工頭模式"、"dispatch to agents"、"list my agents"

```bash
FOREMAN="python3 ~/.claude/skills/foreman/scripts/foreman.py"

# 列出可用代理
$FOREMAN list

# 為任務找最佳代理
$FOREMAN match "review this code for security issues"

# 查看代理詳情
$FOREMAN inspect code-reviewer

# 顯示能力矩陣
$FOREMAN capabilities
```

## 工作流程

1. **發現** -- 執行 `$FOREMAN list` 查看所有可用子代理
2. **匹配** -- 執行 `$FOREMAN match "任務描述" --json` 取得代理排名結果
3. **派遣** -- 告訴 Claude Code："use the {agent-name} agent to {任務描述}"
4. **審查** -- 驗證代理的輸出品質及約束遵守情況

## 技能整合

| 技能 | 關係 |
|------|------|
| **maestro** | Maestro 將輕量步驟委派給 foreman；foreman 處理會話內派遣 |
| **create-sub-agent** | 當沒有代理匹配任務時，用 create-sub-agent 建立新代理 |
| **team-tasks** | Foreman 可在 team-tasks 協調中派遣代理 |

## 安裝方式

將此儲存庫克隆到你的 Claude 技能目錄：

```bash
git clone https://github.com/joneshong-skills/foreman.git ~/.claude/skills/foreman
```

前置需求：
- Python 3.10+
- 至少在 `~/.claude/agents/` 或 `.claude/agents/` 配置一個子代理

## 授權條款

MIT
