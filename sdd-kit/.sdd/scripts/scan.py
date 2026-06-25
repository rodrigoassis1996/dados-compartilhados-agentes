#!/usr/bin/env python3
"""
Craft.ai — Stack Scanner
Detects project tech stack and generates .sdd/STACK.md + updates config.json
"""

import json
import os
import sys
import re
from pathlib import Path

# ── Detection rules ──

LANG_MARKERS = {
    "typescript": ["tsconfig.json"],
    "javascript": ["package.json"],
    "python": ["requirements.txt", "pyproject.toml", "setup.py", "Pipfile"],
    "java": ["pom.xml", "build.gradle", "build.gradle.kts"],
    "kotlin": ["build.gradle.kts"],
    "go": ["go.mod"],
    "rust": ["Cargo.toml"],
    "ruby": ["Gemfile"],
    "php": ["composer.json"],
    "csharp": ["*.csproj", "*.sln"],
    "dart": ["pubspec.yaml"],
}

FRAMEWORK_PATTERNS = {
    # JS/TS
    "next": {"dep": ["next"], "name": "Next.js"},
    "nuxt": {"dep": ["nuxt"], "name": "Nuxt"},
    "react": {"dep": ["react"], "name": "React"},
    "vue": {"dep": ["vue"], "name": "Vue"},
    "angular": {"dep": ["@angular/core"], "name": "Angular"},
    "express": {"dep": ["express"], "name": "Express"},
    "nestjs": {"dep": ["@nestjs/core"], "name": "NestJS"},
    "fastify": {"dep": ["fastify"], "name": "Fastify"},
    "svelte": {"dep": ["svelte"], "name": "Svelte"},
    "astro": {"dep": ["astro"], "name": "Astro"},
    "remix": {"dep": ["@remix-run/node", "@remix-run/react"], "name": "Remix"},
    # Python
    "fastapi": {"dep": ["fastapi"], "name": "FastAPI"},
    "django": {"dep": ["django", "Django"], "name": "Django"},
    "flask": {"dep": ["flask", "Flask"], "name": "Flask"},
    "starlette": {"dep": ["starlette"], "name": "Starlette"},
    # Java/Kotlin
    "spring-boot": {"dep": ["spring-boot", "org.springframework.boot"], "name": "Spring Boot"},
    "quarkus": {"dep": ["quarkus", "io.quarkus"], "name": "Quarkus"},
    "micronaut": {"dep": ["micronaut", "io.micronaut"], "name": "Micronaut"},
    # Go
    "gin": {"dep": ["github.com/gin-gonic/gin"], "name": "Gin"},
    "echo": {"dep": ["github.com/labstack/echo"], "name": "Echo"},
    "fiber": {"dep": ["github.com/gofiber/fiber"], "name": "Fiber"},
    # Rust
    "actix": {"dep": ["actix-web"], "name": "Actix Web"},
    "axum": {"dep": ["axum"], "name": "Axum"},
    # Ruby
    "rails": {"dep": ["rails"], "name": "Ruby on Rails"},
    "sinatra": {"dep": ["sinatra"], "name": "Sinatra"},
    # PHP
    "laravel": {"dep": ["laravel/framework"], "name": "Laravel"},
    "symfony": {"dep": ["symfony/framework-bundle"], "name": "Symfony"},
    # Dart
    "flutter": {"dep": ["flutter"], "name": "Flutter"},
}

TEST_RUNNER_PATTERNS = {
    "jest": {"dep": ["jest", "@jest/core"], "name": "Jest"},
    "vitest": {"dep": ["vitest"], "name": "Vitest"},
    "mocha": {"dep": ["mocha"], "name": "Mocha"},
    "playwright": {"dep": ["@playwright/test", "playwright"], "name": "Playwright"},
    "cypress": {"dep": ["cypress"], "name": "Cypress"},
    "pytest": {"dep": ["pytest"], "name": "pytest"},
    "unittest": {"file": "test_*.py", "name": "unittest"},
    "junit": {"dep": ["junit", "org.junit"], "name": "JUnit"},
    "rspec": {"dep": ["rspec"], "name": "RSpec"},
    "phpunit": {"dep": ["phpunit/phpunit"], "name": "PHPUnit"},
    "go-test": {"file": "*_test.go", "name": "go test"},
}

