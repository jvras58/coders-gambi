# SPEC.md — MVP Multi-Agent Coding System com Agno, FastAPI, uv, Docker e Stack Skills

---

## 0. Estado da Implementação

Esta seção documenta o que está implementado, o que mudou em relação à SPEC original, e o que ainda falta. As seções 1 a 33 abaixo são o **design original** preservado como histórico — leia-as junto com esta seção 0 pra entender as divergências intencionais.

### 0.1. Implementado conforme a SPEC original

- API HTTP com FastAPI (§7) e `pyproject.toml` com uv (§5).
- Endpoint `GET /health` e `POST /projects/generate` (§7.1, §7.2).
- Validação com Pydantic (§8) e configuração com pydantic-settings (§9).
- Aplicação FastAPI montada como descrito (§10).
- Quatro agentes Agno: Product Architect, Architecture, Code, Documentation (§11-15).
- Team em modo `coordinate` (§18).
- Stack Skill Registry com `skills/{base,stacks,databases,features}` (§16).
- Skill Resolver com `infer_stack` e `build_skills` (§17).
- Skills base: `architecture-patterns`, `code-standards`, `documentation-template` (§22).
- Stack Skills: `fastapi-api`, `next-shadcn` (§23, §24).
- Skills de databases (`postgres`, `sqlite`) e features (`auth`, `crud`, `docker-compose`) (§25).
- Geradores determinísticos para FastAPI e Next.js+shadcn (§ ausente; em `src/generators/`).
- Utilitário `project_writer.py` (§19).
- CLI principal `main.py` (§26).
- Dockerfile (§27), compose.yml (§28), .dockerignore (§29), README principal (§30).

### 0.2. Implementado além da SPEC original (extensões de escopo)

A SPEC §4 listava esses itens em **"Fora do MVP"**. Foram implementados depois por decisão durante a evolução:

- **Verify Agent** com E2BTools (cloud sandbox). Sobe o projeto gerado em `pip install + uvicorn + curl /health` (FastAPI) ou `npm install + npm run build` (Next.js). Em `src/agents/verify_agent.py`.
- **Lint gate** dentro do sandbox: `ruff check .` (FastAPI) e `npx eslint .` (Next.js), antecedido por auto-fix (`ruff check --fix` / `ruff format` / `prettier --write` / `eslint --fix`).
- **Lint Fixer Agent** — agente cirúrgico, dedicado a corrigir o que sobra do lint depois do auto-fix. Lê o output do linter, abre os arquivos afetados via `read_file` e reescreve via `write_file`. Em `src/agents/lint_fixer_agent.py`.
- **Loop de retry hierárquico**:
  - Interno (Lint Fixer): até 2 ciclos por tentativa antes do lint reprovar.
  - Externo (team inteiro): até 3 tentativas antes do verify reprovar definitivamente.
  - Hard fail: HTTP 500 após esgotar.
- **Sync de volta do sandbox**: após o boot passar, os arquivos lintados/formatados são lidos de volta e sobrescrevem o output local — o projeto final já vem polido.
- **Flags de desativação** (`VERIFY_ENABLED`, `LINT_FIXER_ENABLED`) para controle de custo de tokens.
- **ProjectWriterToolkit** (`src/tools/agno_tools.py`): expõe `write_file`, `read_file`, `list_written_files` como tools Agno para Code Agent, Documentation Agent e Lint Fixer Agent.

### 0.3. Mudanças importantes em relação à SPEC original

- **Provider LLM**: SPEC §5/§9 prevê OpenAI. Atualmente usa **Mistral** (`mistral-large` por default) via factory `src/config/llm.py`. O split `build_main_model() + build_parser_model()` resolve um bug específico do Mistral onde JSON-mode + tool calls no mesmo request retornam vazio (o `parser_model` do Agno delega a extração estruturada pra um segundo call sem tools).
- **Origem dos arquivos gerados**: SPEC §18 mostrava `team.run()` com retorno ignorado e geradores determinísticos sempre chamados. Atualmente: o **Code Agent escreve os arquivos via tool** (`write_file`), o Documentation Agent escreve README/ARCHITECTURE da mesma forma. Os geradores determinísticos em `src/generators/` foram **mantidos como código utilitário** (úteis para fallback/testes) mas **não são chamados** pelo `run_coding_team`.
- **Verify integrado ao retry**: SPEC §31 esperava apenas que arquivos fossem criados. Atualmente o critério de sucesso inclui passar pelo Verify Agent (boot real + lint). Falhar 3x → HTTP 500.
- **Response da API enriquecida**: além de `files`, retorna `agents_used`, `verify_passed`, `verify_skipped`, `verify_summary`, `verify_log`, `files_synced`, `attempts`.

### 0.4. Ainda fora do MVP (preservado da SPEC §4)

Não implementados, ficam para evolução futura:

- Security Agent.
- Docker Agent avançado.
- GithubTools / ConfluenceTools / NotionTools.
- Knowledge Base com PgVector ou LanceDB.
- RAG distribuído.
- Deploy automático.
- CI/CD.
- Publicação automática no GitHub.
- Interface web.
- Histórico de projetos gerados.
- Geração completa de CRUD nos projetos gerados.
- Autenticação completa nos projetos gerados.
- Banco de dados real nos projetos gerados (estrutura preparada, sem implementação concreta).
- Suporte a stacks além de `fastapi-api` e `next-shadcn`.

### 0.5. Estrutura real do repositório

