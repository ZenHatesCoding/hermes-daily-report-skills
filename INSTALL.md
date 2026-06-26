# 在另一台机器上复原这套日报 skill

Hermes Agent 启动时会扫描 `~/.hermes/skills/` 下的所有子目录,
加载每个子目录里的 `SKILL.md` 作为该 skill 的入口。

所以"另一台机器能用" = 把这 4 个目录拷到对的位置,重启 Hermes。

## 步骤

### 1. clone 仓库

```bash
git clone https://github.com/ZenHatesCoding/hermes-daily-report-skills.git
```

### 2. 拷贝到 Hermes skills 目录

把 4 个子目录拷到 Hermes 的 skills 根目录下。**注意保持原结构,不要再多包一层**:

| Linux / macOS | Windows |
|---|---|
| `~/.hermes/skills/` | `%LOCALAPPDATA%\hermes\skills\` |

具体放置位置(与本仓库的目录一一对应):

```text
~/.hermes/skills/
├── daily-report-pipeline/                        <-- 来自 repo 同名目录
├── daily-ai-infra/                               <-- 来自 repo 同名目录
└── software-development/
    ├── hermes-gateway-platforms/                 <-- 来自 repo 同名目录
    └── hermes-agent-skill-authoring/             <-- 来自 repo 同名目录
```

最简单的方法是直接覆盖:

```bash
# Linux / macOS
cp -r hermes-daily-report-skills/daily-report-pipeline      ~/.hermes/skills/
cp -r hermes-daily-report-skills/daily-ai-infra             ~/.hermes/skills/
mkdir -p ~/.hermes/skills/software-development
cp -r hermes-daily-report-skills/hermes-gateway-platforms   ~/.hermes/skills/software-development/
cp -r hermes-daily-report-skills/hermes-agent-skill-authoring ~/.hermes/skills/software-development/
```

```powershell
# Windows PowerShell
Copy-Item -Recurse hermes-daily-report-skills\daily-report-pipeline        $env:LOCALAPPDATA\hermes\skills\
Copy-Item -Recurse hermes-daily-report-skills\daily-ai-infra               $env:LOCALAPPDATA\hermes\skills\
New-Item -ItemType Directory -Force -Path "$env:LOCALAPPDATA\hermes\skills\software-development"
Copy-Item -Recurse hermes-daily-report-skills\hermes-gateway-platforms     "$env:LOCALAPPDATA\hermes\skills\software-development\"
Copy-Item -Recurse hermes-daily-report-skills\hermes-agent-skill-authoring "$env:LOCALAPPDATA\hermes\sills\software-development\"
```

### 3. 重启 Hermes

下次启动时这 4 个 skill 就会出现在 skills 列表里。`/skills list` 可验证。

## "稍微调调"指的是什么

不同机器之间有差异的地方,大部分 skill 都会自动适配;真正需要手动调的:

1. **飞书 bot credentials** —— 各 skill 的 SKILL.md / references 里会引用环境变量名(如 `FEISHU_APP_ID`),在新机器的 `~/.hermes/.env` 里重新填上。
2. **CDN 推送配置** —— `daily-report-pipeline/scripts/upload_via_git.py` 走的是 GitHub Pages 推送,需要填目标 repo。
3. **cron 时间** —— 各日报 cron job 的时间表在 Hermes 的 cron 配置里,跟 skill 解耦,按需重新排。

skill 内部对"哪些事用户必须调"的注释都会在 SKILL.md 顶部或 references/ 里写明。