DB_PATTERNS = {
    "postgresql": {"dep": ["pg", "psycopg2", "psycopg", "postgresql", "postgres", "prisma"], "name": "PostgreSQL"},
    "mysql": {"dep": ["mysql", "mysql2", "mysqlclient", "pymysql"], "name": "MySQL"},
    "mongodb": {"dep": ["mongoose", "mongodb", "pymongo", "mongoid"], "name": "MongoDB"},
    "redis": {"dep": ["redis", "ioredis", "aioredis"], "name": "Redis"},
    "sqlite": {"dep": ["sqlite3", "better-sqlite3", "sqlite"], "name": "SQLite"},
    "dynamodb": {"dep": ["@aws-sdk/client-dynamodb", "boto3"], "name": "DynamoDB"},
}

UI_PATTERNS = {
    "tailwind": {"dep": ["tailwindcss"], "name": "Tailwind CSS"},
    "material-ui": {"dep": ["@mui/material", "@material-ui/core"], "name": "Material UI"},
    "chakra": {"dep": ["@chakra-ui/react"], "name": "Chakra UI"},
    "shadcn": {"dep": ["@radix-ui/react-dialog"], "name": "shadcn/ui"},
    "ant-design": {"dep": ["antd"], "name": "Ant Design"},
    "bootstrap": {"dep": ["bootstrap", "react-bootstrap"], "name": "Bootstrap"},
    "vuetify": {"dep": ["vuetify"], "name": "Vuetify"},
}

ORM_PATTERNS = {
    "prisma": {"dep": ["prisma", "@prisma/client"], "name": "Prisma"},
    "typeorm": {"dep": ["typeorm"], "name": "TypeORM"},
    "sequelize": {"dep": ["sequelize"], "name": "Sequelize"},
    "drizzle": {"dep": ["drizzle-orm"], "name": "Drizzle"},
    "sqlalchemy": {"dep": ["sqlalchemy", "SQLAlchemy"], "name": "SQLAlchemy"},
    "django-orm": {"dep": ["django"], "name": "Django ORM"},
    "hibernate": {"dep": ["hibernate", "org.hibernate"], "name": "Hibernate"},
    "gorm": {"dep": ["gorm.io/gorm"], "name": "GORM"},
    "eloquent": {"dep": ["laravel/framework"], "name": "Eloquent"},
    "activerecord": {"dep": ["activerecord", "rails"], "name": "Active Record"},
}


