# Architecture — Multi-Agent Coding MVP

Documento técnico do sistema. Lê junto com [README.md](README.md) (operação) e [spec.md](spec.md) (design original + estado atual).

---

## 1. Visão geral

Sistema multi-agente que transforma uma descrição em linguagem natural num projeto de software inicial **executável e verificado**. A entrada chega via HTTP (FastAPI), é dispatchada para um time coordenado de agentes (Agno) que escrevem os arquivos diretamente via tool, e o resultado é validado num sandbox isolado na nuvem (E2B) — incluindo lint e boot real. Falhas são tratadas em dois níveis de retry (interno do Lint Fixer, externo do team inteiro).

A arquitetura é deliberadamente **funcional e composta**: a única classe de dados é `Settings`. Cada agente é uma factory function. A orquestração é Python puro chamando funções, não framework de workflow.

---

## 2. Fluxo end-to-end

```mermaid
flowchart LR
    Client([Cliente HTTP]) -->|POST /projects/generate| API[FastAPI<br/>routes.py]
    API -->|payload validado| Team[run_coding_team]

    Team --> Spec[Spec Agent<br/>gera ProjectSpec]
    Spec --> Matrix[Matriz heurística<br/>resolve_stack]
    Matrix -->|stack decidida| Run{retry loop<br/>VERIFY_MAX_ATTEMPTS}

    Run -->|1| Coding[Team coordenado<br/>4 agentes]
    Coding -->|write_file| Output[(output_dir<br/>local)]

    Run -->|2| Verify[run_verify]
    Verify -->|upload| Sandbox[E2B Sandbox<br/>cloud]

    Sandbox --> Lint{Fase LINT<br/>com loop<br/>LINT_FIX_MAX}
    Lint -->|gate fail| Fixer[Lint Fixer Agent]
    Fixer -->|fix files| Output
    Output -->|re-upload| Sandbox

    Lint -->|gate pass| Boot[Fase BOOT<br/>uvicorn / npm build]
    Boot -->|pass| Sync[sync de volta<br/>arquivos polidos]
    Sync --> Output

    Run -->|sucesso| API
    Run -->|3 falhas| Fail[HTTP 500<br/>com diagnósticos]
    Fail --> Client
    API -->|GenerateProjectResponse| Client

    classDef cloud fill:#e0f0ff,stroke:#369
    classDef local fill:#fff7e0,stroke:#a80
    class Sandbox cloud
    class Output local
```

---

## 3. Diagrama de componentes

```mermaid
flowchart TB
    subgraph Boundary["Camada HTTP"]
        AppPy[api/app.py<br/>FastAPI app<br/>GET /]
        RoutesPy[api/routes.py<br/>POST /projects/generate]
        Schemas[schemas/project.py<br/>Pydantic models]
    end

    subgraph Config["Configuração"]
        Settings[config/settings.py<br/>Settings BaseSettings]
        LLM[config/llm.py<br/>build_main_model<br/>build_parser_model]
    end

    subgraph Orchestration["Orquestração"]
        Team[team/coding_team.py<br/>run_coding_team<br/>retry loop]
    end

    subgraph Agents["Agentes Agno"]
        SpecAgent[agents/spec_agent<br/>SDD estruturado]
        ArchAgent[agents/architecture_agent]
        CodeAgent[agents/code_agent]
        DocAgent[agents/documentation_agent]
        VerifyAgent[agents/verify_agent<br/>lint + boot]
        LintFixer[agents/lint_fixer_agent]
    end

    subgraph SkillsCatalog["Skills"]
        Resolver[skills/resolver.py<br/>resolve_skill_paths + build_skills]
        StackMatrix[skills/stack_matrix.py<br/>resolve_stack]
        SkillsMD[(skills/**/SKILL.md<br/>base + stacks +<br/>databases + features)]
    end

    subgraph Tools["Tools internas"]
        WriterToolkit[tools/agno_tools.py<br/>ProjectWriterToolkit:<br/>write_file, read_file, list]
        ProjectWriter[tools/project_writer.py<br/>helpers de escrita]
    end

    subgraph Externals["Externos"]
        Mistral[(Mistral / Ollama / OpenAILike)]
        E2BCloud[(E2B Sandbox API)]
    end

    RoutesPy --> Schemas
    AppPy --> Settings
    RoutesPy --> Team

    Team --> SpecAgent
    SpecAgent --> StackMatrix
    Team --> ArchAgent
    Team --> CodeAgent
    Team --> DocAgent
    Team --> VerifyAgent

    VerifyAgent --> LintFixer
    VerifyAgent --> E2BCloud

    CodeAgent --> WriterToolkit
    DocAgent --> WriterToolkit
    LintFixer --> WriterToolkit

    ArchAgent --> Resolver
    CodeAgent --> Resolver
    DocAgent --> Resolver
    LintFixer --> Resolver
    Resolver --> SkillsMD
    StackMatrix --> Resolver

    SpecAgent --> LLM
    ArchAgent --> LLM
    CodeAgent --> LLM
    DocAgent --> LLM
    VerifyAgent --> LLM
    LintFixer --> LLM
    LLM --> Mistral
```

