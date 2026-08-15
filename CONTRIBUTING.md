# 贡献指南

感谢你愿意为 hot-science-video 贡献代码、文档或想法！

## 项目价值观

- **单一信息源**：信息只改一次，其余派生。新增数据文件前先想清楚"它是不是可以从别处派生？"
- **宁可报错也不悄悄给默认值**：数据缺一项就 `sys.exit`，不要悄悄补随机值
- **先审后做**：素材先审画面再配音；内容先出文案再生成

## 如何贡献

### 报告问题

- 使用 [GitHub Issues](https://github.com/) 提交
- 模板：环境（OS/Python/Node 版本）、复现步骤、期望结果、实际结果、日志
- 涉及密钥的问题一律脱敏（key 只显示前 4 位）

### 提交代码

1. Fork 仓库并创建分支：`feat/xxx` 或 `fix/xxx`
2. 遵循现有代码风格（Python 3.12 + type hints；组件不 import node 内置模块）
3. 新脚本必须通过 `python -m py_compile`；涉及时间轴的改动必须通过 `tests/` 校验器
4. 本地跑通 CI 对应步骤：
   ```bash
   python -m py_compile skills/hot-science-video-skill/scripts/*.py
   python -m py_compile skills/hot-science-video-skill/tests/*.py
   python scripts/validate_json.py   # 校验仓库内所有 JSON 可解析
   ```
5. 提交信息用 Conventional Commits：`feat:` / `fix:` / `docs:` / `chore:`

### 提交 PR

- PR 描述：改了什么、为什么、如何验证（附真实命令输出）
- 保持小而聚焦；一个 PR 解决一个问题

## 开发环境

见 [docs/02-环境搭建.md](docs/02-环境搭建.md)。

## 行为准则

见 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。