```text
.
├── README.md
├── spec.md                          # este arquivo
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── compose.yml
├── pyproject.toml
├── uv.lock
├── main.py                          # CLI
├── src/
│   ├── api/
│   │   ├── app.py
│   │   └── routes.py
│   ├── schemas/
│   │   └── project.py
│   ├── config/
│   │   ├── settings.py
│   │   └── llm.py                   # factory de modelo (extensão)
│   ├── agents/
│   │   ├── product_architect_agent.py
│   │   ├── architecture_agent.py
│   │   ├── code_agent.py
│   │   ├── documentation_agent.py
│   │   ├── verify_agent.py          # extensão pós-SPEC
│   │   └── lint_fixer_agent.py      # extensão pós-SPEC
│   ├── team/
│   │   └── coding_team.py
│   ├── skills/
│   │   └── resolver.py
│   ├── generators/                  # utilitário, não chamado
│   │   ├── fastapi_generator.py
│   │   └── next_shadcn_generator.py
│   └── tools/
│       ├── agno_tools.py            # ProjectWriterToolkit (extensão)
│       └── project_writer.py
└── skills/
    ├── base/{architecture-patterns,code-standards,documentation-template}/SKILL.md
    ├── stacks/{fastapi-api,next-shadcn}/SKILL.md
    ├── databases/{postgres,sqlite}/SKILL.md
    └── features/{auth,crud,docker-compose}/SKILL.md
```

### 0.6. Variáveis de ambiente atuais

- `MISTRAL_API_KEY` (obrigatória se `VERIFY_ENABLED=true` ou se algum agente for invocado)
- `E2B_API_KEY` (obrigatória se `VERIFY_ENABLED=true`)
- `LLM_MODEL_ID` (default `mistral-large`)
- `LLM_TEMPERATURE` (default `0.7`)
- `GENERATED_PROJECTS_DIR` (default `./generated-projects`)
- `VERIFY_ENABLED` (default `true`)
- `LINT_FIXER_ENABLED` (default `true`)
- `VERIFY_MAX_ATTEMPTS` (default `3`)
- `LINT_FIX_MAX_ATTEMPTS` (default `2`)

---

## 1. Objetivo

Implementar um MVP de um sistema multi-agente usando **Agno** para gerar estruturas iniciais de projetos de software a partir de uma descrição em linguagem natural fornecida pelo usuário.

O sistema deve receber uma ideia de projeto, validar o payload, acionar agentes especializados, selecionar Skills adequadas à stack escolhida, gerar arquivos iniciais e criar documentação básica do projeto gerado.

Neste MVP, a aplicação principal será uma API construída com **FastAPI**. Essa API será a camada de entrada e orquestração do sistema, expondo endpoints para receber pedidos de geração de projetos e acionar os agentes do Agno.

O projeto deve usar:

* **Agno** para criação e coordenação dos agentes.
* **FastAPI** como interface HTTP da aplicação principal.
* **Pydantic** para validação de payloads.
* **pydantic-settings** para variáveis de ambiente.
* **uv** da Astral para gerenciamento de dependências.
* **Docker** para containerização.
* **Docker Compose** para execução local.
* **Skills locais** para boas práticas gerais e específicas por stack.

O foco é entregar um fluxo funcional de ponta a ponta, mantendo o escopo simples e extensível.

---

## 2. Visão Geral do MVP

O sistema funcionará assim:

```text
Usuário / Cliente HTTP
  ↓
FastAPI
  ↓
Validação com Pydantic
  ↓
Skill Resolver
  ↓
Agno Team
  ├── Product Architect Agent
  ├── Architecture Agent
  ├── Code Agent
  └── Documentation Agent
  ↓
Project Generator
  ↓
Projeto gerado em disco
```

O objetivo do MVP não é gerar sistemas completos de produção, mas sim uma base inicial funcional, bem estruturada e documentada para o usuário continuar desenvolvendo.

---

## 3. Decisões Consolidadas

### 3.1 Usar Agno

O Agno será usado para criar os agentes e o Team coordenado.

### 3.2 Usar FastAPI na aplicação principal

FastAPI será usado como a camada HTTP do sistema. Ela receberá os pedidos de geração de projeto e acionará a orquestração dos agentes.

### 3.3 Usar Pydantic

Pydantic será usado para validar os dados de entrada e saída da API.

### 3.4 Usar pydantic-settings

pydantic-settings será usado para carregar variáveis de ambiente como:

* `OPENAI_API_KEY`
* `MODEL_ID`
* `APP_ENV`
* `GENERATED_PROJECTS_DIR`

### 3.5 Usar uv da Astral

O projeto deve usar `uv` para instalação, sincronização e execução das dependências.

### 3.6 Usar Docker e Compose

A aplicação principal deve ser containerizada com Docker e executável localmente com Docker Compose.

### 3.7 Usar Stack Skills

O sistema deve ter Skills específicas por stack, para que cada projeto gerado siga boas práticas da tecnologia escolhida.

No MVP, implementar inicialmente:

* `fastapi-api`
* `next-shadcn`

Outras stacks ficam como evolução futura.

### 3.8 Geração determinística no MVP

Para garantir que o MVP funcione, a geração real dos arquivos pode ser feita por funções Python determinísticas após a execução dos agentes.

Os agentes ajudam a interpretar, organizar e decidir, mas o MVP não deve depender exclusivamente da LLM para escrever arquivos corretamente.

---

## 4. Escopo do MVP

### Incluído no MVP

