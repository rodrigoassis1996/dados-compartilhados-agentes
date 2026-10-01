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

# Registro dos marcadores por linguagem. Documentação + fonte da checagem de raiz
# em `_detect_language`. Marcador com curinga (`*.csproj`) NÃO está na raiz na
# maioria dos repos .NET (ex.: `src/Backend/App.sln`) e por isso é resolvido por
# varredura em `_dotnet_projects`, não por `(root / nome).exists()`.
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

# Extensões e nomes repetidos o suficiente para virarem constante (SonarCloud S1192).
CSPROJ_EXT = ".csproj"
SLN_EXT = ".sln"
PACKAGE_JSON = "package.json"

# Pastas que nunca entram na varredura: artefato de build e dependência baixada.
# Sem podar `bin/`/`obj/`, um repo .NET faz a contagem de arquivos explodir e a
# varredura fica lenta o suficiente para o dev achar que travou.
IGNORE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bin", "obj", "dist", "build", "out",
    ".venv", "venv", "env", "__pycache__", "target", "vendor", ".next", ".nuxt",
    ".vs", ".vscode", ".idea", "TestResults", "coverage", ".gradle", "Pods",
    ".terraform", ".code-mirror",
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
    # .NET — o framework web costuma vir do SDK do csproj (Microsoft.NET.Sdk.Web),
    # não de PackageReference; `_detect_dotnet_framework` cobre esse caso e compõe
    # o resultado (ex.: "ASP.NET Core 8 + Azure Functions"). Os pacotes abaixo são
    # o reforço para quando o SDK não é o Web.
    "aspnetcore": {"dep": ["microsoft.aspnetcore.app", "microsoft.aspnetcore.mvc.newtonsoftjson",
                           "microsoft.aspnetcore.authentication.jwtbearer",
                           "microsoft.aspnetcore.mvc.versioning"], "name": "ASP.NET Core"},
    "azure-functions": {"dep": ["microsoft.net.sdk.functions", "microsoft.azure.functions.worker"],
                        "name": "Azure Functions"},
    "blazor": {"dep": ["microsoft.aspnetcore.components.web"], "name": "Blazor"},
    "hotchocolate": {"dep": ["hotchocolate.aspnetcore"], "name": "GraphQL (HotChocolate)"},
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
    # .NET
    "xunit": {"dep": ["xunit", "xunit.v3", "xunit.runner.visualstudio"], "name": "xUnit"},
    "nunit": {"dep": ["nunit", "nunit3testadapter"], "name": "NUnit"},
    "mstest": {"dep": ["mstest.testframework", "mstest.testadapter"], "name": "MSTest"},
    "moq": {"dep": ["moq"], "name": "Moq"},
    "nsubstitute": {"dep": ["nsubstitute"], "name": "NSubstitute"},
    "fluentassertions": {"dep": ["fluentassertions"], "name": "FluentAssertions"},
    "coverlet": {"dep": ["coverlet.msbuild", "coverlet.collector"], "name": "Coverlet"},
    "testcontainers": {"dep": ["testcontainers", "testcontainers.mssql", "testcontainers.postgresql"],
                       "name": "Testcontainers"},
}

DB_PATTERNS = {
    "postgresql": {"dep": ["pg", "psycopg2", "psycopg", "postgresql", "postgres", "prisma"], "name": "PostgreSQL"},
    "mysql": {"dep": ["mysql", "mysql2", "mysqlclient", "pymysql"], "name": "MySQL"},
    "mongodb": {"dep": ["mongoose", "mongodb", "pymongo", "mongoid"], "name": "MongoDB"},
    "redis": {"dep": ["redis", "ioredis", "aioredis"], "name": "Redis"},
    "sqlite": {"dep": ["sqlite3", "better-sqlite3", "sqlite"], "name": "SQLite"},
    "dynamodb": {"dep": ["@aws-sdk/client-dynamodb", "boto3"], "name": "DynamoDB"},
    # .NET
    "sqlserver": {"dep": ["system.data.sqlclient", "microsoft.data.sqlclient",
                          "microsoft.entityframeworkcore.sqlserver", "dbup-sqlserver"],
                  "name": "SQL Server"},
    "cosmosdb": {"dep": ["microsoft.azure.cosmos", "microsoft.azure.documentdb.core"],
                 "name": "Cosmos DB"},
    "azure-table": {"dep": ["microsoft.azure.cosmos.table", "azure.data.tables"],
                    "name": "Azure Table Storage"},
    "mongodb-net": {"dep": ["mongodb.driver"], "name": "MongoDB"},
    "postgresql-net": {"dep": ["npgsql"], "name": "PostgreSQL"},
    "redis-net": {"dep": ["stackexchange.redis"], "name": "Redis"},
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
    # .NET
    "efcore": {"dep": ["microsoft.entityframeworkcore", "microsoft.entityframeworkcore.sqlserver"],
               "name": "Entity Framework Core"},
    "dapper": {"dep": ["dapper", "microorm.dapper.repositories", "dapper.contrib"],
               "name": "Dapper"},
    "nhibernate": {"dep": ["nhibernate"], "name": "NHibernate"},
}


