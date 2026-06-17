---
name: fastapi-api
description: Boas práticas para geração de APIs com FastAPI, Pydantic e organização modular.
---

# FastAPI API Skill

Use esta skill quando o projeto solicitado for uma API com Python e FastAPI.

## Arquivos obrigatórios

O Code Agent precisa escrever, no mínimo:

- `requirements.txt`
- `pyproject.toml` (mesmo sem package, para hospedar a config do ruff)
- `app/main.py` (cria a instância FastAPI e inclui os routers)
- `app/routes/health.py` (endpoint `/health` retornando `{"status": "ok"}`)
- `Dockerfile` (necessário caso o projeto seja containerizado depois)

O Documentation Agent precisa escrever:

- `README.md`
- `ARCHITECTURE.md`

## Regras

- Use FastAPI para expor endpoints HTTP.
- Use Pydantic para schemas de entrada e saída.
- Use pydantic-settings para variáveis de ambiente quando houver configuração.
- Organize a aplicação em múltiplos arquivos.
- Prefira uma estrutura simples no MVP.
- A rota `/health` é obrigatória — ela é usada pelo Verify Agent.
- Evite banco de dados real se o usuário não pedir explicitamente.

## Estrutura recomendada

```text
app/
├── main.py
├── routes/
│   └── health.py
├── services/
├── models/
├── schemas/
└── config/
Dockerfile
requirements.txt
```

## Dependências recomendadas

```text
fastapi
uvicorn[standard]
pydantic
pydantic-settings
python-dotenv
```

## Exemplo mínimo

```python
# app/main.py
from fastapi import FastAPI
from app.routes.health import router as health_router

app = FastAPI(title="Generated API")
app.include_router(health_router)
```

```python
# app/routes/health.py
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok"}
```

## Dockerfile mínimo

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Lint obrigatório (ruff)

O Verify Agent roda `ruff check --fix .` + `ruff format .` (auto-corrige o que dá) e depois `ruff check .` como gate. Se sobrar erro, um **Lint Fixer Agent** dedicado entra: ele lê o output do ruff, abre os arquivos afetados e reescreve com correções mínimas (sem mudar lógica). Até 2 ciclos de fix por tentativa antes do verify reprovar. Os arquivos corrigidos voltam pro output local após passar.

O Code Agent deve incluir esta seção no `pyproject.toml` (em adição a qualquer outra config):

```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
ignore = []

[tool.ruff.format]
quote-style = "double"
```

Regras a respeitar antes de chamar `write_file`:

- imports ordenados (ruff `I`)
- sem variáveis ou imports não usados (ruff `F`)
- linhas até 100 caracteres
- usar sintaxe Python 3.11+ (ruff `UP`)
- sem bugs óbvios de estilo/segurança (ruff `B`)
- nomes em `snake_case` para funções/variáveis, `PascalCase` para classes

## Critério do Verify Agent

O sandbox roda nessa ordem:

1. `pip install ruff`
2. `ruff check --fix .` (auto-corrige — exit code ignorado)
3. `ruff format .` (auto-formata — exit code ignorado)
4. `ruff check .` — **gate**: deve exit 0 (auto-fix consertou tudo que dava)
5. `pip install -r requirements.txt`
6. uvicorn em background
7. `curl /health` → JSON com `"status":"ok"`

Passos 4, 5 e 7 com exit != 0 reprovam o verify. Quando passa, os arquivos corrigidos pelos passos 2 e 3 voltam pro projeto local automaticamente.
