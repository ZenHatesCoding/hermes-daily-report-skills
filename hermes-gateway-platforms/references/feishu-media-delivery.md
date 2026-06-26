# 飞书 bot MEDIA: 投递 mp4 验证 (2026-06-13)

**确认**: 飞书 bot **支持** `send_message` + `MEDIA:<absolute_path>` 投递本地 mp4 视频. 13.4 MB mp4 投递成功, 返回 `success=True` + `message_id`. 工具链 `send_message_tool.py` line 53 `_VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".3gp"}` + line 150 `description: "To send an image or file, include MEDIA:<local_path> (e.g. 'MEDIA:/tmp/report.pdf') in the message"` + `BasePlatformAdapter.extract_media(message)` 解析 — 设计就支持.

**推翻之前的判断**: 之前 MEMORY (2026-06-12 误记) 说 "飞书 bot API 端不支持 media attachment" 是错的. 实际之前 6/12 撞的 `400 invalid media` 应该是**参数/路径错**, 不是协议不支持.

**使用规则 (避免再走弯路)**:
1. **路径用绝对路径** (Windows: `C:/Users/...` 或 `C:\\Users\\...`)
2. **MEDIA: 前缀** 后跟路径, 可放在 message 任意位置
3. **mp4 / mov / avi / mkv / 3gp 都支持** (video 扩展名白名单)
4. **不要先上传 GitHub Pages 再发链接** — 用户原话 (06-12): "上传 GitHub 这种狗屁方案你也能想得出来吗? 不要给我去想什么上传, 然后搞个 URL 给我这种东西, 没有这种路径, 5% 万能够发东西给我"
5. **大文件也能发** — 13.4 MB mp4 一次性成功. 飞书 bot 消息附件上限通常 50 MB / 100 MB (按群配置), 没测上限但 50 MB 内的 mp4 应该都没问题

**典型用法**:
```python
send_message(
    action="send",
    target="feishu",
    message=f"📤 v3 14 页 PPT 解读视频\n\n[视频附件](MEDIA:C:/Users/ZhenpingXing/Downloads/final_v3.mp4)\n\n视频规格：9分20秒 / 13.4 MB / 81 条字幕逐句烧入"
)
```

**配套**: 飞书 DM 不解析纯文本 URL, 必用 Markdown `[文字](url)` 或 `MEDIA:` 协议. 见 references/messaging-format.md (06-09 沉淀).
