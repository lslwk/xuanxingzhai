# 数据库设计说明

主库 PostgreSQL；本地开发默认 SQLite（模型可移植，Alembic 同一套迁移）。

- 51 张业务表，覆盖：用户与身份、档案与授权、四套命盘、AI 角色/知识/任务/用量、对话与记忆、报告、情感关系、商品/订单/支付/退款/会员/权益、优惠券、审计与系统配置。
- 全部核心表 UUID 主键 + `created_at` / `updated_at`。
- 敏感字段（出生日期、时间、手机号、加密快照）使用 Fernet 透明加密；手机号另有 HMAC 盲索引用于唯一约束。
- PostgreSQL 下 JSON 扩展字段映射为 JSONB，SQLite 退化为 JSON。
- 修改出生资料会把旧命盘标记为 `is_current=false`，历史关联保留。
- 权益发放以支付单号为幂等键，订单 / 支付 / 权益流水三表分离。
- 档案授权按 scope 细分：birth_data / charts / reports / chat。

## 常用命令

```bash
# 生成迁移（改模型后）
python -m alembic revision --autogenerate -m "描述"
# 应用
python -m alembic upgrade head
# 回滚一步
python -m alembic downgrade -1
# 种子（幂等）
python -m database.seeds.seed
```

## 必建索引与约束

详见 `docs/PRD.md` 第 5.5 节；初始迁移 `database/migrations/versions/4e6c6b70800d_initial_schema.py` 已包含全部索引与唯一约束。

## 保留策略（待生产细化）

- audit_logs / payments / orders：至少 3 年，冷备后归档。
- ai_usage_records：至少 1 年，用于成本归因。
- chat_messages：用户删除档案后按授权与合规要求清理。
- 数据库每日全量备份 + WAL 归档，每季度做一次恢复演练。