---

## 4. Sequência da geração (sucesso típico)

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant API as FastAPI
    participant RCT as run_coding_team
    participant SA as Spec Agent
    participant SM as resolve_stack
    participant T as Agno Team<br/>(coordinate)
    participant CA as Code Agent
    participant DA as Documentation Agent
    participant FS as output_dir local
    participant RV as run_verify
    participant SB as E2B Sandbox
    participant LF as Lint Fixer

    C->>API: POST /projects/generate { description, stack, ... }
    API->>RCT: payload validado
    RCT->>SA: run_spec_agent(description)
    SA-->>RCT: ProjectSpec (summary, components, acceptance_criteria)
    RCT->>SM: resolve_stack(spec, description, stack)
    SM-->>RCT: StackDecision (stack, reasons, init/config commands)
    RCT->>T: prompt com spec + skills resolvidas
    T->>CA: gera arquivos do projeto
    CA->>FS: write_file(requirements.txt, ...)
    CA->>FS: write_file(app/main.py, ...)
    CA->>FS: write_file(Dockerfile, ...)
    T->>DA: gera README + ARCHITECTURE
    DA->>FS: write_file(README.md, ...)
    DA->>FS: write_file(ARCHITECTURE.md, ...)

    RCT->>RV: run_verify(stack, output_dir)
    RV->>SB: cria sandbox + upload de arquivos

    rect rgba(255, 240, 200, 0.4)
        note over RV,SB: Fase LINT
        RV->>SB: ruff check --fix . / ruff format .
        RV->>SB: ruff check . (gate)
        alt gate falhou
            SB-->>RV: erros de lint
            RV->>FS: sync arquivos parciais
            RV->>LF: invoca com erros
            LF->>FS: read_file + write_file (correções)
            RV->>SB: re-upload + re-roda gate
        else gate passou
            note right of SB: segue pra boot
        end
    end

    rect rgba(200, 240, 255, 0.4)
        note over RV,SB: Fase BOOT
        RV->>SB: pip install -r requirements.txt
        RV->>SB: uvicorn em background
        RV->>SB: curl /health
        SB-->>RV: {"status":"ok"}
    end

    RV->>SB: lê arquivos polidos
    SB-->>RV: conteúdo
    RV->>FS: sobrescreve com versão lintada
    RV->>SB: kill sandbox
    RV-->>RCT: VerifyResult(passed=true, files_synced=N)

    RCT-->>API: dict com files + diagnósticos
    API-->>C: 200 GenerateProjectResponse
