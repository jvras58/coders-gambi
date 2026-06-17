from pathlib import Path

from agno.agent import Agent
from agno.tools.e2b import E2BTools
from pydantic import BaseModel, Field

from src.agents.lint_fixer_agent import create_lint_fixer_agent
from src.config.llm import build_main_model, build_parser_model
from src.config.settings import settings
from src.skills.resolver import build_skills
from src.tools.agno_tools import ProjectWriterToolkit


SANDBOX_PROJECT_DIR = "/home/user/project"
MAX_LOG_BYTES = 4000


class VerifyResult(BaseModel):
    passed: bool = Field(description="True se o projeto subiu/buildou sem erro.")
    summary: str = Field(description="Resumo curto do que aconteceu (1-2 linhas).")
    log: str = Field(
        default="",
        description="Logs relevantes capturados durante a verificação.",
    )
    files_synced: int = Field(
        default=0,
        description="Quantos arquivos foram sincronizados de volta do sandbox.",
    )


def _upload_project_to_sandbox(e2b: E2BTools, output_dir: str) -> int:
    base = Path(output_dir).resolve()
    count = 0
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(base).as_posix()
        sandbox_path = f"{SANDBOX_PROJECT_DIR}/{rel}"
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = path.read_bytes().decode("utf-8", errors="replace")
        e2b.sandbox.files.write(sandbox_path, content)
        count += 1
    return count


def _sync_back_from_sandbox(e2b: E2BTools, output_dir: str) -> int:
    """Lê de volta os arquivos do sandbox e sobrescreve localmente.

    Itera apenas os paths que existiam localmente — ignora node_modules/, .next/,
    __pycache__/ etc criados durante boot ou instalação.
    """
    base = Path(output_dir).resolve()
    count = 0
    paths_snapshot = [p for p in base.rglob("*") if p.is_file()]
    for path in paths_snapshot:
        rel = path.relative_to(base).as_posix()
        sandbox_path = f"{SANDBOX_PROJECT_DIR}/{rel}"
        try:
            content = e2b.sandbox.files.read(sandbox_path)
        except Exception:
            continue
        path.write_text(content, encoding="utf-8")
        count += 1
    return count


def _lint_recipe(stack: str) -> str:
    if stack == "fastapi-api":
        return (
            f"FASE LINT (FastAPI). Em `{SANDBOX_PROJECT_DIR}`:\n"
            "  1. `pip install ruff`.\n"
            "  2. `ruff check --fix .` (auto-fix; exit ignorado).\n"
            "  3. `ruff format .` (auto-format; exit ignorado).\n"
            "  4. `ruff check .` — GATE: se exit != 0, REPROVA com o output stderr+stdout no `log`.\n"
            "Sucesso: passo 4 exit 0."
        )
    if stack == "next-shadcn":
        return (
            f"FASE LINT (Next.js). Em `{SANDBOX_PROJECT_DIR}`:\n"
            "  1. `npm install` (60-120s).\n"
            "  2. `npx prettier --write .` (exit ignorado).\n"
            "  3. `npx eslint --fix .` (exit ignorado).\n"
            "  4. `npx eslint .` — GATE: se exit != 0, REPROVA com o output no `log`.\n"
            "Sucesso: passos 1 e 4 exit 0."
        )
    return f"Stack desconhecida ({stack}). Rode lint equivalente."


def _boot_recipe(stack: str) -> str:
    if stack == "fastapi-api":
        return (
            f"FASE BOOT (FastAPI). Em `{SANDBOX_PROJECT_DIR}`:\n"
            "  1. `pip install -r requirements.txt`.\n"
            "  2. `run_background_command` com `uvicorn app.main:app --host 0.0.0.0 --port 8000`.\n"
            "  3. `run_command sleep 5`.\n"
            "  4. `run_command curl -sf http://localhost:8000/health`.\n"
            "  5. `kill_background_command`.\n"
            "Sucesso: passos 1 e 4 exit 0, curl retorna JSON com `\"status\":\"ok\"`."
        )
    if stack == "next-shadcn":
        return (
            f"FASE BOOT (Next.js). Em `{SANDBOX_PROJECT_DIR}`:\n"
            "  1. `npm run build`.\n"
            "Sucesso: exit 0, sem erros TypeScript no log."
        )
    return f"Stack desconhecida ({stack}). Rode boot equivalente."


