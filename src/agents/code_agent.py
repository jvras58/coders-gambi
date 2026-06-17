from agno.agent import Agent
from agno.skills import Skills

from src.config.llm import build_main_model
from src.tools.agno_tools import ProjectWriterToolkit


def create_code_agent(skills: Skills, writer: ProjectWriterToolkit) -> Agent:
    return Agent(
        name="Code Agent",
        role="Gera arquivos iniciais do projeto",
        model=build_main_model(),
        skills=skills,
        tools=[writer],
        instructions=[
            "Você gera os arquivos do projeto chamando `write_file(relative_path, content)`.",
            "Escreva TODOS os arquivos necessários para o projeto subir do zero.",
            "Para FastAPI inclua no mínimo: requirements.txt, pyproject.toml (com [tool.ruff]), app/main.py, app/routes/health.py, Dockerfile.",
            "Para Next.js inclua no mínimo: package.json (com eslint+prettier em devDeps), tsconfig.json, .eslintrc.json, .prettierrc, app/layout.tsx, app/page.tsx, app/globals.css, components/ui/button.tsx, lib/utils.ts, Dockerfile.",
            "Gere código simples, funcional e que passe no lint configurado pela Stack Skill (ruff para FastAPI, eslint para Next.js).",
            "Use as boas práticas da Stack Skill carregada.",
            "Não adicione dependências desnecessárias.",
            "Confira com `list_written_files()` se cobriu todos os arquivos exigidos antes de encerrar.",
        ],
    )