* API HTTP com FastAPI.
* Endpoint `GET /health`.
* Endpoint `POST /projects/generate`.
* Validação de payload com Pydantic.
* Configuração com pydantic-settings.
* Agentes com Agno.
* Team em modo coordenado.
* Skills locais.
* Stack Skill Registry.
* Skill Resolver.
* Skill base de arquitetura.
* Skill base de padrões de código.
* Skill base de documentação.
* Skill específica para FastAPI.
* Skill específica para Next.js + shadcn/ui.
* Geração de projeto FastAPI mínimo.
* Geração de projeto Next.js + shadcn/ui mínimo.
* README principal do sistema.
* README do projeto gerado.
* ARCHITECTURE.md do projeto gerado.
* Dockerfile da aplicação principal.
* compose.yml para execução local.
* .env.example.
* pyproject.toml com uv.

### Fora do MVP

* Security Agent completo.
* Test & Verify Agent completo.
* Docker Agent avançado.
* E2BTools.
* GithubTools.
* ConfluenceTools.
* NotionTools.
* Knowledge Base com PgVector.
* LanceDB.
* RAG distribuído.
* Deploy automático.
* CI/CD.
* Publicação automática no GitHub.
* Interface web.
* Histórico de projetos gerados.
* Geração completa de CRUD.
* Autenticação completa.
* Banco de dados real nos projetos gerados.

Esses pontos devem aparecer como evolução futura no README.

---

## 5. Stack Técnica da Aplicação Principal

Usar obrigatoriamente:

```text
Python >= 3.11
Agno
FastAPI
Uvicorn
Pydantic
pydantic-settings
python-dotenv
uv
Docker
Docker Compose
```

Dependências esperadas no `pyproject.toml`:

```toml
[project]
name = "multi-agent-coding-mvp"
version = "0.1.0"
description = "MVP de sistema multi-agente para geração de projetos usando Agno, FastAPI, uv e Docker"
requires-python = ">=3.11"
dependencies = [
    "agno",
    "fastapi",
    "uvicorn[standard]",
    "pydantic",
    "pydantic-settings",
    "openai",
]

[tool.uv]
package = false
```

---

## 6. Estrutura Esperada do Repositório

Criar a seguinte estrutura:

```text
multi-agent-coding-mvp/
├── README.md
├── SPEC.md
├── .env.example
├── .dockerignore
├── Dockerfile
├── compose.yml
├── pyproject.toml
├── uv.lock
├── main.py
├── src/
│   ├── api/
│   │   ├── app.py
│   │   └── routes.py
│   ├── schemas/
│   │   └── project.py
│   ├── agents/
│   │   ├── product_architect_agent.py
│   │   ├── architecture_agent.py
│   │   ├── code_agent.py
│   │   └── documentation_agent.py
│   ├── team/
│   │   └── coding_team.py
│   ├── skills/
│   │   └── resolver.py
│   ├── generators/
│   │   ├── fastapi_generator.py
│   │   └── next_shadcn_generator.py
│   ├── tools/
│   │   └── project_writer.py
│   └── config/
│       └── settings.py
└── skills/
    ├── base/
    │   ├── architecture-patterns/
    │   │   └── SKILL.md
    │   ├── code-standards/
    │   │   └── SKILL.md
    │   └── documentation-template/
    │       └── SKILL.md
    ├── stacks/
    │   ├── fastapi-api/
    │   │   └── SKILL.md
    │   └── next-shadcn/
    │       └── SKILL.md
    ├── databases/
    │   ├── postgres/
    │   │   └── SKILL.md
    │   └── sqlite/
    │       └── SKILL.md
    └── features/
        ├── auth/
        │   └── SKILL.md
        ├── crud/
        │   └── SKILL.md
        └── docker-compose/
            └── SKILL.md
```

Observação: no MVP, as Skills de databases e features podem existir como arquivos simples, mesmo que a geração completa ainda não implemente banco, CRUD ou autenticação.

---

## 7. API com FastAPI

A aplicação principal deve expor uma API HTTP simples.

### 7.1 Health Check

```http
GET /health
```

Resposta:

```json
{
  "status": "ok"
}
```

### 7.2 Gerar Projeto

```http
POST /projects/generate
```

Payload exemplo para FastAPI:

```json
{
  "description": "Quero criar uma API REST para cadastro de produtos, categorias e usuários, usando Python com FastAPI e PostgreSQL.",
  "stack": "fastapi-api",
  "features": ["crud"],
  "database": "postgres",
  "output_dir": "generated-projects/generated-api"
}
```

Payload exemplo para Next.js + shadcn/ui:

```json
{
  "description": "Quero criar um dashboard com Next.js, TypeScript, Tailwind e shadcn/ui.",
  "stack": "next-shadcn",
  "features": [],
  "database": null,
  "output_dir": "generated-projects/generated-dashboard"
}
```

Resposta esperada:

```json
{
  "message": "Projeto gerado com sucesso.",
  "stack": "fastapi-api",
  "output_dir": "generated-projects/generated-api",
  "files": [
    "README.md",
    "ARCHITECTURE.md",
    "requirements.txt",
    "app/main.py",
    "app/routes/health.py"
  ]
}
```

---

## 8. Schemas com Pydantic

Criar:

```text
src/schemas/project.py
```

Implementar:

```python
from typing import Literal

from pydantic import BaseModel, Field


SupportedStack = Literal[
    "fastapi-api",
    "next-shadcn",
]

SupportedDatabase = Literal[
    "postgres",
    "sqlite",
]


class GenerateProjectRequest(BaseModel):
    description: str = Field(
        ...,
        min_length=10,
        description="Descrição do projeto que o usuário deseja gerar.",
    )
    stack: SupportedStack | None = Field(
        default=None,
        description="Stack do projeto a ser gerado.",
    )
    features: list[str] = Field(
        default_factory=list,
        description="Lista de features desejadas. Ex: crud, auth, docker-compose.",
    )
    database: SupportedDatabase | None = Field(
        default=None,
        description="Banco de dados desejado, se houver.",
    )
    output_dir: str = Field(
        default="generated-projects/generated-project",
        description="Diretório onde o projeto será gerado.",
    )


class GenerateProjectResponse(BaseModel):
    message: str
    stack: str
    output_dir: str
    files: list[str]
```

Regras:

* Se `stack` vier `null`, tentar inferir pela descrição.
* Se não conseguir inferir, usar `fastapi-api` como padrão inicial.
* Validar `description` com tamanho mínimo.
* Não aceitar stack fora das opções do MVP.

---

## 9. Configurações com pydantic-settings

Criar:

```text
src/config/settings.py
```

Implementar:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Multi-Agent Coding MVP"
    app_env: str = "development"
    openai_api_key: str | None = None
    model_id: str = "gpt-4o"
    generated_projects_dir: str = "./generated-projects"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
```

Criar `.env.example`:

```env
APP_NAME=Multi-Agent Coding MVP
APP_ENV=development
OPENAI_API_KEY=your-openai-api-key
MODEL_ID=gpt-4o
GENERATED_PROJECTS_DIR=./generated-projects
```

---

## 10. Aplicação FastAPI

Criar:

```text
src/api/app.py
```

```python
from fastapi import FastAPI

from src.api.routes import router
from src.config.settings import settings

app = FastAPI(title=settings.app_name)

app.include_router(router)
```

Criar:

```text
src/api/routes.py
```

```python
from fastapi import APIRouter

from src.schemas.project import GenerateProjectRequest, GenerateProjectResponse
from src.team.coding_team import run_coding_team

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/projects/generate", response_model=GenerateProjectResponse)
def generate_project(payload: GenerateProjectRequest) -> GenerateProjectResponse:
    result = run_coding_team(payload)

    return GenerateProjectResponse(
        message="Projeto gerado com sucesso.",
        stack=result["stack"],
        output_dir=result["output_dir"],
        files=result["files"],
    )
```

---

## 11. Agentes do MVP

O sistema terá quatro agentes principais.

```text
Usuário
  ↓
FastAPI
  ↓
Product Architect Agent
  ↓
Team coordenado
  ├── Architecture Agent
  ├── Code Agent
  └── Documentation Agent
```

---

## 12. Product Architect Agent

Responsável por transformar a ideia inicial em requisitos mínimos.

Criar:

```text
src/agents/product_architect_agent.py
```

```python
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.skills import Skills

from src.config.settings import settings


def create_product_architect_agent(skills: Skills) -> Agent:
    return Agent(
        name="Product Architect Agent",
        role="Entende a ideia do usuário e transforma em requisitos mínimos",
        model=OpenAIChat(id=settings.model_id),
        skills=skills,
        instructions=[
            "Você é a porta de entrada do sistema.",
            "Entenda a ideia do projeto e organize os requisitos mínimos.",
            "Identifique stack, entidades, features e banco de dados quando possível.",
            "Mantenha o escopo simples e adequado a um MVP.",
            "Não gere código complexo demais.",
        ],
    )
```

Responsabilidades:

* Entender o tipo de projeto desejado.
* Identificar stack preferida.
* Identificar banco de dados, se houver.
* Identificar features desejadas.
* Gerar resumo estruturado para os demais agentes.

---

## 13. Architecture Agent

Criar:

```text
src/agents/architecture_agent.py
```

```python
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.skills import Skills

from src.config.settings import settings


def create_architecture_agent(skills: Skills) -> Agent:
    return Agent(
        name="Architecture Agent",
        role="Define estrutura e decisões técnicas do projeto gerado",
        model=OpenAIChat(id=settings.model_id),
        skills=skills,
        instructions=[
            "Defina uma arquitetura simples e clara.",
            "Use as Skills da stack selecionada.",
            "Gere uma estrutura de pastas coerente com a stack.",
            "Documente decisões no ARCHITECTURE.md.",
            "Evite arquiteturas complexas no MVP.",
        ],
    )
```

Responsabilidades:

* Propor estrutura de pastas.
* Aplicar boas práticas da stack escolhida.
* Explicar decisões técnicas.
* Manter simplicidade.

---

## 14. Code Agent

Criar:

```text
src/agents/code_agent.py
```

```python
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.skills import Skills

from src.config.settings import settings


def create_code_agent(skills: Skills) -> Agent:
    return Agent(
        name="Code Agent",
        role="Gera arquivos iniciais do projeto",
        model=OpenAIChat(id=settings.model_id),
        skills=skills,
        instructions=[
            "Gere código simples e funcional.",
            "Use as boas práticas da Stack Skill selecionada.",
            "Crie apenas o necessário para o MVP.",
            "Não adicione bibliotecas desnecessárias.",
            "Evite implementar features completas se não estiverem no escopo.",
        ],
    )
```

Responsabilidades:

* Gerar arquivos base.
* Seguir Skill da stack.
* Manter código simples.
* Criar exemplo funcional mínimo.

---

## 15. Documentation Agent

Criar:

```text
src/agents/documentation_agent.py
```

```python
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.skills import Skills

from src.config.settings import settings