def _run_phase(e2b: E2BTools, stack: str, phase: str, recipe: str) -> VerifyResult:
    """Invoca um Verify Agent num modo específico (lint ou boot)."""
    agent = Agent(
        name=f"Verify Agent ({phase})",
        role=f"Verifica fase {phase} do projeto",
        model=build_main_model(),
        parser_model=build_parser_model(),
        tools=[e2b],
        output_schema=VerifyResult,
        instructions=[
            f"Você verifica APENAS a fase `{phase}` do projeto em `{SANDBOX_PROJECT_DIR}`.",
            "Use as ferramentas E2B para executar comandos shell.",
            "Não escreva código novo. Apenas execute, observe e julgue.",
            "Capture stdout/stderr dos comandos relevantes e coloque no campo `log`.",
            "Se algum gate falhar, `passed=False` e explique no `summary`.",
        ],
        markdown=False,
    )

    response = agent.run(
        f"Execute esta fase agora e retorne VerifyResult.\n\nRecipe:\n{recipe}"
    )
    result = response.content
    if isinstance(result, VerifyResult):
        return result
    if isinstance(result, dict):
        return VerifyResult(**result)
    return VerifyResult(
        passed=False,
        summary=f"{phase} Agent não retornou VerifyResult estruturado.",
        log=str(result)[:MAX_LOG_BYTES],
    )


def _run_lint_fixer(stack: str, output_dir: str, lint_errors: str) -> None:
    """Invoca o Lint Fixer Agent localmente para corrigir o que o auto-fix não pegou."""
    skills = build_skills(stack=stack, features=[], database=None)
    writer = ProjectWriterToolkit(output_dir)
    fixer = create_lint_fixer_agent(skills=skills, writer=writer)
    truncated = lint_errors[:MAX_LOG_BYTES]
    fixer.run(
        "Os erros abaixo sobraram após o auto-fix do linter. "
        "Use `read_file` e `write_file` para corrigir SOMENTE os arquivos mencionados.\n\n"
        f"```\n{truncated}\n```"
    )


def run_verify(stack: str, output_dir: str) -> VerifyResult:
    """Roda lint loop (com Lint Fixer) e boot, num único sandbox E2B."""
    if not settings.e2b_api_key:
        return VerifyResult(
            passed=False,
            summary="E2B_API_KEY não configurada — verify pulado.",
            log="",
        )

    e2b = E2BTools(api_key=settings.e2b_api_key, timeout=600)

    try:
        e2b.sandbox.commands.run(f"mkdir -p {SANDBOX_PROJECT_DIR}")
        _upload_project_to_sandbox(e2b, output_dir)

        # Fase 1: lint com loop de Lint Fixer (loop só se LINT_FIXER_ENABLED)
        effective_max_fix = (
            settings.lint_fix_max_attempts if settings.lint_fixer_enabled else 0
        )
        lint_result: VerifyResult | None = None
        for fix_attempt in range(effective_max_fix + 1):
            lint_result = _run_phase(e2b, stack, "lint", _lint_recipe(stack))
            if lint_result.passed:
                break
            if fix_attempt >= effective_max_fix:
                tail = (
                    f"Lint reprovou após {fix_attempt + 1} tentativas (incluindo Lint Fixer)."
                    if settings.lint_fixer_enabled
                    else "Lint reprovou (Lint Fixer desabilitado)."
                )
                return VerifyResult(
                    passed=False,
                    summary=tail,
                    log=lint_result.log,
                )
            # Há mais chance: traz arquivos parcialmente lintados, deixa Lint Fixer atuar, re-sobe.
            try:
                _sync_back_from_sandbox(e2b, output_dir)
                _run_lint_fixer(stack, output_dir, lint_result.log)
                _upload_project_to_sandbox(e2b, output_dir)
            except Exception as exc:
                return VerifyResult(
                    passed=False,
                    summary=f"Lint Fixer falhou: {type(exc).__name__}",
                    log=f"{lint_result.log}\n[lint-fixer-error: {exc}]",
                )

        # Fase 2: boot
        boot_result = _run_phase(e2b, stack, "boot", _boot_recipe(stack))
        if boot_result.passed:
            try:
                boot_result.files_synced = _sync_back_from_sandbox(e2b, output_dir)
            except Exception as exc:
                boot_result.log = (boot_result.log or "") + f"\n[sync-back falhou: {exc}]"
        return boot_result
    finally:
        try:
            e2b.sandbox.kill()
        except Exception:
            pass