class StackScanner:
    def __init__(self, project_root: str):
        self.root = Path(project_root)
        self.deps: set[str] = set()
        self.dev_deps: set[str] = set()
        self.all_deps: set[str] = set()
        self.detected = {
            "language": None,
            "framework": None,
            "test_runner": [],
            "database": [],
            "ui_library": None,
            "orm": None,
            "package_manager": None,
            "monorepo": False,
        }

    def scan(self):
        self._detect_language()
        self._load_deps()
        self._detect_framework()
        self._detect_test_runners()
        self._detect_databases()
        self._detect_ui()
        self._detect_orm()
        self._detect_package_manager()
        self._detect_monorepo()
        return self.detected

    def _detect_language(self):
        if (self.root / "tsconfig.json").exists():
            self.detected["language"] = "typescript"
        elif (self.root / "package.json").exists():
            self.detected["language"] = "javascript"
        elif any((self.root / f).exists() for f in ["pyproject.toml", "requirements.txt", "setup.py", "Pipfile"]):
            self.detected["language"] = "python"
        elif any((self.root / f).exists() for f in ["pom.xml", "build.gradle", "build.gradle.kts"]):
            if (self.root / "build.gradle.kts").exists():
                with open(self.root / "build.gradle.kts") as f:
                    content = f.read()
                    self.detected["language"] = "kotlin" if "kotlin" in content else "java"
            else:
                self.detected["language"] = "java"
        elif (self.root / "go.mod").exists():
            self.detected["language"] = "go"
        elif (self.root / "Cargo.toml").exists():
            self.detected["language"] = "rust"
        elif (self.root / "Gemfile").exists():
            self.detected["language"] = "ruby"
        elif (self.root / "composer.json").exists():
            self.detected["language"] = "php"
        elif (self.root / "pubspec.yaml").exists():
            self.detected["language"] = "dart"
        else:
            # Fallback: check file extensions
            for ext, lang in [(".ts", "typescript"), (".py", "python"), (".go", "go"), (".rs", "rust"), (".rb", "ruby"), (".php", "php")]:
                if list(self.root.glob(f"**/*{ext}"))[:1]:
                    self.detected["language"] = lang
                    break

    def _load_deps(self):
        # package.json (JS/TS)
        pkg = self.root / "package.json"
        if pkg.exists():
            try:
                data = json.loads(pkg.read_text())
                self.deps = set(data.get("dependencies", {}).keys())
                self.dev_deps = set(data.get("devDependencies", {}).keys())
                self.all_deps = self.deps | self.dev_deps
            except (json.JSONDecodeError, KeyError):
                pass

        # requirements.txt (Python)
        req = self.root / "requirements.txt"
        if req.exists():
            for line in req.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    name = re.split(r'[>=<!\[;]', line)[0].strip()
                    if name:
                        self.all_deps.add(name.lower())

        # pyproject.toml (Python) — basic parsing
        pyproj = self.root / "pyproject.toml"
        if pyproj.exists():
            content = pyproj.read_text()
            for match in re.findall(r'"([a-zA-Z0-9_-]+)', content):
                self.all_deps.add(match.lower())

        # go.mod (Go)
        gomod = self.root / "go.mod"
        if gomod.exists():
            for line in gomod.read_text().splitlines():
                line = line.strip()
                if line and not line.startswith("module") and not line.startswith("go ") and not line.startswith("//"):
                    parts = line.split()
                    if parts:
                        self.all_deps.add(parts[0])

        # composer.json (PHP)
        composer = self.root / "composer.json"
        if composer.exists():
            try:
                data = json.loads(composer.read_text())
                self.all_deps |= set(data.get("require", {}).keys())
                self.all_deps |= set(data.get("require-dev", {}).keys())
            except (json.JSONDecodeError, KeyError):
                pass

        # Gemfile (Ruby) — basic
        gemfile = self.root / "Gemfile"
        if gemfile.exists():
            for match in re.findall(r"gem ['\"]([^'\"]+)", gemfile.read_text()):
                self.all_deps.add(match)

        # Cargo.toml (Rust) — basic
        cargo = self.root / "Cargo.toml"
        if cargo.exists():
            for match in re.findall(r'^(\w[\w-]*)\s*=', cargo.read_text(), re.MULTILINE):
                self.all_deps.add(match)

    def _match_patterns(self, patterns: dict) -> list[str]:
        found = []
        for key, info in patterns.items():
            deps_to_check = info.get("dep", [])
            if any(d in self.all_deps or d.lower() in self.all_deps for d in deps_to_check):
                found.append(info["name"])
        return found

    def _detect_framework(self):
        # Priority: more specific frameworks first
        for key, info in FRAMEWORK_PATTERNS.items():
            deps_to_check = info.get("dep", [])
            if any(d in self.all_deps or d.lower() in self.all_deps for d in deps_to_check):
                self.detected["framework"] = info["name"]
                return

    def _detect_test_runners(self):
        self.detected["test_runner"] = self._match_patterns(TEST_RUNNER_PATTERNS)
        # Check for go test files
        if self.detected["language"] == "go" and list(self.root.glob("**/*_test.go"))[:1]:
            if "go test" not in self.detected["test_runner"]:
                self.detected["test_runner"].append("go test")

    def _detect_databases(self):
        self.detected["database"] = self._match_patterns(DB_PATTERNS)
        # Check docker-compose
        for dc in ["docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"]:
            dcf = self.root / dc
            if dcf.exists():
                content = dcf.read_text().lower()
                if "postgres" in content and "PostgreSQL" not in self.detected["database"]:
                    self.detected["database"].append("PostgreSQL")
                if "mysql" in content and "MySQL" not in self.detected["database"]:
                    self.detected["database"].append("MySQL")
                if "mongo" in content and "MongoDB" not in self.detected["database"]:
                    self.detected["database"].append("MongoDB")
                if "redis" in content and "Redis" not in self.detected["database"]:
                    self.detected["database"].append("Redis")

    def _detect_ui(self):
        results = self._match_patterns(UI_PATTERNS)
        if results:
            self.detected["ui_library"] = results[0]

    def _detect_orm(self):
        results = self._match_patterns(ORM_PATTERNS)
        if results:
            self.detected["orm"] = results[0]

    def _detect_package_manager(self):
        if (self.root / "pnpm-lock.yaml").exists():
            self.detected["package_manager"] = "pnpm"
        elif (self.root / "yarn.lock").exists():
            self.detected["package_manager"] = "yarn"
        elif (self.root / "bun.lockb").exists():
            self.detected["package_manager"] = "bun"
        elif (self.root / "package-lock.json").exists():
            self.detected["package_manager"] = "npm"
        elif (self.root / "Pipfile.lock").exists():
            self.detected["package_manager"] = "pipenv"
        elif (self.root / "poetry.lock").exists():
            self.detected["package_manager"] = "poetry"
        elif (self.root / "uv.lock").exists():
            self.detected["package_manager"] = "uv"

    def _detect_monorepo(self):
        if (self.root / "pnpm-workspace.yaml").exists():
            self.detected["monorepo"] = True
        elif (self.root / "lerna.json").exists():
            self.detected["monorepo"] = True
        elif (self.root / "nx.json").exists():
            self.detected["monorepo"] = True
        elif (self.root / "turbo.json").exists():
            self.detected["monorepo"] = True
        pkg = self.root / "package.json"
        if pkg.exists():
            try:
                data = json.loads(pkg.read_text())
                if "workspaces" in data:
                    self.detected["monorepo"] = True
            except:
                pass

    def assess_harnessability(self) -> dict:
        """Evaluate ambient affordances that make the codebase harness-friendly."""
        affordances = {}

        # Static typing
        lang = self.detected.get("language")
        if lang == "typescript":
            affordances["static_typing"] = ("✅", "TypeScript", "Alta")
        elif lang in ("java", "kotlin", "rust", "go", "csharp", "dart"):
            affordances["static_typing"] = ("✅", lang.capitalize(), "Alta")
        elif lang == "python":
            # Check for mypy or pyright config
            has_type_config = any(
                (self.root / f).exists()
                for f in ["mypy.ini", ".mypy.ini", "pyrightconfig.json", "pyproject.toml"]
            )
            affordances["static_typing"] = (
                "⚠️", "Python com type hints (recomendado: mypy/pyright)" if has_type_config else "Python sem checker de tipos configurado",
                "Média"
            )
        else:
            affordances["static_typing"] = ("❌", "JavaScript puro ou linguagem sem tipagem", "Alta — sem type-checking como sensor")

        # Clear module boundaries
        has_src = (self.root / "src").is_dir()
        has_lib = (self.root / "lib").is_dir()
        has_pkg = (self.root / "pkg").is_dir()
        has_modules = any(
            (self.root / p).exists()
            for p in ["tsconfig.json", "go.mod", "pom.xml", "build.gradle"]
        )
        if has_src or has_lib or has_pkg or has_modules:
            affordances["module_boundaries"] = ("✅", "Estrutura de módulos detectada", "Alta")
        else:
            affordances["module_boundaries"] = ("⚠️", "Estrutura de módulos não clara", "Alta — constraints arquiteturais dependem disso")

        # Established framework
        fw = self.detected.get("framework")
        if fw:
            affordances["established_framework"] = ("✅", fw, "Média")
        else:
            affordances["established_framework"] = ("⚠️", "Framework não detectado ou custom", "Média — agentes erram mais sem convenções de framework")

        # Test coverage baseline
        has_test_runner = bool(self.detected.get("test_runner"))
        test_files = list(self.root.glob("tests/**/*.py"))[:5] + \
                     list(self.root.glob("test/**/*.ts"))[:5] + \
                     list(self.root.glob("**/*.test.ts"))[:5] + \
                     list(self.root.glob("**/*.spec.ts"))[:5] + \
                     list(self.root.glob("**/*_test.go"))[:5]
        if has_test_runner and test_files:
            affordances["test_baseline"] = ("✅", f"{len(self.detected['test_runner'])} test runner(s) + arquivos de teste detectados", "Alta")
        elif has_test_runner:
            affordances["test_baseline"] = ("⚠️", "Test runner detectado mas sem arquivos de teste encontrados", "Alta")
        else:
            affordances["test_baseline"] = ("❌", "Sem test runner ou testes detectados", "Alta — sensors comportamentais não funcionam")

        # Technical debt indicator (heuristic: presence of linter config)
        linter_configs = [
            ".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.yml",
            "eslint.config.js", "eslint.config.ts",
            ".pylintrc", "pyproject.toml",
            ".golangci.yml", ".golangci.yaml",
            "clippy.toml", ".clippy.toml",
        ]
        has_linter = any((self.root / f).exists() for f in linter_configs)
        if has_linter:
            affordances["linter_configured"] = ("✅", "Linter configurado", "Alta — sensor de maintainability ativo")
        else:
            affordances["linter_configured"] = ("⚠️", "Linter não configurado", "Alta — sensor de maintainability ausente")

        score = sum(1 for v in affordances.values() if v[0] == "✅")
        return {"affordances": affordances, "score": score, "max": len(affordances)}