def create_documentation_agent(skills: Skills) -> Agent:
    return Agent(
        name="Documentation Agent",
        role="Gera README.md e documentação inicial",
        model=OpenAIChat(id=settings.model_id),
        skills=skills,
        instructions=[
            "Gere documentação clara e objetiva.",
            "Use o template da Skill de documentação.",
            "Inclua comandos de instalação e execução.",
            "Documente a estrutura de pastas.",
            "Inclua próximos passos sugeridos.",
        ],
    )
```

Responsabilidades:

* Gerar README.
* Gerar ARCHITECTURE.md.
* Explicar como executar.
* Explicar estrutura.
* Listar próximos passos.

---

## 16. Stack Skill Registry

O sistema deve ter um registro de Skills por stack.

Motivação:

Cada stack possui convenções próprias. Um projeto FastAPI não deve seguir os mesmos padrões de um projeto Next.js. Por isso, o sistema deve carregar Skills específicas conforme a stack escolhida.

### Estrutura

```text
skills/
├── base/
│   ├── architecture-patterns/
│   ├── code-standards/
│   └── documentation-template/
├── stacks/
│   ├── fastapi-api/
│   └── next-shadcn/
├── databases/
│   ├── postgres/
│   └── sqlite/
└── features/
    ├── auth/
    ├── crud/
    └── docker-compose/
```

### Skills obrigatórias no MVP

```text
skills/base/architecture-patterns/
skills/base/code-standards/
skills/base/documentation-template/
skills/stacks/fastapi-api/
skills/stacks/next-shadcn/
```

### Skills opcionais no MVP

```text
skills/databases/postgres/
skills/databases/sqlite/
skills/features/auth/
skills/features/crud/
skills/features/docker-compose/
```

---

## 17. Skill Resolver

Criar:

```text
src/skills/resolver.py
```

```python
from agno.skills import Skills, LocalSkills

BASE_SKILLS = [
    "skills/base/architecture-patterns",
    "skills/base/code-standards",
    "skills/base/documentation-template",
]

STACK_SKILLS = {
    "fastapi-api": "skills/stacks/fastapi-api",
    "next-shadcn": "skills/stacks/next-shadcn",
}

DATABASE_SKILLS = {
    "postgres": "skills/databases/postgres",
    "sqlite": "skills/databases/sqlite",
}

FEATURE_SKILLS = {
    "auth": "skills/features/auth",
    "crud": "skills/features/crud",
    "docker-compose": "skills/features/docker-compose",
}


def infer_stack(description: str, stack: str | None) -> str:
    if stack:
        return stack

    normalized = description.lower()

    if "next" in normalized or "shadcn" in normalized or "react" in normalized:
        return "next-shadcn"

    if "fastapi" in normalized or "api" in normalized or "python" in normalized:
        return "fastapi-api"

    return "fastapi-api"


def resolve_skill_paths(
    stack: str,
    features: list[str],
    database: str | None,
) -> list[str]:
    paths = list(BASE_SKILLS)

    if stack in STACK_SKILLS:
        paths.append(STACK_SKILLS[stack])

    if database and database in DATABASE_SKILLS:
        paths.append(DATABASE_SKILLS[database])

    for feature in features:
        if feature in FEATURE_SKILLS:
            paths.append(FEATURE_SKILLS[feature])

    return paths


def build_skills(
    stack: str,
    features: list[str],
    database: str | None,
) -> Skills:
    skill_paths = resolve_skill_paths(
        stack=stack,
        features=features,
        database=database,
    )

    return Skills(
        loaders=[
            LocalSkills(path)
            for path in skill_paths
        ]
    )
```

---

## 18. Team com Agno

Criar:

```text
src/team/coding_team.py
```

```python
from agno.team import Team
from agno.models.openai import OpenAIChat

from src.agents.product_architect_agent import create_product_architect_agent
from src.agents.architecture_agent import create_architecture_agent
from src.agents.code_agent import create_code_agent
from src.agents.documentation_agent import create_documentation_agent
from src.config.settings import settings
from src.generators.fastapi_generator import generate_minimal_fastapi_project
from src.generators.next_shadcn_generator import generate_minimal_next_shadcn_project
from src.schemas.project import GenerateProjectRequest
from src.skills.resolver import build_skills, infer_stack


def create_coding_team(stack: str, features: list[str], database: str | None) -> Team:
    skills = build_skills(
        stack=stack,
        features=features,
        database=database,
    )

    product_architect_agent = create_product_architect_agent(skills)
    architecture_agent = create_architecture_agent(skills)
    code_agent = create_code_agent(skills)
    documentation_agent = create_documentation_agent(skills)

    return Team(
        name="Coding Multi-Agent MVP",
        model=OpenAIChat(id=settings.model_id),
        mode="coordinate",
        members=[
            product_architect_agent,
            architecture_agent,
            code_agent,
            documentation_agent,
        ],
        instructions=[
            "O Product Architect Agent deve entender o pedido primeiro.",
            "O Architecture Agent deve propor a estrutura.",
            "O Code Agent deve gerar os arquivos base.",
            "O Documentation Agent deve gerar README.md e ARCHITECTURE.md.",
            "Use as Skills da stack selecionada.",
            "Mantenha o resultado simples, funcional e adequado ao MVP.",
        ],
    )


def run_coding_team(payload: GenerateProjectRequest) -> dict:
    stack = infer_stack(
        description=payload.description,
        stack=payload.stack,
    )

    team = create_coding_team(
        stack=stack,
        features=payload.features,
        database=payload.database,
    )

    prompt = f"""
    Gere um projeto inicial com base nesta descrição:

    Descrição: {payload.description}
    Stack selecionada: {stack}
    Features: {payload.features}
    Banco de dados: {payload.database}
    Diretório de saída: {payload.output_dir}

    O resultado deve seguir o escopo do MVP.
    Use as Skills carregadas para aplicar boas práticas da stack.
    """

    team.run(prompt)

    if stack == "next-shadcn":
        files = generate_minimal_next_shadcn_project(payload.output_dir)
    else:
        files = generate_minimal_fastapi_project(payload.output_dir)

    return {
        "stack": stack,
        "output_dir": payload.output_dir,
        "files": files,
    }
