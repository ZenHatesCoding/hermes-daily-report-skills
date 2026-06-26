"""
upload_via_git.py — 用 git push 上传 HTML/图片到 GitHub Pages (2026-06-02 改造)

原因：api.github.com 被 WARP 拦截（DNS 黑洞到 198.18.0.119），
GitHub Pages CDN 不被拦，HTTPS git push 走的是不同通道，可以成功。
配图 CDN 走 GitHub Pages（ZenHatesCoding.github.io/ai-daily-reports/images/），
不走 raw.githubusercontent.com（只显示源码，不渲染二进制图片）。

用法：python upload_via_git.py --file <html_path> --images <images_dir>
"""
from __future__ import annotations
import argparse
import shutil
import subprocess
from pathlib import Path


REPO_URL = "https://github.com/ZenHatesCoding/ai-daily-reports.git"
LOCAL_REPO = Path("/tmp/ai-daily-reports")
TOKEN_FILE = Path.home() / "Desktop" / "git.txt"


def get_token() -> str:
    return TOKEN_FILE.read_text().strip()


def ensure_repo():
    """确保本地仓库最新"""
    if not LOCAL_REPO.exists():
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(LOCAL_REPO)],
                       check=True, timeout=60)
    # 设置 remote URL 带 token
    subprocess.run(["git", "-C", str(LOCAL_REPO), "remote", "set-url", "origin",
                    f"https://{get_token()}@github.com/ZenHatesCoding/ai-daily-reports.git"],
                   check=True)
    # 拉最新
    r = subprocess.run(["git", "-C", str(LOCAL_REPO), "pull", "--rebase", "origin", "main"],
                       capture_output=True, text=True, timeout=60)
    print(f"  pull: {r.stdout.strip()[:200]}")


def upload_html(html_path: Path):
    """拷贝 HTML 到仓库根目录并 commit"""
    shutil.copy2(html_path, LOCAL_REPO / html_path.name)
    print(f"  copied: {html_path.name}")


def upload_images(images_dir: Path):
    """拷贝 images 目录到仓库"""
    target = LOCAL_REPO / "images"
    if not images_dir.exists():
        print(f"  images dir 不存在: {images_dir}")
        return
    target.mkdir(exist_ok=True)
    for f in images_dir.iterdir():
        if f.is_file():
            shutil.copy2(f, target / f.name)
            print(f"  copied image: {f.name}")


def commit_and_push(message: str):
    """git add + commit + push"""
    subprocess.run(["git", "-C", str(LOCAL_REPO), "add", "-A"], check=True)
    r = subprocess.run(["git", "-C", str(LOCAL_REPO), "-c", "user.name=HermesAgent",
                        "-c", "user.email=agent@local", "commit", "-m", message],
                       capture_output=True, text=True, timeout=30)
    print(f"  commit: {r.stdout.strip()[:200]}")
    if r.returncode != 0 and "nothing to commit" not in r.stdout + r.stderr:
        print(f"  commit STDERR: {r.stderr[:300]}")
    r = subprocess.run(["git", "-C", str(LOCAL_REPO), "push", "origin", "main"],
                       capture_output=True, text=True, timeout=60)
    print(f"  push: {r.stdout.strip()[:200]}")
    if r.returncode != 0:
        print(f"  push STDERR: {r.stderr[:300]}")
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True, help="HTML 文件路径")
    ap.add_argument("--images", default="", help="images 目录（可选）")
    ap.add_argument("--message", default="AI Daily Report upload", help="commit message")
    args = ap.parse_args()

    html_path = Path(args.file)
    if not html_path.exists():
        print(f"ERROR: {html_path} 不存在")
        return 1

    print("→ ensure_repo")
    ensure_repo()
    print("→ upload_html")
    upload_html(html_path)
    if args.images:
        print(f"→ upload_images from {args.images}")
        upload_images(Path(args.images))
    print("→ commit_and_push")
    ok = commit_and_push(args.message)
    if ok:
        cdn_url = f"https://ZenHatesCoding.github.io/ai-daily-reports/{html_path.name}"
        print(f"\n✅ Upload OK")
        print(f"CDN URL: {cdn_url}")
        return 0
    return 1


if __name__ == "__main__":
    exit(main())