class StackScanner:
    def __init__(self, project_root: str):
        self.root = Path(project_root)
        self.deps: set[str] = set()
        self.dev_deps: set[str] = set()
        self.all_deps: set[str] = set()
        self._surveyed = None
        self.target_frameworks: list[str] = []
        self.project_sdks: set[str] = set()
        # Quantos projetos referenciam cada pacote .NET. Serve para ordenar por
        # dominância: um repo pode ter Dapper em 9 projetos e EF Core em 2, e
        # reportar só o primeiro match do dicionário inverte qual é o ORM real.
        self.dep_counts: dict[str, int] = {}
        self._peso_match: dict[str, int] = {}
        self.detected = {
            "language": None,
            "framework": None,
            "test_runner": [],
            "database": [],
            "ui_library": None,
            "orm": None,
            "orm_secondary": [],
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

    def _walk(self):
        """Varre a árvore uma vez, podando IGNORE_DIRS. Devolve (dirpath, filenames)."""
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".sdd")]
            yield dirpath, filenames

    def _survey(self):
        """Inventário único da árvore: projetos .NET, package.json aninhados e
        contagem por extensão. Feito uma vez e memoizado — as detecções seguintes
        leem daqui em vez de refazer glob, que no Windows é caro."""
        if self._surveyed is not None:
            return self._surveyed

        sln, csproj, pkg_json, ext = [], [], [], {}
        for dirpath, filenames in self._walk():
            for fn in filenames:
                low = fn.lower()
                if low.endswith(SLN_EXT):
                    sln.append(os.path.join(dirpath, fn))
                elif low.endswith(CSPROJ_EXT):
                    csproj.append(os.path.join(dirpath, fn))
                elif low == PACKAGE_JSON:
                    pkg_json.append(os.path.join(dirpath, fn))
                dot = low.rfind(".")
                if dot > 0:
                    ext[low[dot:]] = ext.get(low[dot:], 0) + 1

        self._surveyed = {"sln": sln, "csproj": csproj, "package_json": pkg_json, "ext": ext}
        return self._surveyed

    def _dotnet_projects(self) -> list[str]:
        s = self._survey()
        return s["csproj"] or s["sln"]

    def _detect_language(self):
        # .NET primeiro, mas só quando domina. Um repo .NET com front embutido
        # (ex.: src/Frontend em React) tem package.json e tsconfig.json de um
        # subprojeto; sem a comparação por volume de arquivos ele seria
        # classificado como typescript/javascript — foi o que acontecia até aqui,
        # porque esta função nunca teve branch para C# e o fallback por extensão
        # testava .ts sem ter .cs na lista.
        s = self._survey()
        if s["csproj"] or s["sln"]:
            cs = s["ext"].get(".cs", 0)
            ts = s["ext"].get(".ts", 0) + s["ext"].get(".tsx", 0)
            js = s["ext"].get(".js", 0) + s["ext"].get(".jsx", 0)
            if cs >= max(ts, js):
                self.detected["language"] = "csharp"
                return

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
            # Fallback: linguagem com mais arquivos, não a primeira da lista.
            # Antes isto era um `break` na primeira extensão encontrada, com `.ts`
            # em primeiro lugar e sem `.cs` na lista — dois arquivos de boilerplate
            # bastavam para classificar o repo errado.
            candidates = [
                (".cs", "csharp"), (".ts", "typescript"), (".tsx", "typescript"),
                (".py", "python"), (".go", "go"), (".rs", "rust"),
                (".rb", "ruby"), (".php", "php"), (".js", "javascript"),
            ]
            ext_counts = self._survey()["ext"]
            best_lang, best_count = None, 0
            for ext, lang in candidates:
                n = ext_counts.get(ext, 0)
                if n > best_count:
                    best_lang, best_count = lang, n
            if best_lang:
                self.detected["language"] = best_lang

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

        # *.csproj (.NET) — PackageReference, TargetFramework e o SDK do projeto.
        # Os .csproj raramente estão na raiz (`src/Backend/App.API/App.API.csproj`),
        # então vêm do inventário da árvore, não de `root / nome`.
        self._load_dotnet_deps()

        # package.json aninhado — só quando a linguagem principal é C#. Repo .NET
        # com front embutido (`src/Frontend`) tem as deps de UI ali, e sem isto a
        # UI library nunca é detectada. Escopado a csharp para não mudar o
        # comportamento de repos JS/TS, onde a raiz já é a fonte correta.
        if self.detected["language"] == "csharp":
            for pj in self._survey()["package_json"][:5]:
                try:
                    with open(pj, encoding="utf-8") as f:
                        data = json.load(f)
                    self.all_deps |= {d.lower() for d in data.get("dependencies", {})}
                    self.all_deps |= {d.lower() for d in data.get("devDependencies", {})}
                except (OSError, json.JSONDecodeError):
                    continue

    def _load_dotnet_deps(self):
        for proj in self._dotnet_projects():
            if not proj.lower().endswith(CSPROJ_EXT):
                continue
            try:
                with open(proj, encoding="utf-8-sig", errors="replace") as f:
                    content = f.read()
            except OSError:
                continue
            self._parse_csproj(content)

    def _parse_csproj(self, content: str):
        """Extrai de um .csproj o que interessa à detecção: pacotes (com contagem,
        para ordenar por dominância), target frameworks e o SDK do projeto."""
        for pkg in re.findall(r'<PackageReference\s+[^>]*Include\s*=\s*"([^"]+)"', content):
            low = pkg.lower()
            self.all_deps.add(low)
            self.dep_counts[low] = self.dep_counts.get(low, 0) + 1

        for tf in re.findall(r'<TargetFrameworks?>([^<]+)</TargetFrameworks?>', content):
            for one in (x.strip() for x in tf.split(";")):
                if one and one not in self.target_frameworks:
                    self.target_frameworks.append(one)

        for sdk in re.findall(r'<Project\s+[^>]*Sdk\s*=\s*"([^"]+)"', content):
            self.project_sdks.add(sdk.split("/")[0].lower())

    def _match_patterns(self, patterns: dict) -> list[str]:
        # Dedup preservando ordem: chaves diferentes podem produzir o mesmo nome
        # (ex.: "mongodb" via mongoose e "mongodb-net" via MongoDB.Driver).
        # Quando há contagem por pacote (.NET), ordena por dominância — o
        # dicionário não sabe qual tecnologia é a principal do repo.
        found = []
        for key, info in patterns.items():
            deps_to_check = info.get("dep", [])
            atingidos = [d.lower() for d in deps_to_check if d in self.all_deps or d.lower() in self.all_deps]
            if atingidos and info["name"] not in found:
                peso = sum(self.dep_counts.get(d, 0) for d in atingidos)
                found.append(info["name"])
                self._peso_match[info["name"]] = peso

        if self.dep_counts:
            found.sort(key=lambda n: -self._peso_match.get(n, 0))
        return found

    def _dotnet_version(self) -> str:
        """Maior versão entre os TargetFrameworks (net6.0, net8.0, netstandard2.0…)."""
        best = None
        for tf in self.target_frameworks:
            m = re.match(r"net(?:coreapp)?(\d+)\.(\d+)$", tf.strip().lower())
            if m:
                v = (int(m.group(1)), int(m.group(2)))
                if best is None or v > best:
                    best = v
        return f"{best[0]}" if best else ""

    def _detect_dotnet_framework(self):
        """Compõe o framework .NET. Diferente das outras stacks, um repo .NET
        costuma hospedar mais de um host no mesmo repo (API web + Functions), e
        reportar só o primeiro match esconde metade do projeto."""
        parts = []
        ver = self._dotnet_version()

        is_web = "microsoft.net.sdk.web" in self.project_sdks or any(
            d in self.all_deps for d in FRAMEWORK_PATTERNS["aspnetcore"]["dep"]
        )
        if is_web:
            parts.append(f"ASP.NET Core {ver}".strip())
        if any(d in self.all_deps for d in FRAMEWORK_PATTERNS["azure-functions"]["dep"]):
            parts.append("Azure Functions")
        if any(d in self.all_deps for d in FRAMEWORK_PATTERNS["blazor"]["dep"]):
            parts.append("Blazor")
        if any(d in self.all_deps for d in FRAMEWORK_PATTERNS["hotchocolate"]["dep"]):
            parts.append("GraphQL (HotChocolate)")

        if parts:
            self.detected["framework"] = " + ".join(parts)
        elif ver:
            self.detected["framework"] = f".NET {ver}"

    def _detect_framework(self):
        if self.detected["language"] == "csharp":
            self._detect_dotnet_framework()
            if self.detected["framework"]:
                return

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

        # Em repo .NET o framework reportado é o do backend, então o front embutido
        # (src/Frontend em React/Vue/Angular) não aparece em lugar nenhum. Reporta
        # como UI library, que é onde alguém procuraria por ele.
        if self.detected["language"] == "csharp":
            for dep, nome in (("react", "React"), ("vue", "Vue"),
                              ("@angular/core", "Angular"), ("svelte", "Svelte")):
                if dep in self.all_deps:
                    atual = self.detected["ui_library"]
                    self.detected["ui_library"] = f"{nome} ({atual})" if atual else nome
                    break

    def _detect_orm(self):
        results = self._match_patterns(ORM_PATTERNS)
        if results:
            # results[0] é o dominante (mais projetos referenciando). Os demais
            # ficam registrados: repo que usa Dapper no geral e EF Core num canto
            # precisa mostrar os dois, senão a convenção gerada exclui metade.
            self.detected["orm"] = results[0]
            if len(results) > 1:
                self.detected["orm_secondary"] = results[1:]

    def _detect_package_manager(self):
        # .NET primeiro: um repo .NET com front embutido tem package-lock.json de um
        # subprojeto, e reportar "npm" como gerenciador do repo inverte a realidade.
        if self.detected["language"] == "csharp" and self._dotnet_projects():
            tem_npm = any(
                (self.root / f).exists() for f in ("package-lock.json", "yarn.lock")
            ) or bool(self._survey()["package_json"])
            self.detected["package_manager"] = "nuget + npm" if tem_npm else "nuget"
            return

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

    def _has_nullable_enabled(self) -> bool:
        alvos = [p for p in self._dotnet_projects() if p.lower().endswith(CSPROJ_EXT)]
        for extra in ("Directory.Build.props", "src/Directory.Build.props"):
            caminho = self.root / extra
            if caminho.exists():
                alvos.append(str(caminho))
        for proj in alvos:
            try:
                with open(proj, encoding="utf-8-sig", errors="replace") as f:
                    if re.search(r"<Nullable>\s*enable\s*</Nullable>", f.read(), re.I):
                        return True
            except OSError:
                continue
        return False

    def _find_upwards_config(self, nomes: tuple[str, ...], profundidade: int = 3) -> bool:
        """Procura arquivo de config em até N níveis, não só na raiz. Repo com
        solução em `src/Backend/` guarda o .editorconfig junto da solução."""
        for nome in nomes:
            if (self.root / nome).exists():
                return True
        for dirpath, filenames in self._walk():
            rel = os.path.relpath(dirpath, self.root)
            if rel != "." and rel.count(os.sep) + 1 > profundidade:
                continue
            for nome in nomes:
                if nome in filenames:
                    return True
        return False

    def assess_harnessability(self) -> dict:
        """Evaluate ambient affordances that make the codebase harness-friendly."""
        affordances = {}

        # Static typing
        lang = self.detected.get("language")
        if lang == "typescript":
            affordances["static_typing"] = ("✅", "TypeScript", "Alta")
        elif lang == "csharp":
            # `<Nullable>enable</Nullable>` muda o que o compilador consegue provar.
            # Sem ele o type-checker não é sensor de nulabilidade, e vale dizer isso
            # em vez de dar ✅ cheio só por ser linguagem tipada.
            versao = self._dotnet_version()
            rotulo = f"C# (.NET {versao})" if versao else "C#"
            if self._has_nullable_enabled():
                affordances["static_typing"] = ("✅", f"{rotulo}, nullable habilitado", "Alta")
            else:
                affordances["static_typing"] = (
                    "⚠️", f"{rotulo} — forte, mas sem nullable habilitado", "Alta"
                )
        elif lang in ("java", "kotlin", "rust", "go", "dart"):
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
        ) or bool(self._dotnet_projects())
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
        # .NET: a convenção é `<Classe>Test.cs`/`<Classe>Tests.cs` em projeto
        # `*.Tests*.csproj` — nenhum dos globs acima casa com isso, então um repo
        # .NET com suíte completa era reportado como "sem testes detectados".
        if not test_files and self.detected.get("language") == "csharp":
            projetos_teste = [
                p for p in self._dotnet_projects()
                if re.search(r"tests?", os.path.basename(p), re.I)
            ]
            if projetos_teste:
                test_files = projetos_teste[:5]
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
        # .NET: o analisador é o Roslyn/FxCop via .editorconfig ou Directory.Build.props,
        # e em solução dentro de `src/` esses arquivos não ficam na raiz do repo.
        if not has_linter and self.detected.get("language") == "csharp":
            has_linter = self._find_upwards_config(
                (".editorconfig", "Directory.Build.props", ".globalconfig")
            ) or any(
                d in self.all_deps
                for d in ("microsoft.codeanalysis.fxcopanalyzers",
                          "microsoft.codeanalysis.netanalyzers",
                          "stylecop.analyzers", "sonaranalyzer.csharp")
            )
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