```

---

## 19. Utilitário de Escrita

Criar:

```text
src/tools/project_writer.py
```

```python
from pathlib import Path


def write_file(base_dir: str, relative_path: str, content: str) -> None:
    path = Path(base_dir) / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def create_directory(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)
```

---

## Visão Geral

A aplicação utiliza Next.js com App Router, TypeScript e organização simples para componentes reutilizáveis.

## Estrutura

```text
app/
components/
lib/
```

## Responsabilidades

* `app/`: rotas, layout e páginas do Next.js.
* `components/ui/`: componentes visuais reutilizáveis.
* `lib/`: funções utilitárias.

## Decisões Técnicas

* Next.js foi usado como framework React.
* TypeScript foi usado por padrão.
* A estrutura segue o padrão de App Router.
* O alias `@/*` foi configurado para imports internos.
* O padrão de componentes segue a ideia do shadcn/ui.

---

## 22. Skills Base

### 22.1 architecture-patterns

Criar:

```text
skills/base/architecture-patterns/SKILL.md
```

```md
---
name: architecture-patterns
description: Orientações simples de arquitetura para geração de projetos.
---

# Architecture Patterns Skill

Use esta skill quando precisar propor estrutura de pastas, separação de responsabilidades e decisões arquiteturais simples.

## Regras

- Prefira simplicidade no MVP.
- Separe código por responsabilidade.
- Evite overengineering.
- Documente decisões no ARCHITECTURE.md.
- Use padrões coerentes com a stack escolhida.
- Não aplique Clean Architecture completa em projetos pequenos, a menos que o usuário peça.
```

### 22.2 code-standards

Criar:

```text
skills/base/code-standards/SKILL.md
```

```md
---
name: code-standards
description: Padrões simples de código para projetos gerados pelo MVP.
---

# Code Standards Skill

Use esta skill ao gerar arquivos de código.

## Regras

- Gere código simples e legível.
- Evite abstrações desnecessárias.
- Use nomes claros.
- Mantenha arquivos pequenos.
- Gere um exemplo funcional mínimo.
- Não implemente funcionalidades não solicitadas.
- Não adicione dependências desnecessárias.
```

### 22.3 documentation-template

Criar:

```text
skills/base/documentation-template/SKILL.md
```

```md
---
name: documentation-template
description: Template de documentação para projetos gerados.
---

# Documentation Template Skill

Use esta skill para gerar README.md e ARCHITECTURE.md.

## README deve conter

- Nome do projeto.
- Descrição.
- Stack.
- Como instalar.
- Como executar.
- Estrutura de pastas.
- Endpoint ou tela inicial, quando aplicável.
- Próximos passos.

## ARCHITECTURE.md deve conter

- Visão geral.
- Decisões técnicas.
- Estrutura de diretórios.
- Responsabilidade das camadas.
- Possíveis evoluções.
```

---

## 23. Stack Skill: FastAPI API

Criar:

```text
skills/stacks/fastapi-api/SKILL.md
```

````md
---
name: fastapi-api
description: Boas práticas para geração de APIs com FastAPI, Pydantic e organização modular.
---

# FastAPI API Skill

Use esta skill quando o projeto solicitado for uma API com Python e FastAPI.

## Regras

- Use FastAPI para expor endpoints HTTP.
- Use Pydantic para schemas de entrada e saída.
- Use pydantic-settings para variáveis de ambiente quando houver configuração.
- Organize a aplicação em múltiplos arquivos.
- Prefira uma estrutura simples no MVP.
- Crie uma rota `/health`.
- Evite banco de dados real se o usuário não pedir explicitamente.
- Se houver banco de dados, deixe a estrutura preparada, mas não implemente complexidade desnecessária.

## Estrutura recomendada

```text
app/
├── main.py
├── routes/
├── services/
├── models/
├── schemas/
└── config/
````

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
from fastapi import FastAPI

app = FastAPI(title="Generated API")


@app.get("/health")
def health_check():
    return {"status": "ok"}
```

---

## 24. Stack Skill: Next.js + shadcn/ui

Criar:

```text
skills/stacks/next-shadcn/SKILL.md
````

````md
---
name: next-shadcn
description: Boas práticas para geração de aplicações Next.js com App Router, TypeScript, Tailwind CSS e shadcn/ui.
---

# Next.js + shadcn/ui Skill

Use esta skill quando o projeto solicitado for uma aplicação frontend ou fullstack com Next.js e shadcn/ui.

## Regras

- Use Next.js com App Router.
- Use TypeScript por padrão.
- Use Tailwind CSS.
- Use shadcn/ui para componentes visuais.
- Use alias `@/*` para imports internos.
- Separe componentes reutilizáveis em `components/`.
- Separe componentes de UI em `components/ui/`.
- Separe lógica utilitária em `lib/`.
- Evite criar arquitetura complexa demais no MVP.
- Gere uma tela inicial funcional.

## Estrutura recomendada

```text
app/
├── layout.tsx
├── page.tsx
├── globals.css
components/
├── ui/
└── shared/
lib/
├── utils.ts
public/
````

## Dependências comuns

```text
next
react
react-dom
typescript
tailwindcss
class-variance-authority
clsx
tailwind-merge
lucide-react
```

## Componentes iniciais sugeridos

* Button
* Card
* Input
* Label

## Exemplo de página inicial

```tsx
import { Button } from "@/components/ui/button"

export default function HomePage() {
  return (
    <main className="min-h-screen flex items-center justify-center">
      <div className="space-y-4 text-center">
        <h1 className="text-3xl font-bold">Generated App</h1>
        <p className="text-muted-foreground">
          Projeto gerado com Next.js e shadcn/ui.
        </p>
        <Button>Começar</Button>
      </div>
    </main>
  )
}
```


---

## 25. Skills de Database e Features

No MVP, essas Skills podem existir de forma simples para preparar expansão futura.

### 25.1 postgres

```text
skills/databases/postgres/SKILL.md
```

```md
---
name: postgres
description: Orientações para projetos que usam PostgreSQL.
---

# PostgreSQL Skill

Use esta skill quando o projeto solicitar PostgreSQL.

## Regras

- Não implemente banco completo no MVP se não for necessário.
- Prepare documentação e estrutura para futura conexão.
- Em projetos FastAPI, database.py pode ser criado em evolução futura.
- Em Docker Compose futuro, adicionar serviço postgres.
```

### 25.2 sqlite

```text
skills/databases/sqlite/SKILL.md
```

```md
---
name: sqlite
description: Orientações para projetos que usam SQLite.
---

# SQLite Skill

Use esta skill quando o projeto solicitar SQLite.

## Regras

- Use SQLite para MVPs locais e protótipos.
- Evite configuração complexa.
- Documente limitações para produção.
```

### 25.3 crud

```text
skills/features/crud/SKILL.md
```

```md
---
name: crud
description: Orientações para geração de CRUD básico.
---

# CRUD Skill

Use esta skill quando o usuário solicitar cadastro, listagem, edição ou remoção de entidades.

## Regras

- No MVP, não é obrigatório implementar CRUD completo.
- Identifique entidades principais.
- Prepare estrutura para rotas, services e schemas.
- Documente próximos passos para implementar CRUD real.
```

### 25.4 auth

```text
skills/features/auth/SKILL.md
```

```md
---
name: auth
description: Orientações para autenticação.
---

# Auth Skill

Use esta skill quando o usuário solicitar autenticação.

## Regras

- No MVP, o login sempre é feito por JWT com hash de senha.
- Documente a necessidade de login, sessão ou JWT.
- Adicione autenticação como próximo passo.
```

### 25.5 docker-compose

```text
skills/features/docker-compose/SKILL.md
```

```md
---
name: docker-compose
description: Orientações para projetos que precisam de Docker Compose.
---

# Docker Compose Skill

Use esta skill quando o projeto gerado precisar rodar com Docker Compose.

## Regras

- No MVP, Docker Compose completo para o projeto gerado pode ficar como evolução.
- Documente como poderia ser adicionado.
- A aplicação principal do sistema multi-agente deve ter Docker Compose funcional.
```

---

## 26. CLI Principal

Criar:

```text
main.py
```

CLI simples para uso local sem chamar HTTP diretamente.

```python
from src.schemas.project import GenerateProjectRequest
from src.team.coding_team import run_coding_team


def main() -> None:
    description = input("Descreva o projeto que você deseja gerar: ").strip()

    payload = GenerateProjectRequest(
        description=description,
        output_dir="generated-projects/generated-project",
    )

    result = run_coding_team(payload)

    print(f"Projeto gerado em: {result['output_dir']}")
    print("Arquivos principais:")

    for file in result["files"]:
        print(f"- {file}")


if __name__ == "__main__":
    main()
```

Executar:

```bash
uv run python main.py
```

---

## 27. Dockerfile

Criar:

```text
Dockerfile
```

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock* ./

RUN uv sync --frozen || uv sync

COPY . .

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "src.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 28. Docker Compose

Criar:

```text
compose.yml
```

```yaml
services:
  multi-agent-app:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: multi-agent-coding-mvp
    env_file:
      - .env
    ports:
      - "8000:8000"
    volumes:
      - ./generated-projects:/app/generated-projects
```

Executar:

```bash
docker compose up --build
```

Testar:

```bash
curl http://localhost:8000/health
```

---

## 29. .dockerignore

Criar:

```text
.dockerignore
```

```text
.venv
__pycache__
.pytest_cache
.mypy_cache
.ruff_cache
.git
.gitignore
.env
generated-projects
```

---

## 30. README Principal

Criar README principal com o conteúdo abaixo.

````md
# Multi-Agent Coding MVP com Agno

Sistema multi-agente simples para geração inicial de projetos de software a partir de uma descrição em linguagem natural.

O MVP usa Agno para coordenar agentes especializados em requisitos, arquitetura, código e documentação.

A aplicação expõe uma API com FastAPI, usa Pydantic para validação dos dados, pydantic-settings para variáveis de ambiente, uv para gerenciamento de dependências e Docker Compose para execução local.

## Arquitetura do MVP

```text
Usuário
  ↓
FastAPI
  ↓
Product Architect Agent
  ↓
Team coordenado
  ├── Architecture Agent
  ├── Code Agent
  └── Documentation Agent
````

## Stack Skills

O sistema usa Skills específicas por stack para aplicar boas práticas de cada tecnologia.

```text
skills/
├── base/
│   ├── architecture-patterns/
│   ├── code-standards/
│   └── documentation-template/
├── stacks/
│   ├── fastapi-api/
│   └── next-shadcn/
├── databases/
│   ├── postgres/
│   └── sqlite/
└── features/
    ├── auth/
    ├── crud/
    └── docker-compose/
```

## Como rodar localmente com uv

```bash
uv sync
uv run uvicorn src.api.app:app --reload
```

Testar:

```bash
curl http://localhost:8000/health
```

## Como rodar com Docker Compose

```bash
docker compose up --build
```

## Exemplo de uso pela API — FastAPI

```bash
curl -X POST http://localhost:8000/projects/generate \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Quero criar uma API REST para cadastro de produtos, categorias e usuários, usando Python com FastAPI e PostgreSQL.",
    "stack": "fastapi-api",
    "features": ["crud"],
    "database": "postgres",
    "output_dir": "generated-projects/generated-api"
  }'
```

Saída esperada:

```text
generated-projects/generated-api/
├── app/
│   ├── main.py
│   ├── routes/
│   │   └── health.py
│   ├── services/
│   ├── models/
│   └── schemas/
├── README.md
├── ARCHITECTURE.md
└── requirements.txt
```

## Como executar o projeto FastAPI gerado

```bash
cd generated-projects/generated-api
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Testar:

```bash
curl http://localhost:8000/health
```

Resposta:

```json
{
  "status": "ok"
}
```

## Exemplo de uso pela API — Next.js + shadcn/ui

```bash
curl -X POST http://localhost:8000/projects/generate \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Quero criar um dashboard com Next.js, TypeScript, Tailwind e shadcn/ui.",
    "stack": "next-shadcn",
    "features": [],
    "database": null,
    "output_dir": "generated-projects/generated-dashboard"
  }'
```

Saída esperada:

```text
generated-projects/generated-dashboard/
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   └── globals.css
├── components/
│   └── ui/
│       └── button.tsx
├── lib/
│   └── utils.ts
├── package.json
├── tsconfig.json
├── README.md
└── ARCHITECTURE.md
```

## Como executar o projeto Next.js gerado

```bash
cd generated-projects/generated-dashboard
npm install
npm run dev
```

## Como adicionar uma nova Stack Skill

Para adicionar uma nova stack:

1. Criar uma pasta em `skills/stacks/`.
2. Adicionar um `SKILL.md`.
3. Registrar a stack em `STACK_SKILLS` no arquivo `src/skills/resolver.py`.
4. Criar um generator em `src/generators/`.
5. Atualizar o `run_coding_team` para chamar o generator correto.

Exemplo futuro:

```text
skills/stacks/nestjs-api/
skills/stacks/rails-api/
skills/stacks/react-vite/
```

## Evoluções Futuras

* Test & Verify Agent.
* Docker Agent especializado.
* Security Agent.
* Knowledge Base com PgVector ou LanceDB.
* RAG com documentação técnica.
* Geração de testes unitários.
* Geração avançada de Dockerfile e compose para projetos gerados.
* Integração com GitHub.
* Publicação automática de documentação.
* Suporte a múltiplas stacks.
* Interface web.
* Histórico de projetos gerados.

````

---

## 31. Critérios de Aceite

O MVP será aceito se:

- O projeto executar localmente com:

```bash
uv run uvicorn src.api.app:app --reload
````

* O projeto executar com Docker Compose:

```bash
docker compose up --build
```

* A rota `/health` da aplicação principal retornar:

```json
{
  "status": "ok"
}
```

* O endpoint `POST /projects/generate` receber payload validado com Pydantic.
* O sistema usar `pydantic-settings` para carregar variáveis de ambiente.
* O sistema usar `uv` para gerenciar dependências.
* O sistema usar Agno para criar agentes.
* O sistema usar Team em modo coordenado.
* O sistema possuir Skills base.
* O sistema possuir Stack Skills:

  * `fastapi-api`
  * `next-shadcn`
* O sistema selecionar Skills conforme a stack.
* O sistema criar uma pasta de projeto gerado.
* Para stack `fastapi-api`, o projeto gerado conter:

  * `README.md`
  * `ARCHITECTURE.md`
  * `requirements.txt`
  * `app/main.py`
  * `app/routes/health.py`
* Para stack `next-shadcn`, o projeto gerado conter:

  * `README.md`
  * `ARCHITECTURE.md`
  * `package.json`
  * `app/layout.tsx`
  * `app/page.tsx`
  * `components/ui/button.tsx`
  * `lib/utils.ts`
* O README principal explicar:

  * arquitetura multi-agente;
  * uso de FastAPI;
  * uso de uv;
  * uso de Docker Compose;
  * uso de Skills;
  * uso de Stack Skills;
  * como adicionar nova stack.

---

## 32. Restrições Importantes

* Não implementar escopo avançado nesta versão.
* Não adicionar banco vetorial agora.
* Manter o código simples e fácil de entender.
* Priorizar um fluxo funcionando de ponta a ponta.

---

## 33. Resultado Esperado

Ao final, o repositório deve conter um MVP funcional de um sistema multi-agente com Agno, exposto via FastAPI, validado com Pydantic, configurado com pydantic-settings, gerenciado com uv e containerizado com Docker Compose.

O sistema deve conseguir transformar uma descrição simples em uma estrutura inicial de projeto, usando Stack Skills para aplicar boas práticas da stack escolhida.

Fluxo esperado:

```text
ideia do usuário
  → API FastAPI
  → validação com Pydantic
  → Skill Resolver
  → Stack Skills
  → agentes Agno
  → requisitos mínimos
  → arquitetura simples
  → código inicial
  → documentação
  → projeto executável
```
