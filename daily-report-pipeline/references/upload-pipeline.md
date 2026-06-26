# 上传 Pipeline（GitHub Pages）

日报 HTML 和 13 张配图推到 `https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/`。本文件是已验证做法，每一步都给出可直接复制的命令。

## 仓库首次初始化（**首期必做**）

**首次跑前必须先建空仓库**（GitHub Pages 自动开启）：

```bash
# 方法 1：用 gh CLI（推荐）
gh repo create ZenHatesCoding/vehicle-optical-comm-reports \
  --public \
  --description "车载光通信日报 · Hermes Agent 每日自动生成" \
  --add-readme

# 启用 GitHub Pages（gh CLI 不直接支持，需 web 手动或 REST API）
# Web：Settings → Pages → Source: Deploy from a branch → main / root

# 方法 2：完全 web 手动
# 浏览器 → github.com/new → 仓库名 vehicle-optical-comm-reports → Public
# Settings → Pages → Source: main / root → Save
```

**首期本地 clone**：

```bash
git clone https://github.com/ZenHatesCoding/vehicle-optical-comm-reports.git /tmp/vehicle-optical-comm-reports
cd /tmp/vehicle-optical-comm-reports
git config user.name "HermesAgent"
git config user.email "agent@local"
```

## 上传命令（一次跑完版，**用 python 脚本**）

**不要**用 bash 链 + `TOKEN=*** ~/Desktop/git.txt)` 注入环境变量——v3 已实测会被 sanitize 截断。

**用 python 脚本**（`write_file` 写脚本 + `subprocess` 调 git，token 在 python 里直接 `open().read()`）：

```python
# C:/Users/ZhenpingXing/AppData/Local/Temp/push_<DATE>.py
import subprocess, os
token = open(os.path.expanduser("~/Desktop/git.txt")).read().strip()
os.chdir("/tmp/vehicle-optical-comm-reports")
subprocess.run(["git", "remote", "set-url", "origin",
                f"https://{token}@github.com/ZenHatesCoding/vehicle-optical-comm-reports.git"], check=True)
subprocess.run(["git", "add", "-A"], check=True)
r = subprocess.run(["git", "-c", "user.name=HermesAgent", "-c", "user.email=agent@local",
                    "commit", "-m", "Vehicle Optical Daily <DATE> (N cards, N images)"],
                   capture_output=True, text=True)
print("commit:", r.returncode, r.stdout[-200:], r.stderr[-200:])
subprocess.run(["git", "push", "origin", "main"], check=True)
print(subprocess.run(["git", "ls-remote", "origin", "main"], capture_output=True, text=True).stdout)
```

**对应文件 copy 步骤**（仍在主对话 terminal 跑，cp 不涉及 token 注入）：

```bash
cd /tmp/vehicle-optical-comm-reports
cp "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html" .
cp "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<COMPACT>.html" .
mkdir -p images
cp "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/images/"*.jpg images/
```

## 命令顺序的硬约束

1. **`git remote set-url` 在 `cp` 之前**：保证 copy 进去的文件用含 token 的 URL 推得上去
2. **`cp` 在 `git add` 之前**：HTML 和图片先进 working tree
3. **`git add` 在 `git commit` 之前**：先把要提交的文件 stage
4. **`git commit` 在 `git push` 之前**：先落本地提交再推远端
5. **`git ls-remote` 在声明 push 成功之前**：用 HEAD 哈希验证

## push 真的成功 = `git ls-remote` HEAD = 本地最新 commit

push 报 `fatal: unable to access ... schannel: failed to receive handshake, SSL/TLS connection failed` 时**先重试一次**。如果重试后 `git push` 退出 0，**必须再跑**：

```bash
git ls-remote origin main
# 期望看到最后一行的 commit hash = git log -1 输出的 hash
```

**只有 `ls-remote` 看到新 hash 才算 push 真的成功。**

## CDN 验证（push 后 1-2 分钟）

```bash
curl -s -o /dev/null -w "html=%{http_code}\n" \
  "https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/daily_<DATE>.html"
curl -s -o /dev/null -w "img=%{http_code} size=%{size_download}\n" \
  "https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/images/news_items_v2_00.jpg"
```

- HTML 返回 200 ✅
- 图片返回 200 + size > 50KB ✅
- 若都返回 000 或 35 (SSL)：GitHub Pages 抽风，sleep 30-60 秒重试

## 配图 CDN 走 GitHub Pages，不走 raw.githubusercontent.com

`build_html.py` 第 23 行 `IMG_CDN` 必须等于：

```python
IMG_CDN = f"{HTML_CDN}/images"
# 展开：https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/images
```

- **GitHub Pages** 渲染二进制图片（`<img src="...">` 直接显示）
- **raw.githubusercontent.com** 只返回文件源码（二进制强制下载，`<img>` 不显示）

**下次 review build_html.py 第 23 行必须确认走 Pages CDN。**

## 验证清单（每期必跑）

```bash
# 1. push 真的成功
git -C /tmp/vehicle-optical-comm-reports ls-remote origin main | tail -1
# 期望: 看到新 commit hash

# 2. CDN HTML 200
curl -s -o /dev/null -w "%{http_code}\n" \
  "https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/daily_<DATE>.html"
# 期望: 200

# 3. CDN 首图 200
curl -s -o /dev/null -w "%{http_code}\n" \
  "https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/images/news_items_v2_00.jpg"
# 期望: 200

# 4. HTML 里 img src 走 GitHub Pages
grep -oE 'img src="[^"]+"' "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/vehicle-optical-daily/output/daily_<DATE>.html" | head -1
# 期望: 以 https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/ 开头
```

## 飞书发送（日报完成后）

