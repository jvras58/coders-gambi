from typing import Literal

from pydantic import BaseModel, Field


SupportedStack = Literal[
    "fastapi-api",
    "next-shadcn",
]

SupportedDatabase = Literal[
    "postgres",
    "sqlite",
]


class GenerateProjectRequest(BaseModel):
    description: str = Field(
        ...,
        min_length=10,
        description="Descrição do projeto que o usuário deseja gerar.",
    )
    stack: SupportedStack | None = Field(
        default=None,
        description="Stack do projeto a ser gerado.",
    )
    features: list[str] = Field(
        default_factory=list,
        description="Lista de features desejadas. Ex: crud, auth, docker-compose.",
    )
    database: SupportedDatabase | None = Field(
        default=None,
        description="Banco de dados desejado, se houver.",
    )
    output_dir: str = Field(
        default="generated-projects/generated-project",
        description="Diretório onde o projeto será gerado.",
    )


class GenerateProjectResponse(BaseModel):
    message: str
    stack: str
    output_dir: str
    files: list[str]
    agents_used: bool = Field(
        description="True se o team de agentes rodou e produziu os arquivos."
    )
    verify_passed: bool = Field(
        description="True se o Verify Agent confirmou que o projeto sobe."
    )
    verify_skipped: bool = Field(
        default=False,
        description="True se o verify foi pulado (ex: E2B_API_KEY ausente).",
    )
    verify_summary: str = Field(
        default="",
        description="Resumo curto do que o Verify Agent observou.",
    )
    verify_log: str = Field(
        default="",
        description="Logs capturados pelo Verify Agent (truncado).",
    )
    files_synced: int = Field(
        default=0,
        description="Quantos arquivos foram sincronizados de volta do sandbox após auto-fix do linter.",
    )
    attempts: int = Field(
        description="Quantas tentativas (1-3) foram necessárias até passar ou desistir."
    )
    spec_summary: str = Field(
        default="",
        description="Resumo do SDD gerado pelo Spec Agent.",
    )
    stack_reason: str = Field(
        default="",
        description="Por que a matriz heurística escolheu essa stack.",
    )
