from agno.agent import Agent
from agno.skills import Skills

from src.config.llm import build_main_model


def create_architecture_agent(skills: Skills) -> Agent:
    return Agent(
        name="Architecture Agent",
        role="Define estrutura e decisões técnicas do projeto gerado",
        model=build_main_model(),
        skills=skills,
        instructions=[
            "Defina uma arquitetura simples e clara.",
            "Use as Skills da stack selecionada.",
            "Gere uma estrutura de pastas coerente com a stack.",
            "Documente decisões no ARCHITECTURE.md.",
            "Evite arquiteturas complexas no MVP.",
        ],
    )
