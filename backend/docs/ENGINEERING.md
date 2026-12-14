# 知命 ZHIMING AI

AI 驱动的中国本土命理与个人数字命理服务平台。Web 首发，统一用户命理档案，四个独立专业计算引擎，AI 只做解释不参与排盘。

> 当前版本：V0.1.0（阶段 0 + 阶段 1 + 阶段 2 的工程基线）
> 产品基线见 [docs/PRD.md](docs/PRD.md)，实施状态见 [README.md](README.md)。

## 工程目录

```
zhiming/
├── apps/web/            # 用户端 Web（React + TypeScript + Vite）
├── apps/admin/          # 运营后台（React + TypeScript + Vite）
├── backend/             # FastAPI 模块化单体
│   ├── api/routers/     # HTTP 路由
│   ├── core/            # 配置、数据库、加密、鉴权
│   ├── engines/         # 八字 / 紫微 / 塔罗 / 占星
│   ├── ai/              # AI 编排与输出校验
│   └── models/          # 统一数据模型
├── database/            # Alembic 迁移 / 种子 / 测试数据
├── infrastructure/      # Docker / 监控 / 备份
├── docs/                # PRD、架构、数据库、API、引擎、部署
└── tests/               # 引擎与 API 测试
```

## 快速启动

```bash
# 1. Python 依赖
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash
pip install -r backend/requirements.txt

# 2. 数据库迁移 + 种子（默认 SQLite，免 Docker）
python -m alembic upgrade head
python -m database.seeds.seed

# 3. 紫微 sidecar（iztro 规则内核）
cd backend/engines/ziwei && npm install && node sidecar.js

# 4. API
uvicorn backend.api.main:app --reload --port 8000

# 5. 用户端
cd apps/web && npm install && npm run dev
```

管理后台账号（仅开发）：`admin@zhiming.cn` / `Zhiming@2026`

## 法律与合规提示

- 命理结果仅供娱乐与自我探索，不构成医疗、法律、投资等专业意见。
- 不得宣称 AI 命理结果能确定疾病、死亡、投资收益或婚姻结局。
- 出生信息属于敏感个人信息，最小化采集、加密存储、授权访问、可导出可删除。
- 生产上线前需评估 ICP 备案、经营性互联网信息服务许可、生成式 AI 服务与算法备案义务。
- 引擎依赖许可证：lunar-python（MIT）、iztro（MIT）、astronomy-engine（MIT）。
