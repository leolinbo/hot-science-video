# hot-science-video · 海绵宝宝讲知识

**从一条推文拆解出的 13 步 AI 科普动画短视频自动化流水线**——用 AI 批量产出「知识科普 × 动画角色」短视频（60~90 秒，1920×1080 / 30fps / H.264）。

> 灵感来源：榴莲 @zq4495 的推文《实测新号4天3万曝光，爆款"海绵宝宝经济学"是怎么自动化产出的？》。本项目将该工作流工程化落地，并替换为可复用的开源工具链。**推文拆解见 [00_教程资料](00_教程资料/)**。

```
┌─────────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────────┐
│  选题与拆解  │ → │  文案与脚本   │ → │  素材生产    │ → │  配音与对齐   │
│  (00-02)    │   │  (03-05)     │   │  (06-07)    │   │  (08-09)     │
└─────────────┘   └──────────────┘   └─────────────┘   └──────────────┘
                                                               │
┌─────────────┐   ┌──────────────┐   ┌─────────────┐          ▼
│  发布与复盘  │ ← │  四遍质检     │ ← │  渲染合成    │ ← ┌──────────────┐
│  (12-13)    │   │  (11)        │   │  (10)       │   │ 时间轴派生    │
└─────────────┘   └──────────────┘   └─────────────┘   └──────────────┘
```

## ✨ 特性

- **13 步标准化流水线**：选题 → 拆解 → 文案 → 分镜 → 素材 → 配音 → 对齐 → 时间轴 → 渲染 → 质检 → 发布，每一步有脚本和校验器兜底
- **单一信息源铁律**：信息只在源文件（project-plan.json / voice-alignment.json）修改一次，其余全部派生，杜绝多文件手改打架
- **素材状态机**：待确认 → 可使用 → 已淘汰，素材库只维护一份正式素材
- **先审画面后配音**：逐画面融合预览（Remotion 渲染单帧）经人眼 + 视觉模型审稿后才进配音
- **声音决定时间**：字幕与场景切换时间从旁白词语时间派生（豆包 TTS 句级对齐 / faster-whisper 词级补全）
- **省钱批量生图**：3×3 九宫格一次生成 9 张 → 低能量线自适应分割 → ncnn-vulkan 超分 2x（1k→2k）
- **四遍质检**：规格/黑帧检测 + 视觉模型目检 + 字幕时间轴校验 + 完整播放验证
- **4 个校验器**：timeline / subtitles / materials / outro，全部程序化

## 🧰 工具栈

| 环节 | 工具 | 说明 |
|---|---|---|
| 编排与内容 | Hermes Agent | 流程控制、文案、视觉审稿调度 |
| 配音 | 豆包 TTS (openspeech) | seed-tts-2.0，多音色，输出带句级对齐的报告 |
| 生图 | APIMart gpt-image-2 | 1k 分辨率省钱模式，九宫格批量 |
| 视觉审稿 | APIMart gpt-4o | 逐画面/逐帧审稿 |
| 转写对齐 | faster-whisper (本地) | 词级时间戳，字幕高亮/强制对齐 |
| 抠图 | rembg (u2net) | 角色/道具透明化 |
| 超分 | realcugan-ncnn-vulkan | 卡通向首选（GT 730 实测 16s/张 1024→2048） |
| 兜底超分 | waifu2x-ncnn-vulkan | 通用动漫放大 |
| 渲染 | Remotion 4.x | 1920×1080/30fps/H.264/yuv420p，字幕/动画/场景一体 |
| 质检 | ffprobe + OpenCV + 自研脚本 | 规格、黑帧、抽帧 |

## 🖼️ 效果展示

> 以下为流水线真实产出（示例视频《无主灯是什么》）。角色形象为 AI 生成演示效果，版权归原版权方，商用需授权。

**① 九宫格批量生图 → 自适应分割**（一次 1k 生成 9 张，realcugan 超分 2x 后入素材库）

![九宫格批量生图](assets/screenshots/01_role_grid_9cells.jpg)

**② 手账风背景（豆包/APIMart 生成）**

![手账风背景](assets/screenshots/02_bg_livingroom.jpg)

**③ 道具贴纸（垫真实产品图生成，外形更准）** —— 左：磁吸轨道灯；右：迷你筒灯（透明抠图）

| 磁吸轨道灯 | 迷你筒灯（rembg 抠图） |
|---|---|
| ![磁吸轨道灯贴纸](assets/screenshots/03_track_light_sticker.jpg) | ![迷你筒灯透明贴纸](assets/screenshots/04_mini_downlight_alpha.png) |

**④ 成片关键帧（Remotion 渲染，1920×1080/30fps）**

| 开场（大吊灯问题） | 沙发区（磁吸轨道灯） | 片尾（黑板问答） |
|---|---|---|
| ![开场](assets/screenshots/05_frame_opening.jpg) | ![沙发区](assets/screenshots/06_frame_sofa_track.jpg) | ![片尾问答](assets/screenshots/07_frame_outro_qa.jpg) |

## 🚀 快速开始

### 环境要求

- Windows 10+（本流水线在 Windows + git-bash 验证；Linux/macOS 需微调路径）
- Python 3.12、Node.js 20+、ffmpeg
- （可选）NVIDIA 显卡跑 Vulkan 超分；无显卡可只用 waifu2x 的 CPU 模式

### 安装

```bash
# 1. Python 环境（推荐 uv）
uv venv .venv --python 3.12 --seed
uv pip install -r requirements.txt

# 2. Remotion 渲染工程
cd skills/hot-science-video-skill/remotion
npm install

# 3. 超分工具（可选，按需下载）
#    realcugan: https://github.com/nihui/realcugan-ncnn-vulkan/releases
#    waifu2x:   https://github.com/nihui/waifu2x-ncnn-vulkan/releases
#    解压到 tools/ 目录

# 4. 字体（中易 SimHei 有商用版权，不随仓库分发）
cp /c/Windows/Fonts/simhei.ttf skills/hot-science-video-skill/remotion/public/
```

