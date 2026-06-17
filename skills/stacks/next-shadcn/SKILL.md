---
name: next-shadcn
description: Boas práticas para geração de aplicações Next.js com App Router, TypeScript, Tailwind CSS e shadcn/ui.
---

# Next.js + shadcn/ui Skill

Use esta skill quando o projeto solicitado for uma aplicação frontend ou fullstack com Next.js e shadcn/ui.

## Arquivos obrigatórios

O Code Agent precisa escrever, no mínimo:

- `package.json` (inclui `eslint`, `eslint-config-next`, `prettier` em devDependencies)
- `tsconfig.json`
- `next.config.mjs`
- `.eslintrc.json` (preset `next/core-web-vitals`)
- `.prettierrc` (singleQuote, semi false, trailingComma all)
- `app/layout.tsx`
- `app/page.tsx`
- `app/globals.css`
- `tailwind.config.ts`
- `postcss.config.mjs`
- `components/ui/button.tsx`
- `lib/utils.ts`
- `Dockerfile`

O Documentation Agent precisa escrever:

- `README.md`
- `ARCHITECTURE.md`

## Regras

- Use Next.js com App Router.
- Use TypeScript por padrão.
- Use Tailwind CSS.
- Use shadcn/ui para componentes visuais.
- Use alias `@/*` para imports internos.
- Separe componentes reutilizáveis em `components/`.
- Separe componentes de UI em `components/ui/`.
- Separe lógica utilitária em `lib/`.
- Gere uma tela inicial funcional (`app/page.tsx`).
- O projeto precisa rodar `npm install` e `npm run build` limpos — sem erros de TS e sem dependências faltando.

## Estrutura recomendada

```text
app/
├── layout.tsx
├── page.tsx
└── globals.css
components/
└── ui/
    └── button.tsx
lib/
└── utils.ts
public/
package.json
tsconfig.json
next.config.mjs
tailwind.config.ts
postcss.config.mjs
Dockerfile
```

## Dependências comuns

```text
next
react
react-dom
typescript
tailwindcss
postcss
autoprefixer
class-variance-authority
clsx
tailwind-merge
lucide-react
```

## Dockerfile mínimo (multi-stage)

```dockerfile
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install --omit=dev

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json
EXPOSE 3000
CMD ["npm", "start"]
```

## Lint obrigatório (ESLint + Prettier)

O Verify Agent roda `npx prettier --write .` + `npx eslint --fix .` (auto-corrige) e depois `npx eslint .` como gate. Se sobrar erro, um **Lint Fixer Agent** dedicado entra: lê o output do ESLint, abre os arquivos afetados e reescreve com correções mínimas. Até 2 ciclos de fix por tentativa. Arquivos corrigidos voltam pro output local após passar.

`.eslintrc.json` esperado:

```json
{
  "extends": ["next/core-web-vitals"]
}
```

`.prettierrc` esperado:

```json
{
  "semi": false,
  "singleQuote": true,
  "trailingComma": "all"
}
```

`package.json` precisa ter em `devDependencies`:

- `eslint`
- `eslint-config-next`
- `prettier`

Regras a respeitar antes de chamar `write_file`:

- TypeScript estrito sem `any` desnecessário
- imports relativos via alias `@/*`
- componentes em `PascalCase`, hooks em `useCamelCase`
- sem `console.log` no código entregue

## Critério do Verify Agent

O sandbox roda nessa ordem:

1. `npm install` (instala app + lint deps)
2. `npx prettier --write .` (auto-formata — exit ignorado)
3. `npx eslint --fix .` (auto-corrige — exit ignorado)
4. `npx eslint .` — **gate**: deve exit 0
5. `npm run build` (deve exit 0, sem erros de TypeScript)

Passos 1, 4 e 5 com exit != 0 reprovam o verify. Quando passa, os arquivos corrigidos pelos passos 2 e 3 voltam pro projeto local automaticamente.
