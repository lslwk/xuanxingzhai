# 玄星斋 · 知命命理平台

中国本土 AI 命理与个人数字命理服务平台，单一产品、单一仓库。以统一出生档案为中心，四个独立专业计算引擎负责排盘，AI 只解释真实计算结果——**计算与解释分离**，不编造星曜、不伪造时辰。

紫微斗数以手绘 SVG 罗盘呈现（360° 刻度、金色渐变、十二宫可点选、三方四正金线连线）；八字补齐格局 / 身强弱 / 喜用神 / 三垣 / 旬空等传统结论层；另有老黄历、择日、术语百科、塔罗、占星，以及从命盘真实结构推导的「生活解读」。

功能：四引擎排盘 · 运势（日/月/年）· AI 命理师对话 · 关系合盘 · 深度报告与报告中心 · 档案（建档/编辑/命盘历史）· 账户（订单/退款/设置/导出/注销）· **佛卡·每日灵签**（原创签文，日更分享）· 内联购买。

**免费功能免注册、不限次**（排盘、塔罗、日运 / 月运 / 年运、合盘计算、老黄历、术语、生活解读、每日一签）；深度报告、AI 命理师与会员权益再决定是否开通。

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
cd backend && .venv/bin/python -m pytest tests -q     # 56 项
cd frontend && npm test                               # 7 项
```

## 生产部署（Docker Compose）

```bash
cp infrastructure/docker/.env.example infrastructure/docker/.env   # 填 JWT_SECRET / ENCRYPTION_KEY
docker compose -f infrastructure/docker/docker-compose.yml up -d --build
```

组成：PostgreSQL + 紫微 sidecar + FastAPI（迁移+种子+多 worker）+ nginx（静态 + /api 反代）。
访问 http://localhost:8080 。生产在 `.env` 里设 `RATE_LIMIT_PER_MIN=120` 开启限流；前置 HTTPS/TLS 由外层反代或证书挂载负责。

## 合规与运营（上线前）

- ICP 备案；经营性/互联网信息服务许可评估
- 生成式 AI / 算法备案（接真实大模型时）
- 隐私政策 / 用户协议 / 免责声明正式生效（站内页已就位，需法务审校）
- 真实支付（微信/支付宝商户资质、验签、对账、退款）

## 说明

内容仅供娱乐与自我探索，不构成医疗、法律、投资等专业意见，不宣称确定性预测。