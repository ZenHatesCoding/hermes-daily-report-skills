"""
AI Daily Report GitHub Contents REST API push script.

**Default upload path for v3 (6/13+)** — completely绕开本地 git CLI，避
免 Windows git-bash 反复撞 `cannot lock ref HEAD` + dangling commit。

**Usage**:
    python "C:/Users/ZhenpingXing/AppData/Local/hermes/skills/daily-report-pipeline/templates/push_via_api.py" 2026-06-14

**What it does**:
1. Reads GitHub token from `~/Desktop/git.txt` (40 char, ghp_ prefix)
2. Lists 21 files (2 HTML + 19 images) from `~/AppData/Local/hermes/skills/ai-tech-daily-v3/output/`
3. POSTs each as a blob → POSTs new tree → POSTs commit → PATCHes main ref
4. 1 minute for full 21-file push. Returns new commit SHA on success.

**v3 第 14 期 (2026-06-14) 升级**: gh_api() 函数加了 retry 退避逻辑，
GitHub Contents API 也会撞 SSL 瞬时错误（`SSL: UNEXPECTED_EOF_WHILE_READING`）
或 `RemoteDisconnected` —— 3 次局部重试（3s/6s/9s sleep 退避），
仅对瞬时网络错误触发，HTTP 4xx/5xx 不重试。整批撞墙时主对话 sleep 30 重跑。

**Why this is needed**:
- git CLI 在 Windows msysgit 下撞 `cannot lock ref HEAD`（v3 第 11/12/13 期三连）
- git CLI `git reset --hard` 卡死超时（v3 第 12 期亲历）
- REST API 完全绕开本地 `.git/`，无 lock 风险，无 dangling commit 累积
- 唯一稳的方案 — 不要重写 .sh 脚本（write_file 工具 sanitize $(...) 会损坏 .sh）
"""

import os
import sys
import json
import time
import base64
import re
import urllib.request
import urllib.error


def gh_api(method, path, body=None, token=None, max_retries=3):
    """GitHub Contents API call with retry on transient network errors only.

    Retries on:
    - SSL: UNEXPECTED_EOF_WHILE_READING
    - RemoteDisconnected
    - Timeout

    Does NOT retry on HTTP 4xx/5xx — return immediately.
    """
    api = "https://api.github.com/repos/ZenHatesCoding/ai-daily-reports"
    req = urllib.request.Request(
        f"{api}/{path}",
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "HermesAgent",
        },
        method=method,
    )
    last_err = None
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            # 422 / 409: 服务端拒绝 (通常 HEAD 已变 或 commit 校验失败), 不 retry
            return e.code, {"error": f"HTTP {e.code}: {e.reason}"}
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            last_err = e
            if attempt < max_retries - 1:
                time.sleep(3 * (attempt + 1))  # 3s / 6s / 9s
        except Exception as e:
            return 0, {"error": str(e)[:500]}
    return 0, {"error": f"after {max_retries} retries: {last_err}"}


