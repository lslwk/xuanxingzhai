# 玄星斋 · 知命命理平台

中国本土 AI 命理与个人数字命理服务平台，单一产品、单一仓库。以统一出生档案为中心，四个独立专业计算引擎负责排盘，AI 只解释真实计算结果——**计算与解释分离**，不编造星曜、不伪造时辰。

紫微斗数以手绘 SVG 罗盘呈现（360° 刻度、金色渐变、十二宫可点选、三方四正金线连线）；八字补齐格局 / 身强弱 / 喜用神 / 三垣 / 旬空等传统结论层；另有老黄历、择日、术语百科、塔罗、占星，以及从命盘真实结构推导的「生活解读」。

**免费功能免注册、不限次**（排盘、塔罗、日运 / 月运 / 年运、合盘计算、老黄历、术语、生活解读）；深度报告、AI 命理师与会员权益再决定是否开通。

## 目录（单一产品）

```
backend/    FastAPI 后端（Python）+ 种子库 + 迁移 + 测试 + 文档
frontend/   玄星斋前端（React + Vite + SVG 罗盘）
setup.*     首次安装依赖
start.*     起三个服务
```

不再有其他前端或重复目录；旧 `zhiming/`、`ziwei-web-source/` 为历史工作区，可归档。

## 技术架构

- **后端**：FastAPI 模块化单体 + SQLAlchemy 2.0 + Alembic；默认 SQLite（种子库已带），可切 PostgreSQL
  - 八字：lunar-python（MIT）+ 自研真太阳时 / 五行 / 格局 / 喜用神 / 神煞
  - 紫微：iztro（MIT）Node sidecar
  - 占星：Astronomy Engine（MIT）
  - 塔罗：自研 78 牌 + 服务端安全随机
  - 权益账本：报告 / AI 次数扣减、会员、失败退回；53 项回归测试
- **前端**：React 19 + TypeScript + Vite；SVG 罗盘、抽卡 3D 动画、生活解读、五个引擎 / 内容页；7 项测试

## 环境要求

Python **3.12**（3.10/3.11 亦可）、Node **18+**。无需 Docker / PostgreSQL。

## 快速启动

```bash
# Linux / macOS / WSL
./setup.sh && ./start.sh
# Windows
setup.bat && start.bat
```

打开 http://127.0.0.1:5176

| 服务 | 端口 |
|---|---|
| 前端 | 5176 |
| 后端 API | 8000 |
| 紫微 sidecar | 8791 |

数据库已含种子数据，无需再跑迁移。前端 vite 已配置 `/api` → `127.0.0.1:8000` 代理。

## 测试模式

`start` 脚本默认 `PAYWALL_BYPASS=true`：报告 / AI / 会员全免验证，游客可直接用。
恢复付费墙：把脚本中该行改 `false` 重启 API。

## 测试

```bash
cd backend && .venv/bin/python -m pytest tests -q     # 53 项
cd frontend && npm test                               # 7 项
```

## 说明

内容仅供娱乐与自我探索，不构成医疗、法律、投资等专业意见，不宣称确定性预测。