### 配置密钥

```bash
cp .env.example .env   # 填入豆包 / APIMart 密钥
```

| 变量 | 用途 |
|---|---|
| `DOUBAO_API_KEY` | 豆包 TTS 鉴权 |
| `DOUBAO_TTS_RESOURCE_ID` | TTS 资源 ID（如 seed-tts-2.0） |
| `DOUBAO_TTS_SPEAKER` | 音色（如 zh_male_dayi_uranus_bigtts） |
| `APIMART_API_KEY` | 生图 + 视觉审稿 |
| `APIMART_PROXY` | 代理地址（可选） |

### 跑通一条视频（模板示例）

```bash
# 1. 从模板复制项目
cp -r 02_项目/C000_项目模板 02_项目/C001_我的第一个视频

# 2. 填 data/project-plan.json（问题/因果链/口播）与 script/narration-by-scene.json

# 3. 配音（豆包 TTS，输出 voice.wav + voice-report.json）
./py skills/hot-science-video-skill/scripts/doubao_tts.py \
  --text-file 02_项目/C001_我的第一个视频/script/narration.txt \
  --output 02_项目/C001_我的第一个视频/audio/voice.wav \
  --report 02_项目/C001_我的第一个视频/audio/voice-report.json

# 4. 生成句级对齐（doubao 报告 → voice-alignment.json，见 scripts/）

# 5. 派生时间轴（单一信息源 → 时间轴）
./py skills/hot-science-video-skill/scripts/build_timeline.py \
  --project 02_项目/C001_我的第一个视频 --fps 30

# 6. 渲染前清双缓存（关键！Remotion 静态文件清单依赖 bundle 重建）
cd skills/hot-science-video-skill/remotion
rm -rf node_modules/.cache/webpack .remotion
npx remotion render Video ../../02_项目/C001_我的第一个视频/deliverables/video_silent.mp4 \
  --props=../../02_项目/C001_我的第一个视频/data/timeline.props.json

# 7. 合成配音
ffmpeg -y -i ../../02_项目/C001_我的第一个视频/deliverables/video_silent.mp4 \
  -i ../../02_项目/C001_我的第一个视频/audio/voice.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest \
  ../../02_项目/C001_我的第一个视频/deliverables/video.mp4

# 8. 四遍质检
./py skills/hot-science-video-skill/scripts/qa_video.py \
  --video 02_项目/C001_我的第一个视频/deliverables/video.mp4 --extract-every 3
```

## 📁 目录结构

```
hot-science-video/
├── 00_教程资料/            # 推文拆解与参考视频分析
├── 01_素材库/              # 素材库：material-library.json 登记表 + 分类目录
│   ├── generated/          #   新生成素材（待确认）
│   ├── rejected/           #   已淘汰素材（永不参与检索）
│   └── spongebob/          #   角色/背景/道具（示例 IP，商用需授权）
├── 02_项目/                # 每条视频一个项目
│   └── C000_项目模板/      #   项目模板：project.json / DESIGN.md / data/ / script/ / qa/ / audio/ / deliverables/
├── skills/
│   └── hot-science-video-skill/
│       ├── SKILL.md        # 13 步流程技能定义（Hermes 技能）
│       ├── scripts/        # Python 工具链（12 个脚本）
│       ├── tests/          # 校验器（4 个）
│       └── remotion/       # Remotion 渲染工程（src/ public/）
├── tools/                  # 超分/抠图二进制（git 忽略，按需下载）
├── py                      # Python 启动器（清 PYTHONPATH 污染）
├── requirements.txt
└── .env.example            # 密钥模板
```

## 📚 文档

| 文档 | 内容 |
|---|---|
| [docs/01-流程概述.md](docs/01-流程概述.md) | 13 步完整流程 |
| [docs/02-环境搭建.md](docs/02-环境搭建.md) | 环境与安装 |
| [docs/03-目录与数据流.md](docs/03-目录与数据流.md) | 三分离目录 / 单一信息源 |
| [docs/04-素材规范.md](docs/04-素材规范.md) | 九宫格 / 分割 / 超分 / 抠图 |
| [docs/05-渲染与质检.md](docs/05-渲染与质检.md) | 渲染命令 / 缓存坑 / 四遍质检 |
| [docs/06-常见问题.md](docs/06-常见问题.md) | FAQ 与已知坑 |
| [docs/07-发布指南.md](docs/07-发布指南.md) | Push 到 GitHub / Release / CI |

## ⚠️ IP 与版权声明

- 示例成品使用「海绵宝宝 / 珊迪」等角色形象，**版权归 Nickelodeon / Paramount 所有**。仅用于本地演示学习方法，**公开发布 / 商业化前必须取得授权**，或替换为原创角色（推文作者同样强调：方法可复用于原创角色、历史人物、商业故事）。
- 本仓库**不包含**任何生成素材与成品视频（见 .gitignore），仅含代码、模板与文档。
- 推文《实测新号4天3万曝光…》版权归原作者 榴莲 @zq4495 所有，拆解文档仅作学习引用。

## 🤝 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。欢迎 PR：新脚本、校验器、文档、CI 改进。

## 📄 License

[MIT](LICENSE)

## 🙏 致谢

- 榴莲 @zq4495：13 步流程的提出者与推文作者
- 开源生态：Remotion / faster-whisper / rembg / ncnn / 豆包开放平台 / APIMart
