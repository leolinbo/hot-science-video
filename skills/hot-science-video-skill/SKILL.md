---
name: hot-science-video
description: 制作「海绵宝宝经济学」风格 AI 科普动画短视频（约60-70秒）：Hermes 做内容与任务控制，豆包TTS配音，APIMart gpt-image-2 生图，Remotion 渲染。触发：做科普动画、知识类动画短视频、海绵宝宝经济学。
---

# 科普动画短视频流水线（hot-science-video）

推文「实测新号4天3万曝光，爆款海绵宝宝经济学是怎么自动化产出的」的落地实现。
新号 0 投流 4 天 3 万播放、入选抖音精选的验证流程。**13 步顺序是铁律，不要跳步。**

## 工具映射（本机已配置）

| 推文环节 | 原工具 | 本机实现 |
|---|---|---|
| 内容与任务控制 | Codex | **Hermes**（本 skill + AGENTS.md，会话在项目根启动） |
| 参考视频转写 | Whisper/Paraformer | `scripts/transcribe.py`（faster-whisper 本地） |
| 背景与道具生成 | GPT Image/Flux | `scripts/gen_image.py`（APIMart gpt-image-2，resolution=1k size=auto） |
| 透明素材处理 | rembg/BiRefNet | `scripts/matting.py`（rembg u2net 默认，isnet-general-use 备用） |
| 中文配音 | 云 TTS/CosyVoice | `scripts/doubao_tts.py`（豆包 seed-tts-2.0，中文=zh_male_dayi_uranus_bigtts） |
| 视频合成 | Remotion | `remotion/`（四层组件，从 timeline.json 数据驱动） |
| 成片检查 | FFmpeg/OpenCV | `scripts/qa_video.py`（ffprobe 规格 + 抽帧 + 黑帧） |
| 视觉审稿/素材质检 | 多模态模型 | `scripts/vision_qa.py`（APIMart **gpt-4o**，逐图 itemized 审稿） |
| 九宫格生图分割 | — | `scripts/split_grid.py`（格线自适应检测，容忍格子偏移/描边，GitHub 无成熟项目故自写） |
| 图片超分 1k→2k/4k | — | `scripts/upscale.py`（tools/realcugan-ncnn-vulkan 卡通向默认，waifu2x-ncnn-vulkan 兜底；GT 730 实测 1024→2048 约 16s） |
| 去 AI 水印 | — | `scripts/strip_metadata.py`（非透明图）/ `scripts/clean_png.py`（透明图保留 alpha） |

API key 全部在项目根 `.env`（APIMart_API_KEY/APIMART_PROXY/DOUBAO_API_KEY/DOUBAO_TTS_RESOURCE_ID/DOUBAO_TTS_SPEAKER），**永远不要把 key 写进对话、脚本或 JSON**。

## 目录结构（三分离，先于一切代码）

```
hot-science-video/
├── 00_教程资料/               # 制作手册与爆款参考视频拆解
├── 01_素材库/                 # 共享：material-library.json + font/ + generated/ + rejected/ + spongebob/{characters,props,backgrounds}
├── 02_项目/                   # 单条视频：C001_xxx / C005_xxx（复制 C000_项目模板 开始新视频）
└── skills/hot-science-video-skill/
    ├── SKILL.md / scripts/ / remotion/ / assets/ / tests/
```

- 共享素材库**只维护一份正式素材**；每张新图先进 `generated/`，检查通过再登记 `material-library.json` 并归档；水印/绿边/错误角色进 `rejected/` 且后续项目检索不到
- 角色、背景和通用道具**不会因为新建项目就复制一遍**
- skill 代码独立存放，更新渲染器所有项目共用

## 单一信息源铁律（最容易翻车的规则）

文件沿固定方向生成，**信息只在源文件改一次，其余全部派生、上游变了就重新生成**：