**⚠️ 关键（2026-06-09 用户反馈）**：飞书 DM **不会自动把纯文本 URL 渲染成可点击链接**——必须用 Markdown `[文字](url)` 或 `<url>` 格式才会被识别为链接卡片。**不要发纯文本 URL**。

```python
send_message(
    target="feishu",
    message=f"""<https://ZenHatesCoding.github.io/vehicle-optical-comm-reports/daily_{date_str}.html>

🚗 **车载光通信日报 · {date_str}**

📰 {news_count} 条行业新闻　📋 {std_count} 条标准动态　🔬 {patent_count} 条专利

**👉 直接点上面卡片看渲染版（{news_count+std_count+patent_count} 张图 + {news_count+std_count+patent_count} 个原文链接全可点）**

---
（下方摘要 + 各条原文 Markdown 链接列表）
""",
)
```

**为什么**：v3 用户首期反馈"你这地址在飞书都不会自己显示可跳转"——根因是纯文本 URL，飞书 DM 默认不解析。**下次必须用 Markdown 格式**。

## Windows git-bash `git add -A` 显示 bug（沿用 v3）

**症状**：`git add -A` 后跑 `git status --short` 在 Windows git-bash 上会**误报**一堆 `A`标记，但 `git diff --stat HEAD` 是**空**——没有真修改。

**修法**：
- `git add -A`之前先跑 `git diff --stat HEAD`拿**真修改清单**——这是 source of truth
- `git status --short`报的 "A"不可信，**只信 `git diff --stat HEAD`**
-真正要 commit 时，**用文件路径**（`git add daily_<DATE>.html images/...`）而不是 `git add -A`

## git commit "cannot lock ref 'HEAD'"报错的修法（沿用 v3 第12 期2026-06-11 实测）

**症状**：`git commit`报 `fatal: cannot lock ref 'HEAD': reference already exists`，但 `.git/*.lock`实际**不存在**。

**根因**：上一次 commit失败后 lock状态被吞，msygit内部 ref仍处于部分更新状态（可能 HEAD乱 fallback 到 `refs/heads/.invalid`）。

**修法（先试这两个轻量修法）**：
- `git add -u`替代 `git add -A`
- 等5-10 秒重试一次（lock状态会被 gc清理）

### 🚨终极兜底：GitHub Contents REST API（**完全绕开 git CLI**，1 分钟搞定）

**触发条件**：以上轻量修法**全部失败**（v3 第12 期实测触发过一次）：

- `git commit`持续报 "cannot lock ref HEAD" / "refs/heads/.invalid badRefName"
- `git fsck`报 dangling commit（之前 commit-tree 创建了 commit object，但 update-ref失败）
- `git push`报 "src refspec main does not match any"
- HEAD指向 phantom commit（在 `.git/refs/heads/main`但 `.git/objects/`里 SHA 不存在）

**核心思路**：完全绕开本地 git CLI，用 GitHub Contents API4步推送：

```python
# C:/Users/ZhenpingXing/AppData/Local/Temp/push_vehicle_<DATE>_api.py
import os, json, base64, time, urllib.request

token = open(r"C:\Users\ZhenpingXing\Desktop\git.txt").read().strip()
src_dir = r"C:\Users\ZhenpingXing\AppData\Local\hermes\skills\vehicle-optical-daily\output"
repo, owner = "vehicle-optical-comm-reports", "ZenHatesCoding"

#1. 文件清单（2 html +13 张图）
files = [
 (f"daily_{date}.html", os.path.join(src_dir, f"daily_{date}.html")),
]
for img in os.listdir(f"{src_dir}/images"):
 if img.endswith(".jpg") or img.endswith(".svg"):
 files.append((f"images/{img}", os.path.join(src_dir, "images", img)))

def gh_api(method, path, body=None):
 req = urllib.request.Request(
 f"https://api.github.com/repos/{owner}/{repo}/{path}",
 data=json.dumps(body).encode() if body else None,
 headers={"Authorization": f"token {token}", "Accept": "application/vnd.github+json"},
 method=method,
 )
 with urllib.request.urlopen(req, timeout=60) as resp:
 return resp.status, json.loads(resp.read().decode())

#2. GET main ref + base tree
_, ref = gh_api("GET", "git/ref/heads/main")
head_sha = ref["object"]["sha"]
_, commit = gh_api("GET", f"git/commits/{head_sha}")
base_tree = commit["tree"]["sha"]

#3. POST 每个文件的 blob
items = []
for path, local in files:
 b64 = base64.b64encode(open(local, "rb").read()).decode()
 _, blob = gh_api("POST", "git/blobs", {"content": b64, "encoding": "base64"})
 items.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})

#4. POST new tree + commit + PATCH ref
_, tree = gh_api("POST", "git/trees", {"base_tree": base_tree, "tree": items})
_, new_commit = gh_api("POST", "git/commits", {"message": f"Vehicle Optical Daily {date}", "tree": tree["sha"], "parents": [head_sha]})
_, _ = gh_api("PATCH", "git/refs/heads/main", {"sha": new_commit["sha"]})
# ✅ Pushed: {head_sha[:8]} → {new_commit_sha[:8]}
```

**完整脚本参考 v3**：见 `~/AppData/Local/hermes/skills/ai-tech-daily-v3/references/upload-pipeline.md`末段。

**优点**：完全绕开 git CLI lock bug，1 分钟内完成；不污染本地仓库（`.git/`不被改动，dangle commit不会累积）；CDN走 Pages（GitHub Pages 在 ref 更新后自动生效）。

**代价**：15 个 API call（13 blobs + tree1 + commit1 + ref1 = N+3），比 git push慢但稳定。

**注意**：**不要**用 `git reset --hard`修复 git状态损坏——Windows msygit 下会**卡死超时**且不可逆。**直接切 REST API**。