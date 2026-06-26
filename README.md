# hermes-daily-report-skills

Hermes Agent 日报体系的 4 个核心 skill 备份。原始版本从 `~/.hermes/skills/` 拷贝,
打包后可以在另一台机器上复原这套日报流水线,Hermes 重启即加载。

## 包含什么

| Skill | 用途 |
|---|---|
| `daily-report-pipeline/` | 通用垂类日报 pipeline(数据采集 → HTML → CDN → 飞书推送) |
| `daily-ai-infra/` | AI Infra 垂直日报,GPU/芯片/论文三段式 |
| `hermes-gateway-platforms/` | 飞书 bot 媒体投递、cron 调度、消息路由 |
| `hermes-agent-skill-authoring/` | SKILL.md 撰写规范与 progressive disclosure 原则 |

每个 skill 的完整结构(SKILL.md + references/ + scripts/ + templates/)都在。
运行期产生的 `state/` 和 `output/` 已 `.gitignore` 排除。

## 来源

从 Windows 上 Hermes Agent 工作目录备份:
`C:\Users\ZhenpingXing\AppData\Local\hermes\skills\`

## 在另一台机器上用

见 [`INSTALL.md`](INSTALL.md)。