```
reference-analysis.json → project-plan.json → 故事脚本.md + qa/story-review/
→ audio/voice.wav + voice-alignment.json → scene-config.json → data/timeline.json
→ qa/final-frames/ + deliverables/
```

- 口播（project-plan.json 的 narration）是唯一文本源；改口播 = 重新生成故事脚本、重新配音、重新派生时间轴，**不许手改** timeline/字幕
- `build_timeline.py` 只从 scene-config.json + voice-alignment.json 派生，场景配置里**禁止写秒数/帧数**
- 人主要看：DESIGN.md、故事脚本.md、合成预览、最终字幕；机器文件负责可追溯

## 13 步流程（每步的产出与检查）

### 00｜初始化
复制 `C000_项目模板` 为 `C00X_标题`，填 project.json（问题、因果链、片尾问答）。

### 01｜拆参考片（可选，有参考视频才做）
```
./py skills/hot-science-video-skill/scripts/transcribe.py \
  --audio <参考视频> --word-level \
  --output-json 02_项目/C00X_xxx/data/reference-transcript.json \
  --output-txt 02_项目/C00X_xxx/script/参考转写.txt \
  --output-srt 02_项目/C00X_xxx/script/参考转写.srt
```
- **第一轮只做校对**（人名术语/数字单位/断句/漏字重复），不直接改稿
- 只提取四类信息进 reference-analysis.json：开头承诺、人物冲突、解释顺序、最终记忆点。原句/人物/例子全部重写
- 只输入主题时跳过本步

### 02｜一条视频只回答一个问题
- 因果链压成 3~5 步短链；三个检查：谁遇到问题 / 他做了什么 / 观众最后记住什么
- **把概念词拿掉还能复述 = 因果写顺**；复述只剩散词 = 继续改
- 知识类题材在写口播时**单独核事实**（定义和行为边界不随剧情变），画面做好再纠错返工大
- 口播定稿前**完整念一遍**：专业词卡住=不够口语；读完忘前半句=继续拆短
- 产出四份结果进 project-plan.json：完整口播、每段故事任务、需核验事实、片尾问题和答案

### 03｜按新信息拆画面（不按秒切）
每个小段问清：人物、动作、对象、状态 → 观众应该看见的关系。**新人物出现/动作改变/关键对象更换/因果推进才换画面**。按依赖顺序检查：口播原句 → 人物动作情绪 → 关键对象 → 人物对象关系 → 排除走错元素。缺人物=无叙事主体，缺对象=只剩角色表演。

### 04｜先查素材，再决定生图
- 检索看 角色身份→动作情绪→关键对象→画面用途→画幅与透明→水印质量
- 结果只有两种：准确就复用；关键语义不对就补新素材（**不追求复用率**，错图毁整段故事）
- 素材状态机：待确认 → 待处理 → 可使用 → 已淘汰（操作记入 data/material-operations.json）
- 同一张图不能跨剧情转折继续用（开心蟹老板不能充当害怕）

### 05｜角色、背景和道具分开处理
- **九宫格批量生图（省钱提速）**：一次生成 3×3 九宫格（9 个表情/姿势/道具变体）→ `split_grid.py` 分割成 9 张 → `upscale.py` 超分 2x（1k→2k，视频素材够用）→ 再抠图/质检。生图提示词要求"3x3 grid, 9 equal cells, white gap between cells"保证可切
  ```
  ./py skills/hot-science-video-skill/scripts/split_grid.py --input 01_素材库/generated/grid.png --out-dir 01_素材库/generated/split
  ./py skills/hot-science-video-skill/scripts/upscale.py --dir 01_素材库/generated/split --scale 2
  ```
- 角色走参考图生成（补动作）或规范素材库（稳定造型）；**同段故事造型必须一致**
- 背景/道具用 gen_image.py，提示词顺序：画面用途 → 主体 → 状态 → 构图视角 → 风格 → 背景边缘要求 → **禁止文字/水印/额外人物**
- 抠图 `matting.py` → 透明五项检查（vision_qa.py）：
  透明通道棋盘格画进像素 / 主体遮罩接近全空 / 绿边残留 / 内部空洞(手臂·把手缝隙) / 水印伪文字
