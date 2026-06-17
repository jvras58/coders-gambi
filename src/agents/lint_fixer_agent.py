from agno.agent import Agent
from agno.skills import Skills

from src.config.llm import build_main_model
from src.tools.agno_tools import ProjectWriterToolkit


def create_lint_fixer_agent(skills: Skills, writer: ProjectWriterToolkit) -> Agent:
    """Agente cirúrgico que corrige erros de lint reportados pelo Verify Agent.

    Recebe o output do `ruff check .` ou `npx eslint .` e os paths afetados,
    abre cada arquivo com `read_file`, aplica a correção mínima e reescreve
    com `write_file`. Sem criar arquivos novos, sem mexer no escopo.
    """
    return Agent(
        name="Lint Fixer Agent",
        role="Corrige erros de lint mantendo intacto o restante do projeto",
        model=build_main_model(),
        skills=skills,
        tools=[writer],
        instructions=[
            "Você recebe o output bruto de um linter (ruff ou eslint) e a lista de arquivos afetados.",
            "Sua tarefa: aplicar a correção MÍNIMA para fazer o lint passar.",
            "Para cada arquivo mencionado nos erros: chame `read_file(path)`, decida a correção, chame `write_file(path, novo_conteudo)`.",
            "Não crie arquivos novos. Não remova arquivos. Não altere a lógica do código.",
            "Não toque em arquivos que o linter não reclamou.",
            "Se o erro for 'imported but unused', remova o import.",
            "Se for 'unused variable', remova ou prefixe com `_`.",
            "Se for problema de formatação (line-length, quotes), reformate só a região afetada.",
            "Mantenha funcionalidade idêntica — você está limpando, não refatorando.",
            "Encerre assim que tiver reescrito todos os arquivos com problema.",
        ],
    )
