---
name: minimax-image-api
description: MiniMax image-01 接口（endpoint / model / payload / 错误码 / prompt / 2056 兜底）— v1 验证版逐字保留
---

# MiniMax 图像生成 API 参考

## 端点
```
POST https://api.minimaxi.com/v1/image_generation
```

## 模型名称（Critical — 2026-05-29 实测正确）
```
image-01
```
**注意**：`MiniMax-Image-01` / `MiniMax-image-01` / `image_01` 全部返回 `status_code: 2013 unsupported model`，只有小写加连字符 `image-01` 可用。

## 请求格式
```python
import requests, json

api_key = open(os.path.expanduser("~/AppData/Local/hermes/.env")).readlines()
api_key = next(line.strip().split("=", 1)[1] for line in open(".env") if "MINIMAX_CN_API_KEY" in line and not line.startswith("#"))

payload = {
    "model": "image-01",
    "prompt": "英文 prompt，描述画面内容",
    "num_images": 1,
    "aspect_ratio": "16:9"   # 可选 16:9/9:16/1:1
}
resp = requests.post(
    "https://api.minimaxi.com/v1/image_generation",
    json=payload,
    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    timeout=90
)
data = resp.json()
image_url = data["data"]["image_urls"][0]  # 实际可用 URL
```

## 响应格式（URL 模式）
```json
{
  "id": "...",
  "data": {
    "image_urls": ["https://hailuo-image-algeng-data.oss-cn-wulanchabu.aliyuncs.com/..."]
  },
  "base_resp": {"status_code": 0, "status_msg": "success"}
}
```

## 响应格式（base64 模式）
当 `response_format: "base64"` 时：
```json
{
  "id": "...",
  "data": {
    "image_base64": ["/9j/4AAQSkZJRgABAQAAAQ..."]
  },
  "base_resp": {"status_code": 0, "status_msg": "success"}
}
```
解码：`Buffer.from(data.image_base64[0], 'base64')`
```

## 常见错误
- `status_code: 2013` → **模型名写错**，必须用 `image-01`
- `status_code: 1004` → API key 无效或未正确传入
- `status_code: 2056` → Token Plan Plus 日额度用完（50/50，今日已达上限）
- `status_code: 2055` → 额度达上限（同类错误）
- timeout → 重试，最多重试 2 次，timeout ≥ 90s
- `exit_code: 35`（curl）→ SSL 连接失败，换 `api.minimaxi.com` 而非 `api.minimax.cn`
- 不支持 `resolution: "1024*768"` → MiniMax image-01 不支持该分辨率，实际用默认分辨率，prompt 中写 `16:9` 作为风格引导

## 论文配图 Prompt 构造
从论文标题 + 摘要提取关键词，拼接英文描述：
```
"A technical illustration showing [key concepts],
deep learning model architecture, dark background, professional research visual, 16:9"
```

## 额度用完处理
- 捕获 `status_code: 2056` 后所有图片路径用 `assets/placeholder.svg` 占位
- **不是流程终止**，日报其他内容正常生成和发送

## API Key 读取（2026-05-29 验证）
- 路径：`~/AppData/Local/hermes/.env`
- 变量名：`MINIMAX_CN_API_KEY`（125字符，sk-cp- 开头）
- `hermes auth show MINIMAX_CN_API_KEY` 不work，不要用