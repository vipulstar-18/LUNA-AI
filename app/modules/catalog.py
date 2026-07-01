from typing import Any


MODULES: list[dict[str, Any]] = [
    {"id": "predictive", "name": "Predictive & Proactive Intelligence", "status": "scaffolded", "sensitive": False},
    {"id": "vision", "name": "Computer Vision & Visual Intelligence", "status": "permissioned", "sensitive": True},
    {"id": "emotional", "name": "Emotional Intelligence & Mental Health", "status": "supportive_only", "sensitive": True},
    {"id": "financial", "name": "Financial Intelligence", "status": "confirmation_required", "sensitive": True},
    {"id": "health", "name": "Health & Biometric Monitoring", "status": "no_diagnosis", "sensitive": True},
    {"id": "deep_web", "name": "Deep Web Intelligence", "status": "defensive_research_only", "sensitive": True},
    {"id": "relationships", "name": "Relationship & Social Intelligence", "status": "privacy_first", "sensitive": True},
    {"id": "creative", "name": "Creative Intelligence", "status": "enabled", "sensitive": False},
    {"id": "security_privacy", "name": "Security & Privacy Intelligence", "status": "enabled", "sensitive": True},
    {"id": "real_world", "name": "Real World Integration", "status": "confirmation_required", "sensitive": True},
    {"id": "analytics", "name": "Advanced Data Analytics", "status": "enabled", "sensitive": False},
    {"id": "language", "name": "Advanced Language Capabilities", "status": "enabled", "sensitive": False},
    {"id": "autonomous", "name": "Autonomous Agent Capabilities", "status": "permissioned", "sensitive": True},
    {"id": "learning", "name": "Learning & Adaptation", "status": "inspectable_memory", "sensitive": True},
    {"id": "communication", "name": "Communication Automation", "status": "drafts_only_until_confirmed", "sensitive": True},
    {"id": "device_sync", "name": "Device Sync", "status": "websocket_ready", "sensitive": True},
    {"id": "cyber_defense", "name": "Cyber Defense", "status": "defensive_only", "sensitive": True},
]
