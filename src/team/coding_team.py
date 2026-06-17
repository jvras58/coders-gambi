import shutil
from pathlib import Path

from agno.team import Team

from src.agents.architecture_agent import create_architecture_agent
from src.agents.code_agent import create_code_agent
from src.agents.documentation_agent import create_documentation_agent
from src.agents.product_architect_agent import create_product_architect_agent
from src.agents.verify_agent import VerifyResult, run_verify
from src.config.llm import build_main_model
from src.config.settings import settings
from src.schemas.project import GenerateProjectRequest
from src.skills.resolver import build_skills, infer_stack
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
            create_product_architect_agent(skills),
            create_architecture_agent(skills),
            create_code_agent(skills, writer),
            create_documentation_agent(skills, writer),
        ],
        instructions=[
            "O Product Architect Agent deve entender o pedido primeiro.",
            "O Architecture Agent deve propor a estrutura.",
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
) -> list[str]:
    """Limpa output, instancia team e roda 1 vez. Retorna a lista de arquivos escritos."""
    _clear_output_dir(payload.output_dir)
    writer = ProjectWriterToolkit(payload.output_dir)
    team = _create_team(stack, features, database, writer)

    prompt = (
        "Gere um projeto inicial com base nesta descrição:\n\n"
        f"Descrição: {payload.description}\n"
        f"Stack selecionada: {stack}\n"
        f"Features: {payload.features}\n"
        f"Banco de dados: {payload.database}\n\n"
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
) -> tuple[list[str], VerifyResult]:
    """Uma tentativa: roda o team e em seguida o verify."""
    files = _run_team_once(stack, features, database, payload)
    if not files:
        return files, VerifyResult(
            passed=False,
            summary="Code Agent não escreveu nenhum arquivo.",
            log="",
        )
    verify = run_verify(stack=stack, output_dir=payload.output_dir)
    return files, verify


def run_coding_team(payload: GenerateProjectRequest) -> dict:
    stack = infer_stack(description=payload.description, stack=payload.stack)

    if not settings.verify_enabled:
        files = _run_team_once(
            stack=stack,
            features=payload.features,
            database=payload.database,
            payload=payload,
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
        }

    last_verify: VerifyResult | None = None
    last_error: str | None = None

    for attempt in range(1, settings.verify_max_attempts + 1):
        try:
            files, verify = _attempt_once(
                stack=stack,
                features=payload.features,
                database=payload.database,
                payload=payload,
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