```

---

## 5. Máquina de estados do `run_verify`

```mermaid
stateDiagram-v2
    [*] --> CheckKey

    CheckKey --> Skipped: E2B_API_KEY ausente
    CheckKey --> Upload: chave OK

    Upload --> LintGate: arquivos no sandbox

    state LintLoop {
        [*] --> LintGate
        LintGate --> BootPhase: gate passou
        LintGate --> LintFixer: gate falhou<br/>(attempts < LINT_FIX_MAX)
        LintGate --> LintExhausted: gate falhou<br/>(attempts esgotados)
        LintFixer --> ResyncUp: arquivos corrigidos
        ResyncUp --> LintGate: re-tenta
    }

    BootPhase --> BootPass: uvicorn + curl OK / npm build OK
    BootPhase --> BootFail: timeout / exit != 0

    BootPass --> SyncBack
    SyncBack --> Passed

    Passed --> [*]: VerifyResult(passed=true)
    BootFail --> [*]: VerifyResult(passed=false)
    LintExhausted --> [*]: VerifyResult(passed=false)
    Skipped --> [*]: VerifyResult(skipped=true)

    note right of LintLoop
        Loop interno desabilitado
        se LINT_FIXER_ENABLED=false:
        1 só gate, sem fixer
    end note
```

---

## 6. Hierarquia de retries

```mermaid
flowchart TD
    A[POST /projects/generate] --> B{VERIFY_ENABLED?}
    B -->|false| One[Team roda 1x<br/>response com<br/>verify_skipped=true]
    B -->|true| Outer{Loop externo<br/>1..VERIFY_MAX_ATTEMPTS}

    Outer --> Clear[clear output_dir]
    Clear --> RunTeam[team.run<br/>4 agentes escrevem]
    RunTeam --> CheckFiles{algum arquivo<br/>foi escrito?}
    CheckFiles -->|não| OuterFail[próxima tentativa]
    CheckFiles -->|sim| Verify[run_verify]

    Verify --> Inner{Loop interno<br/>0..LINT_FIX_MAX}
    Inner -->|lint pass| Boot[boot phase]
    Inner -->|lint fail<br/>tem orçamento| Fixer[Lint Fixer<br/>corrige local]
    Fixer --> Inner
    Inner -->|orçamento zerado| LintHard[VerifyResult.passed=false<br/>razão: lint]

    Boot -->|pass| SyncBack[sync + sucesso]
    Boot -->|fail| BootHard[VerifyResult.passed=false<br/>razão: boot]

    SyncBack --> Done[HTTP 200<br/>verify_passed=true]
    LintHard --> Outer
    BootHard --> Outer
    OuterFail --> Outer

    Outer -->|esgotado| Hard[HTTP 500<br/>GenerationFailed]
