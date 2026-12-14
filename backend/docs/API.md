# API 设计说明

Base URL：`/api/v1`，交互 JSON。除认证接口外均返回 `{code:0, message:"ok", data:...}`；`TokenResponse` 与任务查询为裸对象。

认证：`Authorization: Bearer <access_token>`。管理后台接口需要用户 `is_admin=true`。

## 路由清单

| 分组 | 主要接口 |
| --- | --- |
| 系统 | GET `/health`、`/public/config`、`/public/engines`、`/public/home` |
| 认证 | POST `/auth/register`、`/auth/login`、`/auth/refresh`；GET `/auth/me` |
| 档案 | GET/POST `/profiles`；GET/PUT/DELETE `/profiles/{id}`；GET `/profiles/{id}/charts` |
| 八字 | POST `/calc/bazi` |
| 紫微 | POST `/calc/ziwei` |
| 占星 | POST `/calc/astrology` |
| 塔罗 | POST `/calc/tarot`；GET `/calc/tarot/history`、`/calc/tarot/history/{id}` |
| 报告 | POST `/reports`；GET `/reports`、`/reports/{id}`、`/reports/tasks/{id}` |
| AI 命理师 | GET `/agents`、`/agents/{code}`；POST/GET `/agents/sessions`；POST `/agents/sessions/{id}/messages` |
| 运势 | GET `/fortune/{period}?profile_id=&engine=`（daily/monthly/yearly） |
| 关系 | POST/GET `/relationships`；GET `/relationships/{id}` |
| 商业 | GET `/commerce/products`；POST/GET `/commerce/orders`；POST `/commerce/payments`；POST `/commerce/payments/mock/callback`；GET `/commerce/membership`；POST `/commerce/refunds` |
| 管理 | GET `/admin/overview`、`/users`、`/orders`、`/engine-rules`、`/agents`、`/products`、`/ai-usage`、`/audit-logs` |

## 异步任务

`POST /reports` 返回 `{task_id, report_id}`（202），前端通过 `GET /reports/tasks/{task_id}` 轮询 `pending → running → succeeded/failed`，再取报告内容。后续可替换为 SSE。

## 支付状态机

```
created → pending_payment → paid → delivering → completed
                    ↘ failed / cancelled
paid → refunding → refunded
```

发放权益只发生在服务端回调中，并以 `payment:{payment_no}` 作为幂等键。生产环境必须验签 + 主动查单；开发环境 `mock` 回调用 HMAC 签名（仅 production 校验）。

## 错误格式

```json
{"code": 401, "message": "账号不可用"}
```

请求校验失败返回 422，带 `errors` 数组。