def generate_harnessability_section(harness: dict) -> str:
    affordances = harness["affordances"]
    score = harness["score"]
    total = harness["max"]

    labels = {
        "static_typing": "Tipagem estática",
        "module_boundaries": "Limites de módulo",
        "established_framework": "Framework estabelecido",
        "test_baseline": "Baseline de testes",
        "linter_configured": "Linter configurado",
    }

    score_bar = "█" * score + "░" * (total - score)
    rows = "\n".join(
        f"| {labels.get(k, k)} | {v[0]} {v[1]} | {v[2]} |"
        for k, v in affordances.items()
    )

    return f"""
## Harnessability

> Avaliação das affordances ambientais que tornam o codebase controlável por agentes.
> Quanto maior o score, mais eficaz o harness — e menor a supervisão humana necessária.

**Score: {score}/{total}** `[{score_bar}]`

| Affordance | Status | Impacto no harness |
|------------|--------|--------------------|
{rows}

> Score baixo não impede adoção do Craft.ai — indica onde investir para aumentar a eficácia dos sensores.

"""


def generate_stack_md(detected: dict, project_root: str, harness: dict | None = None) -> str:
    lang = detected["language"] or "não detectada"
    fw = detected["framework"] or "não detectado"
    tests = ", ".join(detected["test_runner"]) or "não detectado"
    dbs = ", ".join(detected["database"]) or "nenhum detectado"
    ui = detected["ui_library"] or "nenhuma"
    orm = detected["orm"] or "nenhum"
    pkg = detected["package_manager"] or "não detectado"
    mono = "Sim" if detected["monorepo"] else "Não"

    content = f"""# Stack do Projeto

> Gerado automaticamente por `./sdd scan`. Editável.
> O assistente de IA lê este arquivo para adaptar código ao projeto.

## Stack detectada

| Item | Valor |
|------|-------|
| Linguagem | **{lang}** |
| Framework | **{fw}** |
| Test runner | {tests} |
| Banco de dados | {dbs} |
| UI Library | {ui} |
| ORM | {orm} |
| Package manager | {pkg} |
| Monorepo | {mono} |

## Convenções da stack

"""

    # Add stack-specific conventions
    if detected["language"] in ("typescript", "javascript"):
        content += """### TypeScript / JavaScript

- Use `const` por padrão, `let` quando necessário, nunca `var`
- Prefira arrow functions para callbacks e funções puras
- Use async/await sobre .then() chains
- Tipagem estrita: evite `any`, prefira tipos explícitos ou `unknown`
- Imports: use path aliases quando configurados (ex: `@/`)
"""

    if detected["language"] == "python":
        content += """### Python

- Type hints obrigatórios em funções públicas
- Use dataclasses ou pydantic para DTOs
- Async/await quando o framework suportar (FastAPI, Starlette)
- f-strings sobre .format() ou %
- Docstrings em funções públicas (Google style)
"""

    if detected["language"] in ("java", "kotlin"):
        content += """### Java / Kotlin

- Use records (Java 16+) ou data classes (Kotlin) para DTOs
- Injeção de dependência via construtor, não field injection
- Optional sobre null checks manuais
- Streams/sequences para transformações de coleções
"""

    if detected["language"] == "go":
        content += """### Go

- Error handling explícito: sempre verifique err
- Interfaces implícitas — defina no consumer, não no provider
- Table-driven tests
- Context propagation em toda chain de chamadas
"""

    if detected["language"] == "rust":
        content += """### Rust

- Result<T, E> para erros recuperáveis, panic! só para bugs
- Use ? operator para propagação de erros
- Derive traits quando possível (Clone, Debug, Serialize)
- Ownership e borrowing: prefira referências sobre clones
"""

    # Framework-specific
    if detected["framework"] == "Next.js":
        content += """
### Next.js

- App Router: use Server Components por padrão, Client Components só quando necessário
- 'use client' / 'use server' explícitos
- Fetch com revalidate para caching
- Middleware para auth e redirects
- Metadata API para SEO
"""

    if detected["framework"] == "FastAPI":
        content += """
### FastAPI

- Pydantic models para request/response validation
- Dependency injection via Depends()
- Background tasks para operações assíncronas
- HTTPException para erros de negócio
- Routers para organizar endpoints
"""

    if detected["framework"] == "Spring Boot":
        content += """
### Spring Boot

- @Service, @Repository, @Controller para separação de camadas
- Constructor injection (não @Autowired em fields)
- @Validated para input validation
- ResponseEntity para respostas HTTP tipadas
- Profiles para config por ambiente
"""

    if detected["framework"] == "NestJS":
        content += """
### NestJS

- Modules para organização
- DTOs com class-validator para validação
- Guards para autenticação/autorização
- Interceptors para transformação de response
- Pipes para validação e transformação de input
"""

    if detected["framework"] == "Django":
        content += """
### Django

- Class-based views para CRUD, function-based para lógica custom
- Serializers para validação de input
- Managers para queries complexas (não no view)
- Signals com moderação — prefira chamada explícita
- Migrations versionadas e reversíveis
"""

    # Test runner specific
    content += "\n## Padrões de teste\n\n"

    if "Jest" in detected["test_runner"] or "Vitest" in detected["test_runner"]:
        runner = "Vitest" if "Vitest" in detected["test_runner"] else "Jest"
        content += f"""### {runner}

- `describe` para agrupar por feature/cenário
- `it` / `test` descreve comportamento, não implementação
- `beforeEach` para setup, `afterEach` para cleanup
- Mock com `vi.mock()` / `jest.mock()` — prefira stubs sobre mocks
- Fixtures em `tests/fixtures/` com `_meta`
"""

    if "pytest" in detected["test_runner"]:
        content += """### pytest

- Fixtures com @pytest.fixture para setup reutilizável
- Parametrize para testar múltiplos inputs
- conftest.py para fixtures compartilhadas
- Markers para categorizar testes (unit, integration, e2e)
- Assert nativo — sem assertEqual
"""

    if "Playwright" in detected["test_runner"]:
        content += """### Playwright (E2E)

- Page Object Model para encapsular seletores
- Cenários BDD mapeiam diretamente para testes E2E
- Fixtures de Playwright para setup de browser/page
- Screenshots em falha para debug
- Retry em CI para flaky tests
"""

    if "go test" in detected["test_runner"]:
        content += """### go test

- Table-driven tests como padrão
- testify para assertions mais legíveis
- Subtests com t.Run() para cenários
- TestMain para setup/teardown global
- -race flag em CI
"""

    # ORM specific
    if detected["orm"]:
        content += f"\n## ORM: {detected['orm']}\n\n"
        if detected["orm"] == "Prisma":
            content += """- Schema como fonte de verdade (schema.prisma)
- Migrations geradas a partir do schema
- Select fields explícitos para queries — evite select all
- Transactions para operações multi-tabela
"""
        elif detected["orm"] == "SQLAlchemy":
            content += """- Models declarativos
- Session management com context manager
- Alembic para migrations
- Eager/lazy loading explícito
"""

    if harness:
        content += generate_harnessability_section(harness)

    content += """
## Regras para IA

1. Leia este arquivo antes de gerar código.
2. Siga as convenções da stack detectada.
3. Use o test runner detectado para gerar testes.
4. Se o projeto usa ORM, gere queries através dele — nunca SQL raw sem justificativa.
5. Se o projeto usa UI library, siga os padrões dela — não misture.
6. Consulte o score de Harnessability para entender onde os sensores são mais frágeis.
"""

    return content


def update_config(sdd_dir: str, detected: dict):
    config_path = os.path.join(sdd_dir, "config.json")
    if not os.path.exists(config_path):
        return

    with open(config_path) as f:
        config = json.load(f)

    config["stack"] = {
        "language": detected["language"],
        "framework": detected["framework"],
        "test_runner": detected["test_runner"],
        "database": detected["database"],
        "ui_library": detected["ui_library"],
        "orm": detected["orm"],
        "package_manager": detected["package_manager"],
        "monorepo": detected["monorepo"],
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)


def main():
    project_root = sys.argv[1] if len(sys.argv) > 1 else "."
    sdd_dir = os.path.join(project_root, ".sdd")

    scanner = StackScanner(project_root)
    detected = scanner.scan()
    harness = scanner.assess_harnessability()

    # Generate STACK.md
    stack_md = generate_stack_md(detected, project_root, harness)
    stack_path = os.path.join(sdd_dir, "STACK.md")
    with open(stack_path, "w") as f:
        f.write(stack_md)

    # Update config.json
    update_config(sdd_dir, detected)

    # Output results as JSON for the CLI to read
    print(json.dumps(detected, ensure_ascii=False))


if __name__ == "__main__":
    main()