LANG_LABELS = {
    "csharp": "C#",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "python": "Python",
    "java": "Java",
    "kotlin": "Kotlin",
    "go": "Go",
    "rust": "Rust",
    "ruby": "Ruby",
    "php": "PHP",
    "dart": "Dart",
}


def generate_stack_md(detected: dict, project_root: str, harness: dict | None = None,
                      target_frameworks: list[str] | None = None) -> str:
    # Rótulo legível em vez da chave interna: a tabela é lida por humano e por
    # agente, e "csharp" cru já foi confundido com nome de framework.
    lang = LANG_LABELS.get(detected["language"], detected["language"]) or "não detectada"
    if detected["language"] == "csharp" and target_frameworks:
        lang = f"{lang} ({', '.join(target_frameworks)})"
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

    if detected["language"] == "csharp":
        content += """### C# / .NET

- Injeção de dependência via construtor, registrada no `Program.cs`/`Startup.cs`
- `async`/`await` de ponta a ponta: não bloqueie com `.Result` nem `.GetAwaiter().GetResult()`
- Respeite a direção das dependências entre projetos da solução (API → Service → DataAccess)
- DTO como `record` quando a versão da linguagem permitir; nunca exponha entidade de banco no contrato da API
- Valide `null` explicitamente enquanto `<Nullable>` não estiver habilitado
- **Todo comando de banco em operação de volume declara `commandTimeout` explícito** — o default do `SqlCommand` é 30s, e `Connection Timeout` da connection string é timeout de conexão, não de comando
- `IDisposable` sempre com `using`; transação nunca depende do descarte implícito da conexão para dar rollback
- Exceção de negócio com tipo próprio, mapeada para o status HTTP correto — 500 genérico não informa o usuário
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

    if "xUnit" in detected["test_runner"] or "NUnit" in detected["test_runner"] \
            or "MSTest" in detected["test_runner"]:
        runner = next(r for r in ("xUnit", "NUnit", "MSTest") if r in detected["test_runner"])
        # \n inicial: sem ele o bloco cola no anterior quando o repo tem mais de um
        # runner (ex.: .NET no backend e Jest no front) e o markdown perde o heading.
        content += f"""
