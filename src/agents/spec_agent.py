from agno.agent import Agent

from src.config.llm import build_main_model, build_parser_model
from src.schemas.spec import ProjectSpec


def create_spec_agent() -> Agent:
    return Agent(
        name="Spec Agent",
        role="Transforma a descrição do usuário num SDD estruturado",
        model=build_main_model(),
        parser_model=build_parser_model(),
        output_schema=ProjectSpec,
        instructions=[
            "Leia a descrição do usuário e produza um spec técnico estruturado (SDD).",
            "Cada componente deve corresponder a um requisito visível na descrição.",
            "Não invente entidades, telas ou features que o usuário não pediu.",
            "suggested_stack, suggested_database e suggested_features são apenas "
            "sugestões — a decisão final de stack é de um matcher determinístico, "
            "não sua.",
            "acceptance_criteria devem ser critérios observáveis, testáveis por "
            "um Verify Agent que sobe o projeto e roda lint/boot.",
            "Mantenha o escopo mínimo de um MVP. Não adicione fluxos não pedidos.",
        ],
        markdown=False,
    )


def run_spec_agent(description: str) -> ProjectSpec:
    agent = create_spec_agent()
    response = agent.run(
        f"Gere o SDD estruturado para este pedido:\n\n{description}"
    )
    result = response.content
    if isinstance(result, ProjectSpec):
        return result
    if isinstance(result, dict):
        return ProjectSpec(**result)
    raise ValueError("Spec Agent não retornou ProjectSpec estruturado.")
