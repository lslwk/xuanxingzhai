"""命理计算引擎统一接口。

四个体系各自独立实现，不共享错误的计算规则。
所有引擎必须：规则版本化、结果可复现、可被校验。
AI 只能解释这些结构化结果，不得自行编造星曜、五行、行星位置或牌面。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class EngineUnavailableError(RuntimeError):
    """引擎依赖的外部服务不可用（与用户输入无关）。"""


class MetaphysicsEngine(ABC):
    """所有命理引擎的统一契约。"""

    engine_type: str
    rule_version: str
    engine_version: str

    @abstractmethod
    def calculate(self, input_data: dict[str, Any], rule_version: str | None = None) -> dict[str, Any]:
        """根据标准化输入计算命盘。相同输入 + 相同规则版本必须返回相同结果。"""

    @abstractmethod
    def validate(self, result: dict[str, Any]) -> list[str]:
        """校验结果完整性，返回问题描述列表（空列表表示通过）。"""

    def explain(self, result: dict[str, Any]) -> dict[str, Any]:
        """提取可供 AI 引用的事实清单，禁止在此生成命理判断。"""
        return {"engine_type": self.engine_type, "facts": result}

    def descriptor(self) -> dict[str, str]:
        return {
            "engine_type": self.engine_type,
            "rule_version": self.rule_version,
            "engine_version": self.engine_version,
        }
