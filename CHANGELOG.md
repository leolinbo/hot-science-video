# Changelog

本项目的所有重要变更都会记录在此文件。格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-08-15

### 新增（第一版完整流水线）

- **13 步流程工程化**：选题拆解 → 项目初始化 → 文案 → 分镜 → 素材 → 配音 → 对齐 → 时间轴 → 渲染 → 质检 → 发布
- **Python 工具链**（`skills/hot-science-video-skill/scripts/`，12 个脚本）：
  - `doubao_tts.py`：豆包 TTS 配音（分句合成 + 句级对齐报告 + 缓存）
  - `build_timeline.py`：单一信息源 → 时间轴（场景无缝衔接，无黑屏间隙）
  - `gen_image.py` / `split_grid.py` / `upscale.py`：九宫格批量生图 → 自适应分割 → ncnn 超分
  - `matting.py` / `clean_png.py`：抠图 + 元数据清理
  - `transcribe.py`：faster-whisper 本地转写（词级时间戳）
  - `vision_qa.py` / `qa_video.py`：视觉审稿 + 视频质检
  - `strip_metadata.py` / `sync_assets.py`：素材处理与渲染同步
- **校验器**（`tests/`）：timeline / subtitles / materials / outro / QA
- **Remotion 渲染工程**：场景 + 字幕 + 动画（enter/exit/float），静态文件清单缓存坑已文档化
- **项目模板**（`02_项目/C000_项目模板/`）：project.json / DESIGN.md / data/ / script/ / qa/ / audio/ / deliverables/
- **开源配套**：README、docs/ 六篇文档、CI（Python 编译 + JSON 校验 + 时间轴派生测试）、LICENSE、CONTRIBUTING、SECURITY、CODE_OF_CONDUCT、CITATION
- **示例视频**（本地演示，含 IP 素材，不随仓库分发）：《无主灯是什么》37s 科普动画

### 已知限制

- 仅在 Windows 10 + git-bash 环境验证
- faster-whisper 词级对齐在部分机器上因 ctranslate2 崩溃不可用（字幕退化为句级显示）
- 生图依赖 APIMart / gpt-image-2，付费 API
