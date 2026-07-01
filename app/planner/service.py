from app.core.enums import RiskLevel
from app.core.models import Plan, PlanStep, UserCommand
from app.safety.policies import safety_engine


class Planner:
    def create_plan(self, command: UserCommand) -> Plan:
        decision = safety_engine.evaluate_text(command.text)
        steps = [
            PlanStep(
                name="Safety review",
                description=decision.reason,
                order=0,
                risk_level=decision.risk_level,
                requires_confirmation=decision.requires_confirmation,
            ),
            PlanStep(
                name="Respond",
                description="Prepare a local-first assistant response.",
                order=1,
                risk_level=RiskLevel.LOW,
            ),
        ]
        return Plan(
            command_id=command.id,
            goal=command.text,
            steps=steps,
            risk_level=decision.risk_level,
            metadata={"permission_status": decision.status, "reason": decision.reason},
        )


planner = Planner()