- 背景不抠图：只交代地点气氛，人物道具都留在背景外
- 交付不丢原图：原图、透明图、用途说明可互相找到（material-operations.json）

### 06｜先摆静态画面，再加动画
- 四层：背景层 → 角色层 → 概念层（钱袋/账本/关系道具）→ 字幕层
- 三种布局：单主体 / 左右关系（人物一边道具一边留空隙）/ 过程关系（按阅读顺序排）
- 检查字幕安全区：不盖嘴部、手势、关键数字；道具不贴边；关掉字幕能看懂；脸/手/道具无遮挡
- 动画只做：侧向进入 / 淡出退出 / 轻微漂浮 / 场景切换——**服务信息顺序，不堆砌**

### 07｜先审融合画面，再做配音
- 每个语义画面生成融合预览（背景+角色+动作+情绪+全部道具）到 `qa/story-review/`，回写进故事脚本.md
- 逐张审（vision_qa.py 默认 checklist）：口播完整意思 / 角色动作情绪 / 道具准确 / 构图挡脸重叠贴边 / 素材质量
- **审稿不通过先定位来源**：口播不清→改故事稿；素材不准→重新检索；只有构图问题才在画面里挪位置
- 全部通过后看**全片联系表**：同一背景太久、表情连续重复、道具颜色过于接近
- 口播/角色/道具改动 → 对应预览**重新生成**，旧预览不算数

### 08｜声音决定字幕和画面时间
```
./py skills/hot-science-video-skill/scripts/doubao_tts.py \
  --text-file 02_项目/C00X_xxx/script/narration.txt \
  --output 02_项目/C00X_xxx/audio/voice.wav \
  --report 02_项目/C00X_xxx/audio/voice-alignment.json
```
- 豆包产出句段时间账本（voice-alignment.json）；需要词级高亮时再对 voice.wav 跑 transcribe.py --word-level
- 时间传递方向：旁白词语时间 → 字幕出现/高亮 → 语义画面起止 → 角色道具进入退出 → 音效位置
- **配音改动 = 旧字幕和画面时间整体作废**，从新音频重新生成（换一个数字停顿都可能变）
- 字幕三查：分句（一屏一句）/ 高亮（不提前抢字）/ 结束（不拖进下一句）——tests/check_subtitles.py

### 09｜Remotion 统一画面、字幕和声音
- scene-config.json（无时间）→ `python scripts/build_timeline.py --project 02_项目/C00X_xxx --fps 30` → timeline.json
- **渲染前必清双缓存**（素材 404 的根因，缺一不可）：
  ```
  cd skills/hot-science-video-skill/remotion
  rm -rf node_modules/.cache/webpack .remotion   # webpack 缓存→bundle 清单过期；.remotion→chrome 缓存 404
  ```
  原理：Remotion 的 staticFile URL 是清单驱动（bundle 时 index.html 内嵌 public 文件清单）；复用旧 bundle 时清单不含后加入素材 → 全部 404。清缓存重建 bundle 后清单含全部素材。**每次渲染（含预览帧）前都执行**。
- 渲染：`npx remotion render Video out/video.mp4 --props=<项目>/data/timeline.props.json`（build_timeline 生成 .props.json 包装版）
- 浏览器逐帧预览：`npx remotion studio`（局部预览省整片渲染等待）
- 数据缺一项**宁可报错也不要悄悄给随机默认值**

### 10｜片头、片尾和封面分别处理
- 片头：时长 + 要解释的问题（先不塞角色道具）
- 片尾：问答复习——问题→答案→少量结论，旁白完整念完，黑板**停留到最后一帧**（tests/check_outro.py）
- 封面单独制作（3:4，信息流点击率导向，同一套字体/角色/色彩）

