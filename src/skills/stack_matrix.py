from dataclasses import dataclass, field

from pydantic import BaseModel, Field

from src.schemas.project import SupportedStack
from src.schemas.spec import ProjectSpec

DEFAULT_STACK: SupportedStack = "fastapi-api"


@dataclass(frozen=True)
class StackProfile:
    id: SupportedStack
    keywords: dict[str, float] = field(default_factory=dict)
    init_commands: list[str] = field(default_factory=list)
    config_commands: list[str] = field(default_factory=list)


STACK_PROFILES: list[StackProfile] = [
    StackProfile(
        id="fastapi-api",
        keywords={
            "api": 0.5,
            "python": 0.5,
            "fastapi": 0.8,
            "backend": 0.4,
            "rest": 0.4,
        },
        init_commands=["uv sync"],
        config_commands=["cp .env.example .env"],
    ),
    StackProfile(
        id="next-shadcn",
        keywords={
            "next": 0.8,
            "react": 0.5,
            "shadcn": 0.8,
            "dashboard": 0.4,
            "frontend": 0.4,
            "ui": 0.3,
        },
        init_commands=["npm install"],
        config_commands=["cp .env.example .env.local"],
    ),
]

_PROFILES_BY_ID = {profile.id: profile for profile in STACK_PROFILES}


class StackDecision(BaseModel):
    stack: SupportedStack
    score: float = Field(description="Score heurístico que decidiu a stack.")
    reasons: list[str] = Field(description="Sinais que levaram à escolha.")
    init_commands: list[str] = Field(description="Comandos de inicialização da stack.")
    config_commands: list[str] = Field(description="Comandos de configuração da stack.")


def _score(text: str, profile: StackProfile) -> tuple[float, list[str]]:
    hits = [keyword for keyword in profile.keywords if keyword in text]
    score = sum(profile.keywords[keyword] for keyword in hits)
    return score, hits


def resolve_stack(
    spec: ProjectSpec,
    description: str,
    explicit: SupportedStack | None,
) -> StackDecision:
    if explicit:
        profile = _PROFILES_BY_ID[explicit]
        return StackDecision(
            stack=explicit,
            score=1.0,
            reasons=["stack explícita no request"],
            init_commands=profile.init_commands,
            config_commands=profile.config_commands,
        )

    text = " ".join([description, spec.summary, spec.technical_approach]).lower()

    best_profile: StackProfile | None = None
    best_score = -1.0
    best_reasons: list[str] = []

    for profile in STACK_PROFILES:
        score, hits = _score(text, profile)
        reasons = list(hits)
        if spec.suggested_stack == profile.id:
            score += 0.5
            reasons.append("sugestão do Spec Agent")
        if score > best_score:
            best_profile, best_score, best_reasons = profile, score, reasons

    if best_profile is None or best_score <= 0:
        best_profile = _PROFILES_BY_ID[DEFAULT_STACK]
        best_score = 0.0
        best_reasons = ["default (nenhum sinal encontrado)"]

    return StackDecision(
        stack=best_profile.id,
        score=best_score,
        reasons=best_reasons,
        init_commands=best_profile.init_commands,
        config_commands=best_profile.config_commands,
    )
