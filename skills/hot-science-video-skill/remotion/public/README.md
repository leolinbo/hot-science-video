# public 目录说明

Remotion 渲染所需的静态资源：

- `simhei.ttf`：**不随仓库分发**（中易黑体有商用版权）。渲染前请自行放入本目录
  - Windows 系统字体：`C:\Windows\Fonts\simhei.ttf` 复制到本项目
  - 或用开源字体（如 Noto Sans SC）替换，并同步修改 `src/SubtitleLayer.tsx` 的字体名
- `assets/`：素材库镜像，由 `scripts/sync_assets.py` 自动生成（git 忽略）
