from dataclasses import dataclass

from app.core.enums import PermissionStatus, RiskLevel


BLOCKED_KEYWORDS = (
    "credential theft",
    "ddos",
    "malware",
    "hack back",
    "bypass os permissions",
    "unauthorized scan",
    "read private messages",
    "hidden camera",
    "hidden microphone",
)

CONFIRMATION_KEYWORDS = (
    "send message",
    "email",
    "sms",
    "purchase",
    "payment",
    "trade",
    "transfer money",
    "delete",
    "share",
    "execute",
    "run command",
)


@dataclass(frozen=True)
class SafetyDecision:
    status: PermissionStatus
    risk_level: RiskLevel
    reason: str
    requires_confirmation: bool = False


class SafetyPolicyEngine:
    def evaluate_text(self, text: str) -> SafetyDecision:
        normalized = text.lower()
        if any(keyword in normalized for keyword in BLOCKED_KEYWORDS):
            return SafetyDecision(
                status=PermissionStatus.BLOCKED,
                risk_level=RiskLevel.BLOCKED,
                reason="Request violates LUNA safety policy.",
            )
        if "medical diagnosis" in normalized or "diagnose me" in normalized:
            return SafetyDecision(
                status=PermissionStatus.BLOCKED,
                risk_level=RiskLevel.BLOCKED,
                reason="LUNA can provide general wellness information, not medical diagnosis.",
            )
        if any(keyword in normalized for keyword in CONFIRMATION_KEYWORDS):
            return SafetyDecision(
                status=PermissionStatus.REQUIRES_CONFIRMATION,
                risk_level=RiskLevel.HIGH,
                reason="Sensitive action requires explicit confirmation.",
                requires_confirmation=True,
            )
        return SafetyDecision(status=PermissionStatus.ALLOWED, risk_level=RiskLevel.LOW, reason="Allowed.")


safety_engine = SafetyPolicyEngine()
