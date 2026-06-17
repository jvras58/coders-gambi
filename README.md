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
Team coordenado (até 3 tentativas)
  ├── Product Architect Agent
  ├── Architecture Agent
  ├── Code Agent           → write_file no output_dir
  └── Documentation Agent  → write_file no output_dir
  ↓
Verify Agent — fase LINT (E2B sandbox)
  ├── auto-fix (ruff --fix / prettier --write + eslint --fix)
  ├── gate (ruff check / eslint .)
  └── se gate falhar → Lint Fixer Agent corrige (até 2 ciclos) → re-roda gate
  ↓
Verify Agent — fase BOOT (mesmo sandbox)
  ├── pip install + uvicorn + curl /health (FastAPI)
  │     ou npm run build (Next.js)
  └── decide pass/fail
  ↓
Sync arquivos corrigidos de volta para output_dir local
  ↓
Resposta com agents_used, verify_passed, files_synced, attempts, verify_log
```

Se o Verify reprovar (após o loop interno de Lint Fixer), o team é re-rodado do zero. Após 3 tentativas externas falhas, a API retorna 500.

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

## Variáveis de ambiente

Copie `.env.example` para `.env` e preencha:

- `MISTRAL_API_KEY` — obrigatório para os agentes Agno rodarem. Pegue em [console.mistral.ai](https://console.mistral.ai).
- `E2B_API_KEY` — obrigatório para o Verify Agent (a menos que `VERIFY_ENABLED=false`). Pegue uma chave grátis em [e2b.dev](https://e2b.dev) (free tier dá ~100 horas/mês de sandbox).
- `LLM_MODEL_ID` — opcional, default `mistral-large`.
- `LLM_TEMPERATURE` — opcional, default `0.7`.
- `GENERATED_PROJECTS_DIR` — onde os projetos gerados ficam, default `./generated-projects`.
- `VERIFY_ENABLED` — opcional, default `true`. Veja tabela abaixo.
- `LINT_FIXER_ENABLED` — opcional, default `true`. Veja tabela abaixo.

A escolha de modelo é centralizada em `src/config/llm.py`. Para trocar de Mistral pra outro provider, edite só esse arquivo (e a dependência no `pyproject.toml`).

### Modos de execução (controle de custo)

| `VERIFY_ENABLED` | `LINT_FIXER_ENABLED` | Comportamento | Custo de tokens |
|---|---|---|---|
| `true` | `true` | Padrão. Team + auto-fix + Lint Fixer (até 2 ciclos) + boot. Retry externo até 3x. | Maior |
| `true` | `false` | Team + auto-fix + boot. Lint gate fail → reprova direto. Retry externo até 3x. | Médio |
| `false` | (ignorado) | Team roda 1x e devolve. Sem verify, sem sandbox E2B, sem retry. | Mínimo |

Quando `VERIFY_ENABLED=false`, a resposta vem com `verify_skipped: true` e `verify_passed: false` — você é responsável por testar o projeto gerado manualmente. Útil pra desenvolvimento rápido e pra preservar quota do free tier do E2B.

Se `E2B_API_KEY` não estiver setada, o verify é **pulado** (não falha): a resposta vem com `verify_skipped: true` e o projeto fica do jeito que o Code Agent escreveu, sem garantia de subida.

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
│   └── routes/
│       └── health.py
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

- Test & Verify Agent.
- Docker Agent especializado.
- Security Agent.
- Knowledge Base com PgVector ou LanceDB.
- RAG com documentação técnica.
- Geração de testes unitários.
- Geração avançada de Dockerfile e compose para projetos gerados.
- Integração com GitHub.
- Publicação automática de documentação.
- Suporte a múltiplas stacks.
- Interface web.
- Histórico de projetos gerados.
