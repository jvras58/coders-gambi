from src.tools.project_writer import write_file


README = """# Generated App

Aplicação Next.js inicial gerada pelo Multi-Agent Coding MVP.

## Stack

- Next.js (App Router)
- TypeScript
- Tailwind CSS
- shadcn/ui

## Como instalar

```bash
npm install
```

## Como executar

```bash
npm run dev
```

Acesse `http://localhost:3000`.

## Estrutura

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
```

## Próximos passos

- Adicionar mais componentes shadcn/ui (Card, Input, Label).
- Adicionar rotas adicionais em `app/`.
- Adicionar integração com API backend.
- Adicionar testes.
"""

ARCHITECTURE = """# Architecture

## Visão Geral

A aplicação utiliza Next.js com App Router, TypeScript e organização simples para componentes reutilizáveis.

## Estrutura

```text
app/
components/
lib/
```

## Responsabilidades

- `app/`: rotas, layout e páginas do Next.js.
- `components/ui/`: componentes visuais reutilizáveis.
- `lib/`: funções utilitárias.

## Decisões Técnicas

- Next.js foi usado como framework React.
- TypeScript foi usado por padrão.
- A estrutura segue o padrão de App Router.
- O alias `@/*` foi configurado para imports internos.
- O padrão de componentes segue a ideia do shadcn/ui.

## Possíveis Evoluções

- Adicionar autenticação.
- Adicionar integração com API.
- Adicionar mais componentes shadcn/ui.
- Adicionar testes com Vitest ou Playwright.
"""

PACKAGE_JSON = """{
  "name": "generated-app",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint"
  },
  "dependencies": {
    "next": "^14.2.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.0",
    "tailwind-merge": "^2.3.0",
    "lucide-react": "^0.400.0"
  },
  "devDependencies": {
    "typescript": "^5.4.0",
    "@types/node": "^20.12.0",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "tailwindcss": "^3.4.0",
    "postcss": "^8.4.0",
    "autoprefixer": "^10.4.0"
  }
}
"""

TSCONFIG_JSON = """{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "baseUrl": ".",
    "paths": {
      "@/*": ["./*"]
    }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
"""

APP_LAYOUT = """import type { ReactNode } from "react"
import "./globals.css"

export const metadata = {
  title: "Generated App",
  description: "Projeto gerado com Next.js e shadcn/ui.",
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  )
}
"""

APP_PAGE = """import { Button } from "@/components/ui/button"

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
"""

APP_GLOBALS_CSS = """@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --muted-foreground: 215.4 16.3% 46.9%;
}

body {
  background-color: hsl(var(--background));
  color: hsl(var(--foreground));
}
"""

COMPONENTS_UI_BUTTON = """import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "@/lib/utils"

const buttonVariants = cva(
  "inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none",
  {
    variants: {
      variant: {
        default: "bg-slate-900 text-white hover:bg-slate-800",
        outline: "border border-slate-200 hover:bg-slate-100",
        ghost: "hover:bg-slate-100",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-9 px-3",
        lg: "h-11 px-8",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(buttonVariants({ variant, size }), className)}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }
"""

LIB_UTILS = """import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
"""


def generate_minimal_next_shadcn_project(output_dir: str) -> list[str]:
    files = {
        "README.md": README,
        "ARCHITECTURE.md": ARCHITECTURE,
        "package.json": PACKAGE_JSON,
        "tsconfig.json": TSCONFIG_JSON,
        "app/layout.tsx": APP_LAYOUT,
        "app/page.tsx": APP_PAGE,
        "app/globals.css": APP_GLOBALS_CSS,
        "components/ui/button.tsx": COMPONENTS_UI_BUTTON,
        "lib/utils.ts": LIB_UTILS,
    }

    for relative_path, content in files.items():
        write_file(output_dir, relative_path, content)

    return list(files.keys())
