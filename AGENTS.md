# AGENTS.md — 本项目的 Hermes 工作规则

这是「海绵宝宝经济学」风格 AI 科普动画短视频的自动化流水线。
Hermes 在本项目中的角色 = 推文里的 Codex：**内容与任务控制**。

## 铁律

1. **先加载 skill**：开始任何视频制作前，读 `skills/hot-science-video-skill/SKILL.md`，13 步流程是顺序铁律，不跳步。
2. **单一信息源**：口播只改 `project-plan.json` 的 narration；场景只改 `scene-config.json`（禁止写秒/帧）；时间只由 `build_timeline.py` 从 `voice-alignment.json` 派生。**永远不要手改 timeline.json / 字幕 / 配音时间。**
3. **先审画面后配音**：融合预览（qa/story-review/）人工确认通过前，不生成正式配音。
4. **素材先查后用**：任何图先进 `01_素材库/generated/`，vision_qa.py 审过、登记 material-library.json 后才可进场景；坏的进 `rejected/`。
5. **key 不进对话**：所有 API key 在 `.env`，脚本自己读；禁止把 key 值写进任何消息或 JSON。
6. **生图后必清元数据**：strip_metadata.py（非透明）/ clean_png.py（透明保留 alpha）。
7. **事实与 IP**：知识类题材写口播时核事实；使用现有 IP 发布前确认授权范围。

## 命令速查（从项目根运行）

```bash
# 转写参考视频
./py skills/hot-science-video-skill/scripts/transcribe.py --audio <ref> --word-level --output-json <proj>/data/reference-transcript.json --output-txt <proj>/script/参考转写.txt

# 生图（APIMart gpt-image-2，默认输出到 01_素材库/generated/）
./py skills/hot-science-video-skill/scripts/gen_image.py --prompt "..." --out 01_素材库/generated --output-name xxx

# 抠图 + 清元数据
./py skills/hot-science-video-skill/scripts/matting.py --input <raw> --output <alpha.png>
./py skills/hot-science-video-skill/scripts/clean_png.py <alpha.png>

# 九宫格生图 → 分割 → 超分（1k 生图省成本，2x 后进视频）
./py skills/hot-science-video-skill/scripts/split_grid.py --input 01_素材库/generated/grid.png --out-dir 01_素材库/generated/split
./py skills/hot-science-video-skill/scripts/upscale.py --dir 01_素材库/generated/split --scale 2

# 视觉审稿（APIMart gpt-4o）
./py skills/hot-science-video-skill/scripts/vision_qa.py --images qa/story-review/*.png

# 配音（豆包 seed-tts-2.0 大一）
./py skills/hot-science-video-skill/scripts/doubao_tts.py --text-file <proj>/script/narration.txt --output <proj>/audio/voice.wav --report <proj>/audio/voice-alignment.json

# 派生时间轴 + 渲染
./py skills/hot-science-video-skill/scripts/build_timeline.py --project <proj> --fps 30
cd skills/hot-science-video-skill/remotion && npx remotion render Video out/video.mp4 --props=<proj>/data/timeline.json

# 质检（四遍检查的 文件+画面 两遍）
./py skills/hot-science-video-skill/scripts/qa_video.py --video <proj>/out/video.mp4 --out-dir <proj>/qa/final-frames --extract-every 2

# 校验
./py skills/hot-science-video-skill/tests/check_timeline.py --project <proj>
./py skills/hot-science-video-skill/tests/check_subtitles.py --project <proj>
./py skills/hot-science-video-skill/tests/check_materials.py --project <proj>
./py skills/hot-science-video-skill/tests/check_outro.py --project <proj>
```

## 新视频启动模板（Hermes 工作流）

1. `02_项目/` 下复制 `C000_项目模板` → `C00X_标题`，改 project.json
2. 按 SKILL.md 00→11 逐步执行，每步产出与检查点见 SKILL.md
3. 每步结束向用户汇报：产物路径 + 下一步需要确认的点（**用户确认后才继续**）
