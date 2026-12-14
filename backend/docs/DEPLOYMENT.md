# 部署说明

## 本地免 Docker（推荐先跑通）

```bash
python -m venv .venv && source .venv/Scripts/activate
pip install -r backend/requirements.txt
python -m alembic upgrade head
python -m database.seeds.seed
cd backend/engines/ziwei && npm install && node sidecar.js   # 另开终端
uvicorn backend.api.main:app --reload --port 8000
cd apps/web && npm install && npm run dev
```

## Docker Compose

```bash
cd infrastructure/docker
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m database.seeds.seed
```

访问：用户端 5173、后台 5174、API 8000、紫微 sidecar 8791。

## 生产环境检查清单

- [ ] `DATABASE_URL` 指向 PostgreSQL，`APP_ENV=production`。
- [ ] 设置强随机 `JWT_SECRET` 与 `ENCRYPTION_KEY`（Fernet key）。
- [ ] CORS 白名单收敛到正式域名；关闭 docs。
- [ ] 支付接入微信支付/支付宝：服务端验签 + 主动查单 + 对账 + 退款流程。
- [ ] AI 供应商完成合规评估；配置备用模型、Token 预算与成本告警。
- [ ] 内容安全过滤、用户投诉处理、未成年人年龄门槛。
- [ ] 备案与许可评估：ICP、经营性互联网信息服务、生成式 AI 与算法备案。
- [ ] 备份策略与恢复演练；监控 API P95、错误率、任务失败率、AI 成本。
- [ ] 日志脱敏：出生资料、手机号、令牌不得入日志。

## 备份

`infrastructure/backup/` 预留备份脚本位置。正式方案：PostgreSQL 每日 `pg_dump` 全量 + WAL 归档，异地保留 30 天，每季度恢复演练。
