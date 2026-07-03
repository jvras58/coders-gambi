import shutil
from pathlib import Path

from agno.team import Team

from src.agents.architecture_agent import create_architecture_agent
from src.agents.code_agent import create_code_agent
from src.agents.documentation_agent import create_documentation_agent
from src.agents.spec_agent import run_spec_agent
from src.agents.verify_agent import VerifyResult, run_verify
from src.config.llm import build_main_model
from src.config.settings import settings
from src.schemas.project import GenerateProjectRequest
from src.schemas.spec import ProjectSpec
from src.skills.resolver import build_skills
from src.skills.stack_matrix import resolve_stack
from src.tools.agno_tools import ProjectWriterToolkit


class GenerationFailed(Exception):
    """Levantado quando o team falhou em produzir um projeto válido após todas as tentativas."""

    def __init__(self, message: str, attempts: int, last_verify: VerifyResult | None):
        super().__init__(message)
        self.attempts = attempts
        self.last_verify = last_verify


def _clear_output_dir(output_dir: str) -> None:
    path = Path(output_dir)
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def _list_files(output_dir: str) -> list[str]:
    base = Path(output_dir)
    if not base.exists():
        return []
    return sorted(
        str(p.relative_to(base)).replace("\\", "/")
        for p in base.rglob("*")
        if p.is_file()
    )


def _create_team(
    stack: str, features: list[str], database: str | None, writer: ProjectWriterToolkit
) -> Team:
    skills = build_skills(stack=stack, features=features, database=database)

    return Team(
        name="Coding Multi-Agent MVP",
        model=build_main_model(),
        mode="coordinate",
        members=[
            create_architecture_agent(skills),
            create_code_agent(skills, writer),
            create_documentation_agent(skills, writer),
        ],
        instructions=[
            "Um SDD estruturado (spec) já foi gerado e resume os requisitos.",
            "O Architecture Agent deve propor a estrutura a partir do spec.",
            "O Code Agent deve escrever os arquivos via tool `write_file`.",
            "O Documentation Agent deve escrever README.md e ARCHITECTURE.md via `write_file`.",
            "Use as Skills da stack selecionada.",
            "O projeto gerado precisa subir limpo via verify (boot real em sandbox E2B).",
        ],
    )


def _run_team_once(
    stack: str,
    features: list[str],
    database: str | None,
    payload: GenerateProjectRequest,
    spec: ProjectSpec,
) -> list[str]:
    """Limpa output, instancia team e roda 1 vez. Retorna a lista de arquivos escritos."""
    _clear_output_dir(payload.output_dir)
    writer = ProjectWriterToolkit(payload.output_dir)
    team = _create_team(stack, features, database, writer)

    components = "\n".join(
        f"- {c.name} ({c.type}): {c.description}" for c in spec.components
    )
    criteria = "\n".join(f"- {c}" for c in spec.acceptance_criteria)

    prompt = (
        "Gere um projeto inicial com base neste SDD:\n\n"
        f"Resumo: {spec.summary}\n"
        f"Abordagem técnica: {spec.technical_approach}\n"
        f"Componentes:\n{components}\n"
        f"Critérios de aceite:\n{criteria}\n\n"
        f"Stack selecionada: {stack}\n"
        f"Features: {features}\n"
        f"Banco de dados: {database}\n\n"
        "O Code Agent deve usar `write_file` para criar TODOS os arquivos do projeto.\n"
        "O Documentation Agent deve usar `write_file` para README.md e ARCHITECTURE.md.\n"
        "Use as Skills carregadas para aplicar boas práticas da stack.\n"
    )

    team.run(prompt)
    return _list_files(payload.output_dir)


def _attempt_once(
    stack: str,
    features: list[str],
    database: str | None,
    payload: GenerateProjectRequest,
    spec: ProjectSpec,
) -> tuple[list[str], VerifyResult]:
    """Uma tentativa: roda o team e em seguida o verify."""
    files = _run_team_once(stack, features, database, payload, spec)
    if not files:
        return files, VerifyResult(
            passed=False,
            summary="Code Agent não escreveu nenhum arquivo.",
            log="",
        )
    verify = run_verify(stack=stack, output_dir=payload.output_dir)
    return files, verify


def run_coding_team(payload: GenerateProjectRequest) -> dict:
    spec = run_spec_agent(payload.description)
    decision = resolve_stack(
        spec=spec, description=payload.description, explicit=payload.stack
    )
    stack = decision.stack
    features = payload.features or spec.suggested_features
    database = payload.database or spec.suggested_database

    if not settings.verify_enabled:
        files = _run_team_once(
            stack=stack,
            features=features,
            database=database,
            payload=payload,
            spec=spec,
        )
        return {
            "stack": stack,
            "output_dir": payload.output_dir,
            "files": files,
            "agents_used": True,
            "verify_passed": False,
            "verify_skipped": True,
            "verify_summary": "Verify desabilitado por VERIFY_ENABLED=false.",
            "verify_log": "",
            "files_synced": 0,
            "attempts": 1,
            "spec_summary": spec.summary,
            "stack_reason": ", ".join(decision.reasons),
        }

    last_verify: VerifyResult | None = None
    last_error: str | None = None

    for attempt in range(1, settings.verify_max_attempts + 1):
        try:
            files, verify = _attempt_once(
                stack=stack,
                features=features,
                database=database,
                payload=payload,
                spec=spec,
            )
            last_verify = verify
            if verify.passed or verify.summary.startswith("E2B_API_KEY não configurada"):
                refreshed_files = _list_files(payload.output_dir) if verify.files_synced else files
                return {
                    "stack": stack,
                    "output_dir": payload.output_dir,
                    "files": refreshed_files,
                    "agents_used": True,
                    "verify_passed": verify.passed,
                    "verify_skipped": verify.summary.startswith("E2B_API_KEY"),
                    "verify_summary": verify.summary,
                    "verify_log": verify.log[:4000],
                    "files_synced": verify.files_synced,
                    "attempts": attempt,
                    "spec_summary": spec.summary,
                    "stack_reason": ", ".join(decision.reasons),
                }
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"

    summary = last_verify.summary if last_verify else (last_error or "falha desconhecida")
    raise GenerationFailed(
        message=(
            f"Falha após {settings.verify_max_attempts} tentativas. "
            f"Último resumo: {summary}"
        ),
        attempts=settings.verify_max_attempts,
        last_verify=last_verify,
    )
