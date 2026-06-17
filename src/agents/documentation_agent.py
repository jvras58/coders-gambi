from agno.agent import Agent
from agno.skills import Skills

from src.config.llm import build_main_model
from src.tools.agno_tools import ProjectWriterToolkit


def create_documentation_agent(skills: Skills, writer: ProjectWriterToolkit) -> Agent:
    return Agent(
        name="Documentation Agent",
        role="Gera README.md e documentação inicial",
        model=build_main_model(),
        skills=skills,
        tools=[writer],
        instructions=[
            "Escreva README.md e ARCHITECTURE.md chamando `write_file(...)`.",
            "Use o template da Skill de documentação.",
            "Inclua comandos de instalação e execução.",
            "Documente a estrutura de pastas baseada nos arquivos que o Code Agent escreveu.",
            "Use `list_written_files()` para entender a estrutura real antes de documentar.",
            "Inclua próximos passos sugeridos.",
        ],
    )
