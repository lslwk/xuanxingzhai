"""统一数据模型导出。

导入本模块即注册全部表，供 Alembic autogenerate 与 create_all 使用。
"""

from backend.core.database import Base
from backend.models.ai import (
    AiAgent,
    AiAgentVersion,
    AiTask,
    AiUsageRecord,
    KnowledgeChunk,
    KnowledgeDocument,
    ModelConfig,
    ModelProvider,
    PromptVersion,
)
from backend.models.astrology import NatalAspect, NatalChart, NatalHouse, NatalPlanet
from backend.models.bazi import BaziChart, BaziLuckCycle, BaziPillar
from backend.models.chat import (
    ChatMessage,
    ChatSession,
    Report,
    ReportAsset,
    ReportTemplate,
    UserMemory,
)
from backend.models.commerce import (
    AuditLog,
    Coupon,
    EngineRuleVersion,
    EntitlementTransaction,
    Membership,
    Order,
    Payment,
    Product,
    ProductPrice,
    Refund,
    Relationship,
    RelationshipParticipant,
    SystemConfig,
    UserCouponClaim,
)
from backend.models.identity import Consent, User, UserAuthIdentity, UserSetting
from backend.models.profile import Profile, ProfileAccessGrant, ProfileBirthData
from backend.models.tarot import (
    DivinationCardDraw,
    DivinationRecord,
    TarotCard,
    TarotDeck,
    TarotSpread,
)
from backend.models.ziwei import ZiweiChart, ZiweiPalace, ZiweiStar
from backend.models.growth import CheckIn, Invite, ReferralCode

__all__ = [
    "Base",
    # identity
    "User",
    "UserAuthIdentity",
    "UserSetting",
    "Consent",
    # profile
    "Profile",
    "ProfileBirthData",
    "ProfileAccessGrant",
    # bazi
    "BaziChart",
    "BaziPillar",
    "BaziLuckCycle",
    # ziwei
    "ZiweiChart",
    "ZiweiPalace",
    "ZiweiStar",
    # astrology
    "NatalChart",
    "NatalPlanet",
    "NatalHouse",
    "NatalAspect",
    # tarot
    "TarotDeck",
    "TarotCard",
    "TarotSpread",
    "DivinationRecord",
    "DivinationCardDraw",
    # ai
    "ModelProvider",
    "ModelConfig",
    "PromptVersion",
    "AiAgent",
    "AiAgentVersion",
    "KnowledgeDocument",
    "KnowledgeChunk",
    "AiTask",
    "AiUsageRecord",
    # chat & report
    "ChatSession",
    "ChatMessage",
    "UserMemory",
    "ReportTemplate",
    "Report",
    "ReportAsset",
    # relationship
    "Relationship",
    "RelationshipParticipant",
    # commerce
    "Product",
    "ProductPrice",
    "Order",
    "Payment",
    "Refund",
    "Membership",
    "EntitlementTransaction",
    # ops & system
    "Coupon",
    "UserCouponClaim",
    "AuditLog",
    "SystemConfig",
    "EngineRuleVersion",
    # growth
    "CheckIn",
    "ReferralCode",
    "Invite",
]
