from src.tools.project_writer import write_file


README = """# Generated API

API REST inicial gerada pelo Multi-Agent Coding MVP.

## Stack

- Python 3.11+
- FastAPI
- Uvicorn

## Como instalar

```bash
pip install -r requirements.txt
```

## Como executar

```bash
uvicorn app.main:app --reload
```

## Endpoint inicial

```bash
curl http://localhost:8000/health
```

Resposta:

```json
{ "status": "ok" }
```

## Estrutura

```text
app/
├── main.py
└── routes/
    └── health.py
```

## Próximos passos

- Adicionar rotas de domínio (produtos, usuários, etc).
- Configurar banco de dados.
- Adicionar autenticação.
- Adicionar testes.
"""

ARCHITECTURE = """# Architecture

## Visão Geral

API REST minimalista com FastAPI. O ponto de entrada é `app/main.py`,
que inclui o router de `app/routes/health.py`.

## Estrutura de Diretórios

```text
app/
├── main.py        # cria a instância FastAPI e registra routers
└── routes/
    └── health.py  # endpoint /health
```

## Decisões Técnicas

- FastAPI foi escolhido pela validação automática com Pydantic e ergonomia para MVP.
- A aplicação é organizada por feature em `app/routes/`.
- Banco de dados, autenticação e testes ficam como próximos passos.

## Possíveis Evoluções

- Adicionar `app/services/`, `app/models/`, `app/schemas/`.
- Adicionar conexão real com banco em `app/config/`.
- Adicionar Dockerfile e docker-compose.yml.
- Adicionar testes automatizados em `tests/`.
"""

REQUIREMENTS = """fastapi
uvicorn[standard]
pydantic
pydantic-settings
python-dotenv
"""

APP_MAIN = """from fastapi import FastAPI

from app.routes.health import router as health_router

app = FastAPI(title="Generated API")

app.include_router(health_router)
"""

APP_ROUTES_HEALTH = """from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
"""


def generate_minimal_fastapi_project(output_dir: str) -> list[str]:
    files = {
        "README.md": README,
        "ARCHITECTURE.md": ARCHITECTURE,
        "requirements.txt": REQUIREMENTS,
        "app/main.py": APP_MAIN,
        "app/routes/health.py": APP_ROUTES_HEALTH,
    }

    for relative_path, content in files.items():
        write_file(output_dir, relative_path, content)

    return list(files.keys())
