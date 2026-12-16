"""全局配置。

所有可变配置通过环境变量注入，默认值仅用于本地开发。
生产环境必须显式设置 JWT_SECRET、ENCRYPTION_KEY、DATABASE_URL。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "知命 ZHIMING AI"
    app_env: str = Field(default="development", description="development/staging/production")
    api_prefix: str = "/api/v1"
    debug: bool = True

    # ---- 数据库 ----
    # 正式环境：postgresql+psycopg://user:pass@host:5432/zhiming
    # 本地免 Docker：sqlite:///./zhiming.db
    database_url: str = f"sqlite:///{ROOT_DIR / 'zhiming.db'}"

    # ---- 安全 ----
    jwt_secret: str = "dev-only-change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    refresh_token_expire_minutes: int = 60 * 24 * 30
    # 用于敏感字段加密（Fernet，32 字节 base64）。生产必须设置。
    encryption_key: str = ""
    # 用于手机号等盲索引的 HMAC 密钥
    blind_index_key: str = "dev-only-blind-index-key"

    # ---- CORS ----
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174"]

    # ---- 限流 ----
    # 每个 IP 每分钟最大请求数；0 表示关闭（本地开发默认关闭）。生产建议 120 左右。
    rate_limit_per_min: int = 0

    # ---- 命理引擎 ----
    # 紫微斗数使用 iztro（MIT）作为规则内核，通过 Node sidecar 调用
    ziwei_sidecar_url: str = "http://127.0.0.1:8791"
    ziwei_sidecar_timeout: float = 10.0
    bazi_rule_version: str = "bazi-2026.1"
    ziwei_rule_version: str = "ziwei-iztro-2.5.8"
    tarot_rule_version: str = "tarot-2026.1"
    astrology_rule_version: str = "astro-2026.1"

    # ---- AI ----
    # 未配置时使用规则化解读（只复述计算结果，不生成任何命理事实）
    ai_provider: str = "rules"  # rules / openai_compatible
    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_timeout: float = 60.0
    ai_max_tokens: int = 1600

    # ---- 支付 ----
    # mock 仅用于开发联调；生产需接入微信支付/支付宝并配置商户密钥
    payment_provider: str = "mock"

    # ---- 游客模式 ----
    # 免注册可浏览全站并无限次使用基础排盘与塔罗；深度报告、AI 命理师、合盘与会员权益要求注册。
    guest_enabled: bool = True
    guest_profile_limit: int = 5
    guest_ttl_days: int = 30
    # 4011=需注册，4012=超出游客暂存上限
    auth_required_code: int = 4011
    quota_exceeded_code: int = 4012

    # ---- 内容安全 ----
    enable_content_filter: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, v: object) -> object:
        if isinstance(v, str):
            return [item.strip() for item in v.split(",") if item.strip()]
        return v

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production:
        if settings.jwt_secret == "dev-only-change-me-in-production":
            raise RuntimeError("生产环境必须设置 JWT_SECRET")
        if not settings.encryption_key:
            raise RuntimeError("生产环境必须设置 ENCRYPTION_KEY")
    return settings


settings = get_settings()
