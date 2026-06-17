from pathlib import Path

from agno.tools import Toolkit


class ProjectWriterToolkit(Toolkit):
    """Tool que permite ao agente escrever arquivos no diretório do projeto gerado."""

    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir).resolve()
        super().__init__(
            name="project_writer",
            tools=[self.write_file, self.read_file, self.list_written_files],
            instructions=(
                "Use `write_file(relative_path, content)` para criar/atualizar cada arquivo. "
                "Use `read_file(relative_path)` para ler um arquivo existente antes de "
                "reescrevê-lo. Use `list_written_files()` para ver tudo que já existe. "
                "Caminhos são relativos à raiz do projeto."
            ),
            add_instructions=True,
        )

    def write_file(self, relative_path: str, content: str) -> str:
        """Escreve `content` no arquivo `relative_path` dentro do projeto gerado.

        Cria diretórios pais automaticamente. Usa UTF-8.

        Args:
            relative_path: caminho relativo à raiz do projeto, ex: "app/main.py".
            content: conteúdo textual completo do arquivo.

        Returns:
            Mensagem confirmando o caminho absoluto escrito.
        """
        target = (self.base_dir / relative_path).resolve()
        if self.base_dir not in target.parents and target != self.base_dir:
            return f"ERRO: caminho {relative_path} escapa do diretório do projeto."
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"OK: {relative_path} ({len(content)} bytes)"

    def read_file(self, relative_path: str) -> str:
        """Lê o conteúdo de um arquivo existente no projeto gerado.

        Args:
            relative_path: caminho relativo, ex: "app/main.py".

        Returns:
            Conteúdo do arquivo, ou mensagem de erro se não existir.
        """
        target = (self.base_dir / relative_path).resolve()
        if self.base_dir not in target.parents and target != self.base_dir:
            return f"ERRO: caminho {relative_path} escapa do diretório do projeto."
        if not target.exists():
            return f"ERRO: arquivo {relative_path} não existe."
        return target.read_text(encoding="utf-8")

    def list_written_files(self) -> str:
        """Lista todos os arquivos escritos até agora no projeto gerado."""
        if not self.base_dir.exists():
            return "(nenhum arquivo escrito ainda)"
        files = sorted(
            str(p.relative_to(self.base_dir))
            for p in self.base_dir.rglob("*")
            if p.is_file()
        )
        if not files:
            return "(nenhum arquivo escrito ainda)"
        return "\n".join(files)