def main():
    if len(sys.argv) < 2:
        print("Usage: python push_via_api.py YYYY-MM-DD [-v2|-v3|...]")
        sys.exit(1)
    date = sys.argv[1]
    # 6/18 升级: 支持 -v2/-v3 后缀 (飞书同 URL 缓存 bug, 重发必换文件名, 6/17 硬规则)
    # date 形如 "2026-06-23-v2", 拆出 date_part="2026-06-23" + suffix="-v2"
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(-v\d+)?$", date)
    if not m:
        print(f"❌ date format: {date} (expected YYYY-MM-DD or YYYY-MM-DD-vN)")
        sys.exit(1)
    date_part = m.group(1)
    suffix = m.group(2) or ""
    compact = date_part.replace("-", "")

    # 1. Read token
    token = open(r"C:\Users\ZhenpingXing\Desktop\git.txt").read().strip()

    # 2. List files (2 HTML + images in date subdirectory)
    src_dir = r"C:\Users\ZhenpingXing\AppData\Local\hermes\skills\daily-report-pipeline\output"
    # 6/18 修: 文件名保留 -v2/-v3 后缀 (6/17 飞书同 URL 缓存硬规则, 重发必换文件名, -v2/-v3 是规范后缀)
    # 历史 (6/18-6/22) bug: 拼文件名时 strip 掉 -v2 的 -, 变成 daily_20260623v2.html 找不到, 6/23 用户骂"为什么非得 CLI 推"
    # 6/23 v2 修: 同时支持 daily_YYYY-MM-DD-vN.html (本地实际命名) + daily_YYYYMMDD-vN.html (连字符 strip 变体)
    files = []
    for remote_name, local_name in [
        (f"daily_{date_part}{suffix}.html", f"daily_{date_part}{suffix}.html"),
        (f"daily_{compact}{suffix}.html", f"daily_{date_part}{suffix}.html"),  # 本地只有 date_part+suffix 版
    ]:
        local_path = os.path.join(src_dir, local_name)
        if os.path.exists(local_path):
            files.append((remote_name, local_path))
    # 6/18 升级: 推 images/{date}/ 子目录下的图 (跨日不覆盖)
    img_dir = f"{src_dir}/images/{date}"
    if os.path.isdir(img_dir):
        for img in sorted(os.listdir(img_dir)):
            if img.endswith(".jpg") and not img.endswith(".svg"):
                files.append((f"images/{date}/{img}", os.path.join(img_dir, img)))
    # 兜底: 如果日期子目录不存在, 推老路径 (兼容)
    else:
        for img in sorted(os.listdir(f"{src_dir}/images")):
            if img.endswith(".jpg") and not img.endswith(".svg"):
                files.append((f"images/{img}", os.path.join(src_dir, "images", img)))
    print(f"Step 1: {len(files)} files")

    # 3. GET main ref
    status, ref = gh_api("GET", "git/ref/heads/main", token=token)
    if status != 200:
        print(f"GET ref failed: {ref}")
        sys.exit(1)
    head_sha = ref["object"]["sha"]
    print(f"Step 2: HEAD={head_sha[:10]}")

    # 4. GET base tree
    status, commit = gh_api("GET", f"git/commits/{head_sha}", token=token)
    if status != 200:
        print(f"GET commit failed: {commit}")
        sys.exit(1)
    base_tree = commit["tree"]["sha"]
    print(f"Step 3: base_tree={base_tree[:10]}")

    # 5. POST each blob
    items = []
    for i, (path, local) in enumerate(files):
        with open(local, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        status, blob = gh_api("POST", "git/blobs",
                              {"content": b64, "encoding": "base64"},
                              token=token)
        if status != 201:
            print(f"  blob {path} failed: {blob}")
            sys.exit(1)
        items.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        if (i + 1) % 10 == 0 or i == len(files) - 1:
            print(f"  blob {i+1}/{len(files)}")
    print(f"Step 4: {len(items)} blobs")

    # 6. POST new tree
    status, tree = gh_api("POST", "git/trees",
                          {"base_tree": base_tree, "tree": items},
                          token=token)
    if status != 201:
        print(f"POST tree failed: {tree}")
        sys.exit(1)
    new_tree = tree["sha"]
    print(f"Step 5: new_tree={new_tree[:10]}")

    # 7. POST new commit
    status, new_commit_obj = gh_api("POST", "git/commits", {
        "message": f"AI Daily Report {date} v3.X (6 news + 5 papers + 6 oss, 17 cards)",
        "tree": new_tree,
        "parents": [head_sha],
    }, token=token)
    if status != 201:
        print(f"POST commit failed: {new_commit_obj}")
        sys.exit(1)
    new_sha = new_commit_obj["sha"]
    print(f"Step 6: new_commit={new_sha[:10]}")

    # 8. PATCH ref
    status, result = gh_api("PATCH", "git/refs/heads/main",
                            {"sha": new_sha}, token=token)
    if status != 200:
        print(f"PATCH ref failed: {result}")
        sys.exit(1)
    print(f"Step 7: PATCH rc=200")
    print(f"\n✅ Pushed: {head_sha[:10]} -> {new_sha[:10]}")


if __name__ == "__main__":
    main()
