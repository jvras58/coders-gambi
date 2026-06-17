from agno.agent import Agent
from agno.skills import Skills

from src.config.llm import build_main_model


def create_product_architect_agent(skills: Skills) -> Agent:
    return Agent(
        name="Product Architect Agent",
        role="Entende a ideia do usuário e transforma em requisitos mínimos",
        model=build_main_model(),
        skills=skills,
        instructions=[
            "Você é a porta de entrada do sistema.",
            "Entenda a ideia do projeto e organize os requisitos mínimos.",
            "Identifique stack, entidades, features e banco de dados quando possível.",
            "Mantenha o escopo simples e adequado a um MVP.",
            "Não gere código complexo demais.",
        ],
    )