### {runner}

- Um arquivo de teste por classe sob teste (`<Classe>Test.cs`), no projeto `*.Tests*`
- Nome do teste descreve comportamento, não implementação
- `[Theory]` + `[InlineData]` (xUnit) para múltiplos casos em vez de teste duplicado
- Isole a dependência externa com mock/stub; não bata em serviço real no teste unitário
- Teste de integração sobe a dependência de verdade (container) e tem fixture versionada junto
"""
        if "Testcontainers" in detected["test_runner"]:
            content += """- Testcontainers disponível: teste de integração sobe o banco em container, com dado de bootstrap versionado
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
        if detected.get("orm_secondary"):
            content += (
                f"> Também presente no repo: **{', '.join(detected['orm_secondary'])}**. "
                f"`{detected['orm']}` é o dominante (mais projetos referenciando) — "
                f"confirme qual vale para o código novo antes de seguir as convenções abaixo.\n\n"
            )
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
        elif detected["orm"] == "Dapper":
            content += """- Micro-ORM: o SQL é explícito e é você quem o escreve — revise plano de execução em query de volume
- Parâmetro sempre por objeto anônimo (`new { id }`), nunca por concatenação de string
- `commandTimeout` explícito em qualquer comando que processe lote
- Operação em lote via `SqlBulkCopy`/bulk helper, não em laço de `Execute`
- Transação com escopo explícito, commit e rollback visíveis no código
"""
        elif detected["orm"] == "Entity Framework Core":
            content += """- Migrations versionadas e reversíveis
- `AsNoTracking()` em leitura que não vai ser alterada
- Projete o que precisa (`Select`) em vez de materializar a entidade inteira
- Cuidado com N+1: use `Include`/`ThenInclude` de forma consciente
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


CONFIG_DEFAULTS = {
    "conventions": {
        "branch_pattern": "{type}/{story-id}-{descricao}",
        "commit_format": "conventional",
        "story_id_format": "STORY-{NNN}",
        "adr_id_format": "ADR-{NNN}",
    },
    "extensions": {"ddd": False, "contract_testing": False},
    "mcps": {
        "git": True, "context7": True, "markitdown": True,
        "playwright": False, "sonar": False, "dbhub": False,
    },
}


def update_config(sdd_dir: str, detected: dict, project_root: str = ".") -> str:
    """Grava a stack detectada no config.json. Devolve 'criado', 'atualizado' ou
    'falhou', para o chamador poder relatar o que de fato aconteceu.

    Antes esta função saía calada quando o arquivo não existia (`return` seco), e
    o wrapper anunciava "config.json atualizado" de qualquer forma. Numa instalação
    nova do kit o arquivo nunca existe — o instalador não o copia de propósito,
    porque é repo-específico — então o resultado era 100% das vezes uma mensagem
    de sucesso sem nada escrito no disco.
    """
    config_path = os.path.join(sdd_dir, "config.json")
    novo = not os.path.exists(config_path)

    if novo:
        nome = os.path.basename(os.path.abspath(project_root))
        config = {"project": {"name": nome}}
        config.update({k: json.loads(json.dumps(v)) for k, v in CONFIG_DEFAULTS.items()})
    else:
        # encoding explicito: sem ele o Python usa a codepage do SO (cp1252 no Windows)
        # e qualquer caractere fora dela estoura UnicodeDecodeError/UnicodeEncodeError.
        try:
            with open(config_path, encoding="utf-8") as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError):
            return "falhou"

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

    # Sem os.makedirs de proposito: este script MORA em .sdd/scripts/, logo o
    # diretorio sempre existe quando ele roda. Criar diretorio a partir de um
    # caminho vindo de sys.argv amplia o alcance da escrita sem necessidade
    # (SonarCloud pythonsecurity:S8707).
    if not os.path.isdir(sdd_dir):
        return "falhou"

    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
            f.write("\n")
    except OSError:
        return "falhou"

    return "criado" if novo else "atualizado"


def main():
    project_root = sys.argv[1] if len(sys.argv) > 1 else "."
    sdd_dir = os.path.join(project_root, ".sdd")

    scanner = StackScanner(project_root)
    detected = scanner.scan()
    harness = scanner.assess_harnessability()

    # Generate STACK.md
    stack_md = generate_stack_md(detected, project_root, harness, scanner.target_frameworks)
    stack_path = os.path.join(sdd_dir, "STACK.md")
    # encoding explicito: o STACK.md gerado tem emoji e box-drawing, que a codepage
    # cp1252 do Windows nao representa — sem isto o `./sdd scan` morre com
    # UnicodeEncodeError: 'charmap' codec can't encode characters.
    with open(stack_path, "w", encoding="utf-8") as f:
        f.write(stack_md)

    # Update config.json
    config_status = update_config(sdd_dir, detected, project_root)

    # Output results as JSON for the CLI to read.
    # `config_status` vai junto para o wrapper anunciar o que realmente aconteceu
    # em vez de imprimir sucesso fixo.
    saida = dict(detected)
    saida["config_status"] = config_status
    saida["target_frameworks"] = scanner.target_frameworks
    print(json.dumps(saida, ensure_ascii=False))


if __name__ == "__main__":
    main()
