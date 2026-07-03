from typing import Literal

from pydantic import BaseModel, Field

from src.schemas.project import SupportedDatabase, SupportedStack


ComponentType = Literal["ui", "api", "service", "model", "utility"]


class SpecComponent(BaseModel):
    name: str = Field(description="Nome do componente/módulo.")
    type: ComponentType = Field(description="Categoria do componente.")
    description: str = Field(description="Responsabilidade do componente.")
    dependencies: list[str] = Field(
        default_factory=list,
        description="Outros componentes dos quais este depende.",
    )


class ProjectSpec(BaseModel):
    summary: str = Field(description="Resumo de 1-2 frases do que será construído.")
    technical_approach: str = Field(
        description="Abordagem técnica: estrutura, dados, integrações."
    )
    components: list[SpecComponent] = Field(
        description="Componentes/módulos necessários, cada um ligado a um requisito."
    )
    data_models: list[str] = Field(
        default_factory=list,
        description="Modelos de dados necessários (nome + campos principais).",
    )
    acceptance_criteria: list[str] = Field(
        description="Critérios observáveis e testáveis pelo Verify Agent."
    )
    suggested_stack: SupportedStack | None = Field(
        default=None,
        description="Sugestão de stack — sinal, não decisão final.",
    )
    suggested_database: SupportedDatabase | None = Field(
        default=None,
        description="Sugestão de banco de dados, se implícito na descrição.",
    )
    suggested_features: list[str] = Field(
        default_factory=list,
        description="Sugestão de features (ex: auth, crud, docker-compose).",
    )
