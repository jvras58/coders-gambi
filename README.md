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
Spec Agent — gera SDD estruturado (ProjectSpec)
  ↓
Matriz heurística de stacks — decide stack + init/config commands
  ↓
Team coordenado (até 3 tentativas)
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

- `LLM_API_KEY` — obrigatório para os agentes Agno rodarem. Pegue em [console.mistral.ai](https://console.mistral.ai) / .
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

## Rodando com modelos locais

Todo o roteamento de modelo passa por `src/config/llm.py` — duas funções (`build_main_model` e `build_parser_model`). Trocar de provider é editar essas duas funções e ajustar dependências. O `LLM_API_KEY` no `.env` é genérico — pra modelos locais ele vira opcional (placeholder ou vazio).

### Como esse projeto exige do modelo

Não é qualquer modelo local que serve. O pipeline depende de três capacidades simultâneas:

1. **Function calling robusto** — todos os agentes chamam tools (`write_file`, `read_file`, `run_command`, `kill_background_command`, etc). O Verify Agent pode emitir 5–10 tool calls em sequência por fase.
2. **Output estruturado (JSON)** — o Verify Agent retorna `VerifyResult` (Pydantic). Modelos com JSON-mode fraco precisam de `parser_model` separado pra extrair (já temos o split implementado).
3. **Context window ≥ 8K** — recipes (~500 tokens), output do `ruff check`/`eslint` (até 4KB), histórico de tool calls. Modelos com 2–4K travam.

Modelos puramente "instruct" sem fine-tune pra tools (Gemma 2 base, Phi-3 Mini, Llama 3.2 3B) costumam **quebrar o agentic loop** — não use.

### Modelos recomendados (por VRAM, quantização Q4 padrão)

| VRAM | Modelo | Pra que serve |
|---|---|---|
| 8 GB | `qwen2.5-coder:7b` | Setup mínimo. Roda mas tropeça em recipes longos |
| 16 GB | `qwen2.5-coder:14b` | Sweet spot dev local. Function calling sólido, treinado em código |
| 24 GB | `qwen2.5-coder:32b` | **Recomendação top pra esse projeto** — function calling de nível comercial |
| 24 GB | `llama3.1:8b-instruct` | Alternativa generalista, function calling nativo, mais leve |
| 48 GB+ | `llama3.3:70b-instruct` | Topo local. Lento (~2–5 tok/s em CPU offload) mas mais capaz |

Outras opções viáveis: `deepseek-coder-v2`, `mistral-nemo` (12B, 128K context, function calling nativo), `codestral:22b` (Mistral focado em código).

**Evitar:** Llama 3.2 3B, Phi-3 Mini, Gemma 2 — function calling instável pra workflows agentic multi-tool.

### Opção A: Ollama (mais simples)

1. Instale [Ollama](https://ollama.com) e puxe um modelo:
   ```bash
   ollama pull qwen2.5-coder:32b
   ```
2. Adicione `ollama` ao `pyproject.toml`:
   ```toml
   dependencies = [..., "ollama"]
   ```
3. Edite `src/config/llm.py`:
   ```python
   from agno.models.ollama import Ollama
   from src.config.settings import settings

   def build_main_model() -> Ollama:
       return Ollama(
           id=settings.llm_model_id,            # ex: "qwen2.5-coder:32b"
           host="http://localhost:11434",
           options={"temperature": settings.llm_temperature},
       )

   def build_parser_model() -> Ollama:
       return Ollama(
           id=settings.llm_model_id,
           host="http://localhost:11434",
           options={"temperature": 0.0},
       )
   ```
4. No `.env`:
   ```env
   LLM_MODEL_ID=qwen2.5-coder:32b
   LLM_API_KEY=                # vazio, Ollama não usa
   ```

### Opção B: LM Studio / vLLM / llama.cpp (endpoint OpenAI-compatible)

Qualquer servidor que exponha endpoint compatível com OpenAI funciona via `OpenAILike`. Use isso pra LM Studio (porta 1234 default), vLLM, llama.cpp server, oobabooga.

1. Suba o servidor local apontando pro modelo escolhido.
2. Adicione `openai` ao `pyproject.toml`:
   ```toml
   dependencies = [..., "openai"]
   ```
3. Edite `src/config/llm.py`:
   ```python
   from agno.models.openai import OpenAILike
   from src.config.settings import settings

   LOCAL_BASE_URL = "http://localhost:1234/v1"   # ajuste: LM Studio 1234, vLLM 8000, llama.cpp 8080

   def build_main_model() -> OpenAILike:
       return OpenAILike(
           id=settings.llm_model_id,
           base_url=LOCAL_BASE_URL,
           api_key=settings.llm_api_key or "not-needed",
           temperature=settings.llm_temperature,
       )

   def build_parser_model() -> OpenAILike:
       return OpenAILike(
           id=settings.llm_model_id,
           base_url=LOCAL_BASE_URL,
           api_key=settings.llm_api_key or "not-needed",
           temperature=0.0,
       )
   ```

### Truque do `parser_model`: modelo menor pra economizar

O `parser_model` só extrai JSON estruturado — não chama tools, contexto curto. Você pode usar um modelo bem menor (e bem mais rápido) só pra essa etapa. Exemplo com Ollama:

```python
def build_main_model():
    return Ollama(id="qwen2.5-coder:32b", ...)    # tools + raciocínio
def build_parser_model():
    return Ollama(id="qwen2.5:3b", ...)           # só pra estruturar saída
```

Útil quando o modelo principal é pesado e você quer cortar latência total.

### Custos com setup 100% local

Modelo local = zero custo de inferência. Mas o **Verify Agent ainda usa E2B (cloud sandbox)** — é onde o lint + boot real acontecem. Opções:

- **Aceitar o E2B pra verify:** `E2B_API_KEY` continua obrigatória. Você só elimina o gasto LLM.
- **Desligar o verify:** `VERIFY_ENABLED=false`. Sem sandbox, sem chave E2B. Você testa o projeto gerado manualmente. **100% local + grátis**, mas perde o gate de boot/lint.
- **Substituir E2B por sandbox local (não implementado):** Docker DinD ou Podman seriam o caminho. Fica como evolução futura.

### Observações finais

- Modelos locais geralmente são **mais lentos** que API. Um team coordenado com 4 agentes + verify pode passar de 10 minutos por geração em hardware modesto. Ajuste `VERIFY_MAX_ATTEMPTS` e `LINT_FIX_MAX_ATTEMPTS` pra menos se quiser cortar tempo.
- Se você ver erros recorrentes de "tool call malformed", o modelo provavelmente está abaixo do tier necessário pra tools. Suba pra um modelo maior antes de tentar consertar via prompt.
- Quanto maior o context window, mais espaço pra o Verify Agent observar logs do sandbox. Modelos 32K+ (Qwen 2.5 Coder, Mistral Nemo, Llama 3.1 8B com 128K) ajudam quando o `ruff check` cospe muitos erros.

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