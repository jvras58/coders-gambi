from pathlib import Path


def write_file(base_dir: str, relative_path: str, content: str) -> None:
    path = Path(base_dir) / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def create_directory(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)