### 11｜渲染成功后四遍检查
```
python scripts/qa_video.py --video .../out/video.mp4 --out-dir 02_项目/C00X_xxx/qa/final-frames --extract-every 2
```
1. **文件**：分辨率/帧率/编码/音轨/时长（ffprobe）
2. **画面**：黑帧、挡脸、重叠、字幕越界、末帧（ffmpeg 抽帧 + OpenCV）
3. **语义**：逐句口播对照可见角色道具 → qa/semantic-alignment-report.json（用 vision_qa.py + 素材记录；**随机抽帧只查构图，语义必须逐句看**）
4. **事实与权利**：专业表述、水印、来源、IP 使用范围（人工复核）

## 校验（tests/，每轮渲染后跑）
```
./py skills/hot-science-video-skill/tests/check_timeline.py --project 02_项目/C00X_xxx
./py skills/hot-science-video-skill/tests/check_subtitles.py --project 02_项目/C00X_xxx
./py skills/hot-science-video-skill/tests/check_materials.py --project 02_项目/C00X_xxx
./py skills/hot-science-video-skill/tests/check_outro.py --project 02_项目/C00X_xxx
```

## 常见错误（调试期实测踩过）
- 同一信息在 plan/字幕/时间轴三处手改 → 打架。**只改源文件**
- 角色动作和口播对不上、最后一段声音没结束黑板已消失、透明图残留底色、字幕盖住人物脚部——每项只改几行，漏掉都进成片
- 生成图后**必须**清元数据：非透明图 strip_metadata.py，透明图 clean_png.py（保留 alpha）

## 本机环境坑（2026-08 实测修复，改机器需重新核对）
- **PYTHONPATH 污染**：Hermes 会话注入 PYTHONPATH 指向 hermes venv，直接 `python` 会加载旧包。所有 python 命令必须用项目启动器 `./py`（自动 unset）
- **onnxruntime**：Python 3.12 下 1.28.0 DLL 加载失败 → 已固定 1.19.2（requirements.txt 未锁版本，重装后若 import 报 DLL 错就 `uv pip install --python .venv/Scripts/python.exe onnxruntime==1.19.2`）
- **Remotion 浏览器**：不要下载自带 Chrome Headless Shell（国内网络不可用），也不要指向本机 Chrome（132+ 移除旧 headless 模式）。已配置用 ms-playwright 缓存的 chrome-headless-shell（`chromium_headless_shell-1234\chrome-headless-shell-win64\chrome-headless-shell.exe`），换机器时先 `npx remotion browser ensure` 或改 remotion.config.ts 的路径
- **--props 结构**：`--props=xxx.json` 时 JSON 内容直接作为组件 props，timeline 字段必须包在 `{"timeline": {...}}` 里（build_timeline.py 输出的是 timeline 本体，渲染时用 `--props='{"timeline": <file>}'` 或命令行拼包）
- **webpack5 无 node polyfill**：Remotion 组件里禁止 import node 的 path/url 模块（Scene.tsx 的路径转换是纯字符串实现）
- **OpenCV 中文路径**：cv2.imread/imwrite 不支持中文路径 → 一律用 np.fromfile + imdecode / imencode + tofile（split_grid.py 已按此实现）
- **脚本项目根约定**：scripts/ 在 `skills/hot-science-video-skill/scripts/`，项目根 = `Path(__file__).resolve().parents[3]`（不是 parents[2]！后者指向 skills 目录）。新写脚本照抄

## 合规红线
使用现有 IP（海绵宝宝等）做公开发布和商业化时，必须确认素材来源、平台规定和授权范围。
题材可换：原创角色、历史人物、商业故事、城市发展——制作顺序不变。

## 连续生产
第一条视频的角色/背景/道具通过检查后，下一条先检索素材库，缺什么补什么——**速度从这里开始变化**。