```

| Nível | Quem refaz | Limite | Custo aproximado |
|---|---|---|---|
| Inner | Lint Fixer corrige output do gate | 2 ciclos (`LINT_FIX_MAX_ATTEMPTS`) | 1 LLM call/ciclo |
| Outer | Team inteiro (4 agentes) reescreve do zero | 3 tentativas (`VERIFY_MAX_ATTEMPTS`) | 4 LLM calls + 1 sandbox/tentativa |
| Hard fail | HTTP 500 com `verify_summary` e `verify_log` | — | — |

---

## 7. Camadas em detalhe

### 7.1. Camada HTTP

Duas rotas:

| Método | Path | Função | Observação |
|---|---|---|---|
| `GET` | `/` | Health check, retorna `{"status":"ok"}` | Definido direto em `app.py` |
| `POST` | `/projects/generate` | Gera projeto, dispara o team | Definido no `router` |

`routes.py` faz só validação de schema (Pydantic) e mapeamento `GenerationFailed → HTTPException(500)`. Nenhuma lógica de orquestração — tudo delega pra `run_coding_team`.

### 7.2. Configuração

`Settings(BaseSettings)` em `config/settings.py` lê variáveis com prefixo automático. Campos relevantes:

- `llm_api_key`, `llm_model_id`, `llm_temperature` — modelo.
- `e2b_api_key` — sandbox cloud.
- `verify_enabled`, `lint_fixer_enabled` — flags de custo.
- `verify_max_attempts`, `lint_fix_max_attempts` — orçamentos de retry.

`config/llm.py` expõe duas factories: `build_main_model()` (tools + raciocínio) e `build_parser_model()` (`temperature=0` pra extração estruturada). O split existe porque o Mistral falha quando JSON-mode e tool calls coexistem no mesmo request — o Agno aceita um `parser_model` separado que recebe só a tarefa de extrair JSON, sem tools.

### 7.3. Skills

`skills/` é o catálogo declarativo. Não tem Python ali — só Markdown frontmatter + prosa explicando convenções por escopo:

```
skills/
├── base/             # convenções globais (arquitetura, code style, doc template)
├── stacks/           # fastapi-api, next-shadcn — boas práticas e arquivos obrigatórios
├── databases/        # postgres, sqlite — placeholders por enquanto
└── features/         # auth, crud, docker-compose — placeholders por enquanto
```

`src/skills/resolver.py` combina os caminhos relevantes (base + stack + database + feature) em uma instância de `Skills` do Agno, que é injetada em cada agente.

A escolha de stack quando o cliente não envia explícita é feita por `src/skills/stack_matrix.py::resolve_stack()` — ver §7.3.1.

### 7.3.1. Spec Agent e matriz heurística de stacks

Antes do `Team` rodar, `run_coding_team()` chama dois passos síncronos, fora do retry loop (computados uma vez, reaproveitados em todas as tentativas):

1. **Spec Agent** (`src/agents/spec_agent.py::run_spec_agent`) — Agent standalone com `output_schema=ProjectSpec` e `parser_model` (mesmo padrão do Verify Agent, ver ADR-1), sem `Skills` de stack (a stack ainda não foi decidida). Transforma a descrição crua num SDD estruturado: `summary`, `technical_approach`, `components`, `data_models`, `acceptance_criteria`, e sugestões (`suggested_stack`/`suggested_database`/`suggested_features`) que são só sinais, não decisão.
2. **Matriz heurística** (`src/skills/stack_matrix.py::resolve_stack`) — função pura (sem LLM) que decide a stack final. Se `payload.stack` foi enviado explicitamente, usa direto. Senão, soma pesos de keyword por `StackProfile` contra `description + spec.summary + spec.technical_approach`, com bônus se `spec.suggested_stack` bater com o profile, e retorna `StackDecision` com `stack`, `score`, `reasons` (transparência do porquê) e `init_commands`/`config_commands` daquela stack.

O `spec` retornado alimenta o prompt do `Team` (substitui a descrição crua) e os campos `spec_summary`/`stack_reason` da resposta HTTP.

### 7.4. Agentes

Cada agente é uma factory function que retorna um `agno.agent.Agent`. Convenção:

```python
def create_<role>_agent(skills: Skills, writer: ProjectWriterToolkit | None = None) -> Agent:
    return Agent(
        name="...",
        role="...",
        model=build_main_model(),
        skills=skills,
        tools=[writer] if writer else [],
        instructions=[...],
    )
```

| Agente | Tools | Output | Papel |
|---|---|---|---|
| Spec | — | `ProjectSpec` (Pydantic) | Transforma a descrição num SDD estruturado |
| Architecture | — | texto | Propõe estrutura coerente com a stack |
| Code | `ProjectWriterToolkit` | arquivos no disco | Escreve `app/`, `package.json`, `Dockerfile`, etc. |
| Documentation | `ProjectWriterToolkit` | arquivos no disco | Escreve `README.md` e `ARCHITECTURE.md` |
| Verify | `E2BTools` | `VerifyResult` (Pydantic) | Roda lint+boot no sandbox e julga pass/fail |
| Lint Fixer | `ProjectWriterToolkit` | mutação local | Corrige cirurgicamente o que o auto-fix não pegou |

Architecture, Code e Documentation vivem dentro de um `Team(mode="coordinate")` do Agno. Spec, Verify e Lint Fixer são invocados pelo orquestrador Python (`run_coding_team`/`run_verify`), não pelo team coordinator — separação intencional pra controle determinístico do pipeline (a stack só é conhecida depois do Spec Agent rodar).

### 7.5. Verify Agent + E2B

`run_verify` é o ponto onde Python orquestra LLM + sandbox externo. Pseudo:

```
sandbox = E2BTools(api_key)
try:
    _upload_project_to_sandbox(sandbox, output_dir)
    for fix_attempt in 0..LINT_FIX_MAX:
        lint = _run_phase(sandbox, "lint", _lint_recipe(stack))
        if lint.passed: break
        if last attempt: return failure
        _sync_back_from_sandbox(sandbox, output_dir)
        _run_lint_fixer(stack, output_dir, lint.log)
        _upload_project_to_sandbox(sandbox, output_dir)
    boot = _run_phase(sandbox, "boot", _boot_recipe(stack))
    if boot.passed:
        boot.files_synced = _sync_back_from_sandbox(sandbox, output_dir)
    return boot
finally:
    sandbox.kill()
```

Receitas (`_lint_recipe`/`_boot_recipe`) são strings injetadas no prompt do Verify Agent. O agente decide a ordem dos `run_command`/`run_background_command` mas o critério de sucesso é fixo na receita.

O `_sync_back_from_sandbox` itera apenas paths que **já existiam localmente antes do upload** — garante que `node_modules/`, `.next/`, `__pycache__/` etc não venham junto.

### 7.6. Tools

`ProjectWriterToolkit(base_dir)` é um `Toolkit` do Agno com três métodos expostos como tools:

- `write_file(relative_path, content)` — cria/sobrescreve com guard contra path traversal.
- `read_file(relative_path)` — leitura com mesmo guard.
- `list_written_files()` — listagem recursiva pra o agente checar o que já existe.

Cada request tem seu próprio `ProjectWriterToolkit` apontando pro `output_dir` daquele projeto — isolamento por request.

---

## 8. Decisões arquiteturais (ADRs curtas)

### ADR-1 — LLM factory com split main/parser

**Contexto:** Mistral retorna vazio quando JSON-mode + tool calls coexistem no mesmo request. Verify Agent usa ambos (output estruturado VerifyResult + tools E2B).

**Decisão:** factory `llm.py` expõe `build_main_model()` e `build_parser_model()`. Agno aceita `parser_model=...` no `Agent(...)` pra delegar a extração estruturada num call separado sem tools.

**Consequência:** trocar de provider exige editar um arquivo. Custo extra de 1 LLM call por agente com output_schema — aceitável pra o ganho de confiabilidade.

### ADR-2 — Agentes escrevem arquivos via tool, não generators determinísticos

**Contexto:** SPEC original (`coding_team.py` em §18) chamava generators determinísticos depois de `team.run()` ignorando seu retorno. Resultado: arquivos sempre os mesmos, independente do prompt — agentes eram decorativos.

**Decisão:** Code Agent e Doc Agent recebem `ProjectWriterToolkit` e geram arquivos via `write_file`. Generators determinísticos foram mantidos em `src/generators/` como código utilitário (úteis pra testes/fallback) mas não chamados.

**Consequência:** projeto gerado varia com o pedido. Risco: LLM pode escrever código quebrado — daí o Verify Agent como gate obrigatório.

### ADR-3 — Lint Fixer como agente separado em vez de loop no Code Agent

**Contexto:** Quando lint gate falha, opções são (a) reciclar Code Agent com o erro, (b) agente dedicado, (c) ignorar.

**Decisão:** agente dedicado `lint_fixer_agent.py` com instruções cirúrgicas ("corrija MÍNIMO necessário, não toque em outros arquivos"). Code Agent tem prompt de 'criar do zero' — misturar 'agora corrija F841' polui o contexto.

**Consequência:** mais 1 fonte de prompt pra manter, mas separação clara de responsabilidade. Tokens gastos no Lint Fixer (1 LLM call) são ordens de magnitude menores que retry do team inteiro (4 LLM calls + boot).

### ADR-4 — E2B em vez de Docker local pra verify

**Contexto:** Verify precisa rodar `pip install`, `uvicorn`, `npm install`, `npm run build`. Opções: subprocess no host, Docker local, sandbox cloud.

**Decisão:** E2B sandbox cloud. Justificativa: 0 exigência de infra no host (sem Docker, sem Node, sem Python global), ambiente isolado e descartável, free tier suficiente pra desenvolvimento.

**Consequência:** dependência externa + custo (após free tier). Atenuado por `VERIFY_ENABLED=false` quando o dev quer iterar rápido sem custo.

### ADR-5 — Retry hierárquico (inner + outer)

**Contexto:** Falhas têm naturezas distintas. Lint errors são corrigíveis cirurgicamente; bugs estruturais exigem reescrita.

**Decisão:** dois loops com escopo diferente.
- Inner (Lint Fixer): 2 ciclos por tentativa do team. Não limpa output, só corrige.
- Outer (team inteiro): 3 tentativas. Limpa output, reescreve do zero.

Boot failure **não** entra no inner loop — vai direto pro outer (porque ImportError, missing module, etc não dá pra fixar cirurgicamente sem reescrever).

**Consequência:** maior chance de convergência com menor custo. Trade-off: mais código de orquestração. Mitigado pelas flags que desligam cada loop independentemente.

### ADR-6 — Spec Agent + matriz heurística no lugar de keyword-match cru

**Contexto:** `infer_stack()` decidia a stack com um match de keywords direto sobre a descrição crua do usuário, antes de qualquer agente entender o pedido — decisão pouco transparente e fácil de errar com descrições ambíguas. Referência externa (`horus.ai`) resolve um problema parecido com um Spec Agent que gera um SDD estruturado antes da implementação.

**Decisão:** Spec Agent standalone (`output_schema=ProjectSpec` + `parser_model`, mesmo padrão do Verify Agent) roda primeiro e produz um SDD estruturado. Uma função pura (`resolve_stack`) decide a stack por score de keywords contra o SDD (não a LLM diretamente) — mantém a decisão determinística e testável sem precisar de sandbox nem LLM.

**Consequência:** 1 LLM call a mais por geração (Spec Agent), mas com uma resposta transparente (`stack_reason` na API) do porquê da escolha, e um SDD estruturado que também melhora o prompt do Team (`components`/`acceptance_criteria` em vez de texto solto). Product Architect Agent foi removido do Team por redundância — o Spec Agent cobre o mesmo papel de forma estruturada.

---

## 9. Pontos de extensão

| Extensão | Onde tocar | Esforço |
|---|---|---|
| Nova stack (ex: `nestjs-api`) | `skills/stacks/<nome>/SKILL.md` + entrada em `STACK_SKILLS` do resolver + `StackProfile` no `stack_matrix.py` + recipe no `verify_agent.py` | Médio |
| Novo agente especialista (ex: Test Agent) | Factory em `src/agents/`, adicionar ao Team em `coding_team.py` | Médio |
| Trocar provider LLM | Editar `llm.py` (2 funções) + dependência no `pyproject.toml` | Baixo |
| Sandbox alternativo (Docker local) | Substituir `agno.tools.e2b` por um wrapper Docker, manter API de `run_verify` igual | Alto |
| Knowledge base / RAG | Adicionar `Knowledge` em `Agent(...)` + popular storage (PgVector/LanceDB) | Alto — não previsto na SPEC |
| Múltiplos templates por stack | `SKILL.md` por variante + dispatch no `resolve_stack` | Médio |
| Centralizar init/config/lint/boot commands | Unificar `StackProfile` do `stack_matrix.py` com as recipes hardcoded em `verify_agent.py` numa única fonte de verdade | Médio |

---

## 10. Convenções

- **Funções > classes.** Só temos `Settings` e os Pydantic schemas — todo o resto é função pura.
- **Sem estado global.** Agentes/tools recriados por request (`ProjectWriterToolkit(output_dir)`). Singleton só pro `settings`.
- **Side effects no boundary.** I/O acontece em camadas externas (FastAPI, E2B, file system) — funções internas são determinísticas.
- **Skills em Markdown.** Texto-fonte das convenções. Quem altera comportamento de agente edita SKILL.md, não Python.
- **Sem comentários explicando o quê.** Comentários no código existem só pra justificar **por quê** quando não é óbvio (ex: split de modelo no `llm.py`).
