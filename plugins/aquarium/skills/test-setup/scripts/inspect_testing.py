"""Inspect the structural Aquarium test contract without executing project code."""

from __future__ import annotations

import argparse
import ast
import configparser
import fnmatch
import json
import math
import re
import shlex
import sys
import tomllib
from pathlib import Path
from typing import Any, NamedTuple

SCHEMA_VERSION = "aquarium-test-setup-inspection.v2"
ERROR_SCHEMA_VERSION = "aquarium-test-setup-inspection-error.v1"
CONTRACT_MARKER = "aquarium-test-contract/v2"
LEGACY_CONTRACT_MARKER = "aquarium-test-contract/v1"


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


TESTING_HEADINGS = tuple(
    re.findall(
        r"[^|]+",
        "Contract|Canonical Commands|Stage Mapping|Test Frameworks|"
        "Gaori Mapping|E2E Environment|Language Diagnostics|Legacy Waivers",
    )
)
MAKE_STAGES = ("test-prepare", "test-unit", "test-int", "test-e2e")
MAKE_TARGETS = ("test", *MAKE_STAGES, "test-deploy", "test-release")


PROHIBITED_OFFLINE_TARGETS = _words("test-offline test-online")
PROHIBITED_DIST_TARGETS = _words(
    "dist dist-patch dist-preflight patch-release-preflight release-prepare"
)
PROHIBITED_GAORI_IDS = _words("full offline online test-offline integration")
EXCLUDED_TREE_DIRS = _words(
    ".git .venv venv .tox node_modules vendor generated dist build target "
    "coverage _workspace fixtures testdata tests test docs documentation"
)
PYTEST_VALUE_OPTS = _words(
    "--assert --basetemp --capture --color --confcutdir --debug --deselect "
    "--doctest-glob --doctest-report --durations --durations-min --import-mode "
    "--ignore --ignore-glob --junitxml --junit-xml --junitprefix --junit-prefix "
    "--lfnf --last-failed-no-failures --log-auto-indent --log-cli-date-format "
    "--log-cli-format --log-cli-level --log-date-format --log-disable --log-file "
    "--log-file-date-format --log-file-format --log-file-level --log-file-mode "
    "--log-format --log-level --max-warnings --maxfail --override-ini --pastebin "
    "--pdbcls --pythonwarnings --report-chars --rootdir --show-capture --tb "
    "--verbosity -c -k -m -o -p -r -W"
)
PYTEST_FLAG_OPTS = _words(
    "--cache-clear --collect-in-virtualenv --continue-on-collection-errors "
    "--disable-plugin-autoload --disable-warnings --doctest-continue-on-failure "
    "--doctest-ignore-import-errors --doctest-modules --failed-first --ff "
    "--full-trace --keep-duplicates --last-failed --lf --new-first --nf "
    "--no-fold-skipped --no-header --no-showlocals --no-summary --noconftest "
    "--pdb --pyargs --quiet --runxfail --setup-show --showlocals --stepwise "
    "--stepwise-reset --stepwise-skip --strict --strict-config --strict-markers "
    "--trace --trace-config --verbose --xfail-tb -l -q -s -v -x"
)
REQUIRED_GAORI_IDS = {
    k: "test" if k == "base" else (k if k == "test-release" else f"test-{k}")
    for k in ("base", "prepare", "unit", "int", "e2e", "deploy", "test-release")
}
CONDITIONAL_GAORI_IDS = {
    k: k if k == "release" else f"test-{k}"
    for k in _words(
        "release e2e-system e2e-ui deploy-unit deploy-int deploy-e2e "
        "deploy-e2e-system deploy-e2e-ui test-release-unit test-release-int "
        "test-release-e2e"
    )
}
TARGET_PATTERN = re.compile(r"^([^\s:#=][^:=]*?):(?![=])(.*)$")
PINNED_BUN_PATTERN = re.compile(r"^bun@\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
GO_GINKGO_MODULE = "github.com/onsi/ginkgo/v2"
GO_GOMEGA_MODULE = "github.com/onsi/gomega"
PYTEST_COMMAND_PATTERN = re.compile(
    r"^\s*[@+]*\s*(?:(?P<runner>\$\([^)]+\)|\$\{[^}]+\}|(?:\S*/)?python(?:\d+(?:\.\d+)*)?)\s+-m\s+)?pytest(?=\s|$)"
)
UNITTEST_COMMAND_PATTERN = re.compile(
    r"^\s*[@+]*\s*(?:(?P<runner>\$\([^)]+\)|\$\{[^}]+\}|(?:\S*/)?python(?:\d+(?:\.\d+)*)?)\s+-m\s+)?unittest(?=\s|$)"
)
LEGACY_PYTHON_COMMAND_PATTERN = re.compile(
    r"^\s*[@+]*\s*(?:(?P<runner>\$\([^)]+\)|\$\{[^}]+\}|(?:\S*/)?python(?:\d+(?:\.\d+)*)?)\s+-m\s+)?(?:\S*/)?(?:nose|nose2|nosetests)(?=\s|$)"
)
SENSITIVE_PATH_COMPONENT = re.compile(
    r"(?i)(?:^|[._-])(?:auth(?:entication)?|credentials?|keys?|secrets?|tokens?)(?:[._-]|$)"
)
INFORMATION_ONLY_ARGUMENT = re.compile(
    r"(?:^|[\s\"'\[,;&|()])(?:--help|-h|--version|-V|--collect-only|--collectonly|--co|--fixtures(?:-per-test)?|--funcargs|--markers|--cache-show(?:=\S+)?|--setup-plan|--setup-only|--list|--list-tests|--no-run|--dry-run(?:=true)?|--dryRun(?:=true)?)(?:[\s\"'\],};&|()]|$)"
)
INFORMATION_ONLY_SUBCOMMAND = re.compile(
    r"^\s*[@+]*\s*(?:(?:bun\s+run\s+)?vitest\s+list|"
    r"ginkgo\s+(?:build|help|labels|outline|version))(?:\s|$)"
)
MAKE_ALIAS_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z_][A-Za-z0-9_]*\s*=\s*[^\s;&|]*make"
)
OPAQUE_PARAMETER_DEFAULT = re.compile(r"\$\{[^}]*:-[^}]*\}")
OPAQUE_SHELL_EXPANSION = re.compile(r"`[^`]*`|\$")


class InspectionError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InspectionError("invalid_arguments", "invalid command-line arguments")


def strict_json_loads(content: str) -> Any:
    def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        res: dict[str, Any] = {}
        for k, v in pairs:
            if k in res:
                raise ValueError("duplicate JSON key")
            res[k] = v
        return res

    def _float(v: str) -> float:
        f = float(v)
        if not math.isfinite(f):
            raise ValueError("non-finite JSON number")
        return f

    return json.loads(
        content,
        object_pairs_hook=_pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(
            ValueError("invalid JSON constant")
        ),
        parse_float=_float,
    )


def _err(findings: list[dict[str, str]], code: str, message: str) -> None:
    findings.append({"code": code, "severity": "error", "message": message})


def _unv(findings: list[dict[str, str]], code: str, message: str) -> None:
    findings.append({"code": code, "severity": "unverifiable", "message": message})


def _stages_run_canonical(
    commands: dict[str, list[str]], int_na: bool, pattern: str, extra: Any = None
) -> bool:
    return bool(commands["test-unit"]) and all(
        (stage == "test-int" and int_na)
        or (
            bool(commands[stage])
            and any(
                command_preserves_failure(c)
                and command_executes_tests(c)
                and command_has_runner(pattern, c)
                and (extra is None or extra(c))
                for c in commands[stage]
            )
        )
        for stage in ("test-unit", "test-int")
    )


def sensitive_relative_path(path: Path, repository: Path) -> bool:
    try:
        parts = path.relative_to(repository).parts
    except ValueError:
        return True
    return any(
        part.lower().startswith(".env") or SENSITIVE_PATH_COMPONENT.search(part)
        for part in parts
    )


def detect_languages(repository: Path, package: dict[str, Any] | None) -> list[str]:
    languages: set[str] = set()
    if safe_repository_file(repository / "go.mod", repository):
        languages.add("go")
    if safe_repository_file(repository / "Cargo.toml", repository):
        languages.add("rust")
    python_authority = any(
        safe_repository_file(repository / n, repository)
        for n in ("pyproject.toml", "setup.py", "setup.cfg")
    ) or any(
        not sensitive_relative_path(p, repository)
        and safe_repository_file(p, repository)
        for p in repository.glob("requirements*.txt")
    )
    if safe_repository_file(repository / "pubspec.yaml", repository):
        languages.add("dart")
    typescript_manifest = any(
        safe_repository_file(path, repository)
        for path in repository.glob("tsconfig*.json")
    ) or "typescript" in package_dependencies(package)
    if typescript_manifest:
        languages.add("typescript")
    if python_authority:
        py_prod = False
        try:
            cfg = tomllib.loads(
                read_optional_text(repository / "pyproject.toml", repository)
            )
            tool = cfg.get("tool", {})
            py_prod = isinstance(cfg.get("project"), dict) or (
                isinstance(tool, dict) and isinstance(tool.get("poetry"), dict)
            )
        except (ValueError, RecursionError):
            pass
        ini = _read_ini(repository, "setup.cfg")
        py_prod = py_prod or bool(ini and ini.has_section("metadata"))
        try:
            tree = ast.parse(read_optional_text(repository / "setup.py", repository))
            py_prod = py_prod or any(
                isinstance(n, ast.Call) and any(kw.arg == "name" for kw in n.keywords)
                for n in ast.walk(tree)
            )
        except (SyntaxError, ValueError, RecursionError):
            pass
        if not languages or py_prod:
            languages.add("python")
    if "python" not in languages:
        executable_authority = read_optional_text(repository / "Makefile", repository)
        if package and "typescript" in languages:
            scripts = package.get("scripts")
            if isinstance(scripts, dict):
                executable_authority += "\n" + "\n".join(
                    value
                    for name, value in scripts.items()
                    if name in {"test:unit", "test:int"} and isinstance(value, str)
                )
        python_runner = re.search(
            r"(?:^|[\s;&|])(?:(?:\S*/)?python(?:\d+(?:\.\d+)*)?\s+-m\s+)?"
            r"(?:pytest|unittest|(?:\S*/)?nose(?:2)?|(?:\S*/)?nosetests)(?:\s|$)",
            executable_authority,
        )
        owned_python_e2e_roots: list[Path] = []
        if package and "typescript" in languages:
            scripts = package.get("scripts")
            e2e_command = scripts.get("test:e2e") if isinstance(scripts, dict) else None
            if isinstance(e2e_command, str):
                try:
                    tokens = shlex.split(e2e_command, posix=True)
                except ValueError:
                    tokens = []
                pytest_index = next(
                    (
                        index
                        for index, token in enumerate(tokens)
                        if Path(token).name == "pytest"
                    ),
                    None,
                )
                if pytest_index is not None:
                    skip_value = False
                    ambiguous_option = False
                    for token in tokens[pytest_index + 1 :]:
                        if token in {"&&", "||", ";", "|"}:
                            break
                        if skip_value:
                            skip_value = False
                            continue
                        option = token.split("=", 1)[0]
                        if token == "--":
                            continue
                        if option in PYTEST_VALUE_OPTS:
                            skip_value = "=" not in token
                            continue
                        if token.startswith("-"):
                            if option not in PYTEST_FLAG_OPTS:
                                ambiguous_option = True
                                break
                            continue
                        if "$" in token:
                            continue
                        candidate = Path(token.split("::", 1)[0])
                        if (
                            not candidate.is_absolute()
                            and candidate.parts
                            and candidate.parts[0] not in {".", ".."}
                        ):
                            owned_python_e2e_roots.append(candidate)
                    if ambiguous_option:
                        owned_python_e2e_roots.clear()

        def typescript_owned_e2e_source(path: Path) -> bool:
            if "typescript" not in languages:
                return False
            relative = path.relative_to(repository)
            return any(
                relative == root or root in relative.parents
                for root in owned_python_e2e_roots
            )

        python_source = any(
            safe_repository_file(path, repository)
            and not sensitive_relative_path(path, repository)
            for path in repository.rglob("*.py")
            if not (
                EXCLUDED_TREE_DIRS
                | {"tools", "scripts"}
                - {"coverage", "_workspace", "testdata", "documentation"}
            ).intersection(path.relative_to(repository).parts)
            and path != repository / "setup.py"
            and not typescript_owned_e2e_source(path)
        )
        if python_source or (python_runner and not languages):
            languages.add("python")
    return sorted(languages)


def product_workspaces(repository: Path) -> dict[str, Any]:
    """Discover bounded product module facts without evaluating workspace code."""
    ext_map = dict(
        p.split(":")
        for p in _words(
            ".csproj:csharp .java:java .kt:kotlin .swift:swift .c:c .cpp:cpp .rb:ruby .js:javascript"
        )
    )
    js_cfg = _words(
        "eslint.config.js .eslintrc.js prettier.config.js .prettierrc.js vite.config.js vitest.config.js rollup.config.js webpack.config.js postcss.config.js tailwind.config.js"
    )
    modules: list[dict[str, Any]] = []
    pending, gaps, unsupported = [repository], [], set()
    while pending:
        d = pending.pop()
        rel = str(d.relative_to(repository))
        try:
            children = list(d.iterdir())
        except OSError:
            gaps.append(rel or ".")
            continue
        for c in children:
            if sensitive_relative_path(c, repository):
                continue
            if c.is_symlink():
                gaps.append(str(c.relative_to(repository)))
                continue
            if (
                c.is_dir()
                and c.name not in EXCLUDED_TREE_DIRS
                and not c.name.startswith(".")
            ):
                pending.append(c)
            if c.suffix in ext_map and c.is_file() and c.name not in js_cfg:
                unsupported.add(ext_map[c.suffix])
        if d == repository:
            continue
        langs = {
            lang
            for name, lang in (
                p.split(":")
                for p in _words("go.mod:go Cargo.toml:rust pubspec.yaml:dart")
            )
            if safe_repository_file(d / name, repository)
        }
        if safe_repository_file(d / "pyproject.toml", repository):
            try:
                cfg = tomllib.loads((d / "pyproject.toml").read_text())
                tool = cfg.get("tool", {})
                if not isinstance(tool, dict):
                    gaps.append(rel)
                if isinstance(cfg.get("project"), dict) or (
                    isinstance(tool, dict) and isinstance(tool.get("poetry"), dict)
                ):
                    langs.add("python")
            except (OSError, UnicodeError, ValueError, RecursionError):
                gaps.append(rel)
        pkg, pkg_res = read_package(d)
        if pkg_res.get("error"):
            gaps.append(rel)
        if "typescript" in package_dependencies(pkg) or any(
            safe_repository_file(p, repository) for p in d.glob("tsconfig*.json")
        ):
            langs.add("typescript")
        if langs:
            modules.append(
                {
                    "path": rel,
                    "languages": sorted(langs),
                    "handlers": "requires-source-inspection",
                }
            )
    return {
        "modules": sorted(modules, key=lambda r: r["path"]),
        "unverified_paths": sorted(set(gaps)),
        "unsupported_languages": sorted(unsupported),
        "excluded_tree_names": sorted(EXCLUDED_TREE_DIRS),
        "classification": "manifest-candidates-require-product-role-inspection",
        "discovery_complete": False,
    }


def selected_profile(languages: list[str]) -> str:
    if "typescript" in languages and len(languages) > 1:
        return "polyglot-make"
    return "make"


def safe_repository_file(path: Path, repository: Path) -> bool:
    try:
        relative = path.relative_to(repository)
    except ValueError:
        return False
    current = repository
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return False
    return current.is_file()


def nonempty_repository_file(path: Path, repository: Path) -> bool:
    if not safe_repository_file(path, repository):
        return False
    try:
        return path.stat().st_size > 0
    except OSError:
        return False


def unsafe_root_authorities(repository: Path) -> list[str]:
    names = _words(
        "go.mod Cargo.toml pyproject.toml setup.py setup.cfg pytest.ini tox.ini "
        "pubspec.yaml package.json bun.lock bun.lockb package-lock.json "
        "npm-shrinkwrap.json pnpm-lock.yaml yarn.lock TESTING.md Makefile"
    )
    candidates = [
        *(repository / name for name in names),
        *repository.glob("requirements*.txt"),
        *repository.glob("tsconfig*.json"),
    ]
    return sorted(
        str(p.relative_to(repository))
        for p in candidates
        if (p.exists() or p.is_symlink()) and not safe_repository_file(p, repository)
    )


def lexical_path_symlinked(path: Path) -> bool:
    lex = path if path.is_absolute() else Path.cwd() / path
    cur = Path(lex.anchor)
    for part in lex.parts[1:]:
        if part == ".":
            continue
        cur = cur.parent if part == ".." else cur / part
        if part != ".." and cur.is_symlink():
            return True
    return False


def normalize_shell_token_joins(command: str) -> str:
    return re.sub(r"(?<=[A-Za-z0-9_-])[\"'\\]+(?=[A-Za-z0-9_-])", "", command)


def read_optional_text(path: Path, repository: Path) -> str:
    try:
        return path.read_text("utf-8") if safe_repository_file(path, repository) else ""
    except (OSError, UnicodeError):
        return ""


def package_dependencies(package: dict[str, Any] | None) -> set[str]:
    secs = ("dependencies", "devDependencies", "peerDependencies")
    return {
        k
        for s in (secs if package else ())
        if isinstance(m := package.get(s), dict)
        for k in m
        if isinstance(k, str)
    }


def framework_entry(
    language: str,
    canonical: list[str],
    detected: list[str],
    status: str,
    parser: str,
    parser_support: str = "supported",
) -> dict[str, Any]:
    return {
        "language": language,
        "canonical": canonical,
        "detected": detected,
        "status": status,
        "waiver_required": status == "waiver_required",
        "unit_int_parser": parser,
        "parser_support": parser_support,
    }


def stage_commands(
    repository: Path, package: dict[str, Any] | None
) -> dict[str, list[str]]:
    targets, _, _ = parse_makefile(
        read_optional_text(repository / "Makefile", repository)
    )
    variables = make_variable_values(repository)
    scripts = (
        package.get("scripts")
        if package and isinstance(package.get("scripts"), dict)
        else {}
    )

    def _expand(cur: str, raw: list[str], seen: frozenset[str]) -> list[str]:
        out: list[str] = []
        for command in raw:
            seq = recipe_sequence(command)
            if not seq or not command_preserves_failure(command):
                out.append(command)
                continue
            for words in seq:
                uw = bun_run_words(unwrap_command_words(words))
                subs = _substages_call(words)
                if subs is not None or (
                    uw
                    and uw[0] in {"$(MAKE)", "${MAKE}"}
                    and len(
                        args := uw[2:]
                        if uw[1:2] == ["--no-print-directory"]
                        else uw[1:]
                    )
                    == 1
                    and args[0] not in seen
                ):
                    for sub in subs if subs is not None else args:
                        if sub not in seen:
                            raw_sub = make_stage_commands(targets, sub) or []
                            out.extend(_expand(sub, raw_sub, seen | {sub}))
                    continue
                names = {
                    cur.replace("test-", "test:"),
                    *(s.replace("test-", "test:") for s in seen),
                }
                if (
                    len(uw) == 3
                    and uw[0] in {"bun", "$(BUN)", "${BUN}"}
                    and uw[1] == "run"
                    and uw[2] in names
                    and runner_variable_is(command, "BUN", "bun", variables)
                    and isinstance(scripts.get(uw[2]), str)
                ):
                    out.append(scripts[uw[2]])
                else:
                    out.append(shlex.join(uw))
        return out

    return {
        st: _expand(st, make_stage_commands(targets, st) or [], frozenset({st}))
        for st in ("test-unit", "test-int", "test-e2e", "test-deploy", "test-release")
    }


def shell_sequence(command: str) -> list[list[str]] | None:
    """Read simple commands joined by &&, without evaluating shell or Make code."""
    command = command.strip()
    fragments: list[str] = []
    start = index = 0
    quote = ""
    while index < len(command):
        char = command[index]
        if char == "\\" and quote != "'":
            index += 2
            continue
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "#" and (index == 0 or command[index - 1].isspace()):
            end = command.find("\n", index)
            if end != -1 and command[end:].strip():
                return None
            command = command[:index]
            break
        elif char == "$":
            reference = re.match(r"\$\([A-Za-z_][A-Za-z0-9_]*\)", command[index:])
            if reference:
                index += len(reference.group())
                continue
        elif command.startswith("&&", index):
            fragments.append(command[start:index])
            index += 2
            while index < len(command) and command[index].isspace():
                index += 1
            start = index
            continue
        elif char in ";&|()<>\n\r":
            return None
        index += 1
    fragments.append(command[start:])
    try:
        words = [
            shlex.split(fragment.replace("\\\n", ""), comments=True)
            for fragment in fragments
        ]
    except ValueError:
        return None
    return words if all(words) else None


def bun_run_words(words: list[str]) -> list[str]:
    if words[:1] not in (["bun"], ["$(BUN)"], ["${BUN}"]):
        return words
    arguments = words[1:]
    if arguments[:1] == ["--no-install"]:
        arguments = arguments[1:]
    if arguments[:1] != ["run"]:
        return words
    if arguments[1:2] == ["--no-install"]:
        arguments = [arguments[0], *arguments[2:]]
    return [words[0], *arguments]


def recipe_sequence(command: str) -> list[list[str]] | None:
    prefix = re.match(r"^[@+-]*", command.lstrip()).group()
    if "-" in prefix:
        return None
    sequence = shell_sequence(command.lstrip()[len(prefix) :])
    return [bun_run_words(words) for words in sequence] if sequence else None


def command_preserves_failure(command: str) -> bool:
    return recipe_sequence(command) is not None and not OPAQUE_PARAMETER_DEFAULT.search(
        command
    )


def command_executes_tests(command: str) -> bool:
    seq = recipe_sequence(command)
    if seq is None:
        return False
    for words in seq:
        norm = " ".join(unwrap_command_words(words))
        wo_runner = re.sub(r"^\$[({][A-Za-z_][A-Za-z0-9_]*[)}]\s+", "", norm, count=1)
        if (
            INFORMATION_ONLY_ARGUMENT.search(norm)
            or INFORMATION_ONLY_SUBCOMMAND.search(norm)
            or OPAQUE_SHELL_EXPANSION.search(wo_runner)
        ):
            return False
    return True


def command_has_runner(pattern: str, command: str) -> bool:
    seq = recipe_sequence(command)
    return bool(seq) and any(
        re.search(pattern, " ".join(unwrap_command_words(w))) for w in seq
    )


def _is_literal_log(words: list[str]) -> bool:
    return words[0] in {"echo", "printf"} and not any(
        "$" in x or "`" in x for x in words[1:]
    )


def literal_logging(command: str) -> bool:
    seq = recipe_sequence(command)
    return (
        bool(seq)
        and command_preserves_failure(command)
        and all(_is_literal_log(w) for w in seq)
    )


def commands_use_only_runner(commands: list[str], runner: str) -> bool:
    expected = runner.split()
    return bool(commands) and all(
        command_preserves_failure(command)
        and command_executes_tests(command)
        and all(
            words[: len(expected)] == expected for words in recipe_sequence(command)
        )
        for command in commands
    )


class MakeVariableValue(NamedTuple):
    text: str
    immediate: bool


def make_variable_values(repository: Path) -> dict[str, set[str]]:
    definitions: dict[str, list[MakeVariableValue]] = {}
    branches: list[
        tuple[
            dict[str, list[MakeVariableValue]],
            list[dict[str, list[MakeVariableValue]]],
            bool,
        ]
    ] = []

    def resolve(value: str, seen: frozenset[str] = frozenset()) -> set[str]:
        ref = re.search(r"\$\(([^)]+)\)|\$\{([^}]+)\}", value)
        if not ref:
            return {value}
        name = ref[1] or ref[2]
        reps = {ref[0]}
        if name not in seen and name in definitions:
            reps = {
                x
                for r in definitions[name]
                for x in ({r.text} if r.immediate else resolve(r.text, seen | {name}))
            }
        return {
            value[: ref.start()] + r + s
            for r in reps
            for s in resolve(value[ref.end() :], seen)
        }

    define_depth = 0
    content = read_optional_text(repository / "Makefile", repository)
    for _, line in make_logical_lines(content):
        if line.startswith("\t"):
            continue
        stripped = line.split("#", 1)[0].strip()
        definition = re.match(
            r"(?:override\s+)?define\s+([A-Za-z_][A-Za-z0-9_]*)", stripped
        )
        if definition:
            define_depth += 1
            if define_depth == 1:
                definitions[definition[1]] = [
                    MakeVariableValue(f"$({definition[1]})", True)
                ]
            continue
        if define_depth:
            if stripped == "endef":
                define_depth -= 1
            continue
        if re.match(r"(?:ifeq|ifneq|ifdef|ifndef)\b", stripped):
            branches.append((dict(definitions), [], False))
            continue
        if re.match(r"else\b", stripped) and branches:
            initial, alternatives, has_else = branches[-1]
            alternatives.append(definitions)
            branches[-1] = (initial, alternatives, has_else or stripped == "else")
            definitions = dict(initial)
            continue
        if stripped == "endif" and branches:
            initial, alts, has_else = branches.pop()
            alts.extend([definitions] if has_else else [definitions, initial])
            names = set().union(*(b.keys() for b in alts))
            mv_f = lambda n: [MakeVariableValue(f"$({n})", True)]
            definitions = {
                n: list({v for b in alts for v in b.get(n, mv_f(n))}) for n in names
            }
            continue
        bare = re.fullmatch(
            r"(?:export|unexport|undefine)\s+([A-Za-z_][A-Za-z0-9_]*)", stripped
        )
        if bare and (stripped.startswith("undefine") or bare[1] not in definitions):
            definitions[bare[1]] = [MakeVariableValue(f"$({bare[1]})", True)]
        match = re.match(
            r"^(?:(?:override|export)\s+)*([A-Za-z_][A-Za-z0-9_]*)\s*(\?=|\+=|:=|=)\s*(.*?)\s*$",
            line.split("#", 1)[0],
        )
        if match:
            n, op, val = match.groups()
            mv = MakeVariableValue
            if op == "?=":
                definitions.setdefault(n, [mv(val, False), mv(f"$({n})", True)])
            elif op == "+=":
                prevs = definitions.get(n, [mv("", False)])
                definitions[n] = [
                    mv(f"{p.text} {s}".strip(), p.immediate)
                    for p in prevs
                    for s in (resolve(val) if p.immediate else {val})
                ]
            elif op == ":=":
                definitions[n] = [mv(x, True) for x in resolve(val)]
            else:
                definitions[n] = [mv(val, False)]

    return {
        n: {
            x
            for v in vs
            for x in ({v.text} if v.immediate else resolve(v.text, frozenset({n})))
        }
        for n, vs in definitions.items()
    }


def _read_ini(repository: Path, name: str) -> configparser.ConfigParser | None:
    content = read_optional_text(repository / name, repository)
    if not content:
        return None
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(content)
    except configparser.Error:
        return None
    return parser


def pytest_control_only_configuration(
    repository: Path, make_variables: dict[str, set[str]]
) -> bool:
    def _info_only(v: str) -> bool:
        return bool(INFORMATION_ONLY_ARGUMENT.search(normalize_shell_token_joins(v)))

    if any(
        _info_only(v) or OPAQUE_SHELL_EXPANSION.search(v)
        for v in make_variables.get("PYTEST_ADDOPTS", set())
    ):
        return True
    py = read_optional_text(repository / "pyproject.toml", repository)
    if py:
        try:
            ao = (
                tomllib.loads(py)
                .get("tool", {})
                .get("pytest", {})
                .get("ini_options", {})
                .get("addopts")
            )
            vals = ao if isinstance(ao, list) else [ao]
            if any(isinstance(v, str) and _info_only(v) for v in vals):
                return True
        except (tomllib.TOMLDecodeError, AttributeError):
            pass
    for name, sections in (
        ("pytest.ini", ("pytest",)),
        ("setup.cfg", ("tool:pytest", "pytest")),
        ("tox.ini", ("pytest", "tool:pytest")),
    ):
        p = _read_ini(repository, name)
        if p and any(
            p.has_option(s, "addopts") and _info_only(p.get(s, "addopts"))
            for s in sections
        ):
            return True
    return False


def invalid_python_config_authorities(repository: Path) -> set[str]:
    bad = {
        n
        for n in ("pytest.ini", "setup.cfg", "tox.ini")
        if read_optional_text(repository / n, repository)
        and _read_ini(repository, n) is None
    }
    sc = read_optional_text(repository / "setup.py", repository)
    if sc:
        try:
            ast.parse(sc, filename="setup.py")
        except SyntaxError:
            bad.add("setup.py")
    spec = r"pytest(?:\[[0-9A-Za-z_.-]+(?:,[0-9A-Za-z_.-]+)*\])?"
    for path in sorted(repository.glob("requirements*.txt")):
        lines = [
            ln.split("#", 1)[0].strip()
            for ln in read_optional_text(path, repository).splitlines()
        ]
        py_lines = [
            ln
            for ln in lines
            if re.match(
                r"^pytest(?:\[|\s*(?:===|==|~=|!=|<=|>=|<|>|@))", ln, re.IGNORECASE
            )
        ]
        if any(
            not re.fullmatch(
                rf"{spec}(?:==|>=)[0-9A-Za-z][0-9A-Za-z.+-]*", ln, re.IGNORECASE
            )
            for ln in py_lines
        ):
            bad.add(path.name)
    return bad


def pytest_requirement(value: str) -> bool:
    pat = r"^pytest(?:\[[0-9A-Za-z_.-]+(?:,[0-9A-Za-z_.-]+)*\])?(?:\s*(?:===|==|~=|!=|<=|>=|<|>|@)\s*|$)"
    return re.match(pat, value.strip(), re.IGNORECASE) is not None


def requirement_values(v: Any) -> list[str]:
    if isinstance(v, str):
        return [v]
    if isinstance(v, list):
        return [x for x in v if isinstance(x, str)]
    return [str(k) for k in v] if isinstance(v, dict) else []


def pyproject_declares_pytest(pyproject: dict[str, Any]) -> bool:
    c: list[str] = []
    proj = pyproject.get("project")
    if isinstance(proj, dict):
        c += requirement_values(proj.get("dependencies"))
        opt = proj.get("optional-dependencies")
        for reqs in opt.values() if isinstance(opt, dict) else ():
            c += requirement_values(reqs)
    tool = pyproject.get("tool")
    poetry = tool.get("poetry") if isinstance(tool, dict) else None
    if isinstance(poetry, dict):
        for k in ("dependencies", "dev-dependencies"):
            c += requirement_values(poetry.get(k))
        grp = poetry.get("group")
        for g in grp.values() if isinstance(grp, dict) else ():
            if isinstance(g, dict):
                c += requirement_values(g.get("dependencies"))
    return any(pytest_requirement(v) for v in c)


def python_authority_declares_pytest(path: Path, repository: Path) -> bool:
    content = read_optional_text(path, repository)
    if path.name.startswith("requirements") and path.suffix == ".txt":
        return any(
            pytest_requirement(ln.split("#", 1)[0]) for ln in content.splitlines()
        )
    if path.name == "setup.py":
        try:
            tree = ast.parse(content, filename="setup.py")
        except SyntaxError:
            return False

        def _vals(node: ast.AST) -> list[str]:
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return [node.value]
            children = (
                node.elts
                if isinstance(node, (ast.List, ast.Tuple, ast.Set))
                else (node.values if isinstance(node, ast.Dict) else ())
            )
            return [item for ch in children for item in _vals(ch)]

        keys = {"install_requires", "tests_require", "extras_require"}
        return any(
            pytest_requirement(v)
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            for kw in n.keywords
            if kw.arg in keys
            for v in _vals(kw.value)
        )
    p = _read_ini(repository, path.name)
    return bool(
        p
        and any(
            pytest_requirement(v)
            for s in p.sections()
            for opt, val in p.items(s)
            if opt in {"install_requires", "tests_require"}
            or s.startswith("options.extras_require")
            for v in val.splitlines()
        )
    )


def command_matches_python_runner(
    command: str, pattern: re.Pattern[str], variables: dict[str, set[str]]
) -> bool:
    seq = recipe_sequence(command)
    if seq is None or len(seq) != 1:
        return False
    m = pattern.search(" ".join(unwrap_command_words(seq[0])))
    if (
        not m
        or not command_preserves_failure(command)
        or not command_executes_tests(command)
    ):
        return False
    runner = m.group("runner")
    if not runner or not runner.startswith("$"):
        return True
    vals = variables.get(runner[2:-1], set())
    return bool(vals) and all(
        re.fullmatch(r"(?:\S*/)?python(?:\d+(?:\.\d+)*)?", v) for v in vals
    )


def command_contains_python_runner(
    command: str, pattern: re.Pattern[str], variables: dict[str, set[str]]
) -> bool:
    sequence = recipe_sequence(command)
    return sequence is not None and any(
        command_matches_python_runner(shlex.join(words), pattern, variables)
        for words in sequence
    )


def runner_variable_is(
    command: str,
    variable_name: str,
    executable: str,
    variables: dict[str, set[str]],
) -> bool:
    if not re.search(rf"\$\({variable_name}\)|\$\{{{variable_name}\}}", command):
        return True
    values = variables.get(variable_name, set())
    return bool(values) and all(
        re.fullmatch(rf"(?:\S*/)?{re.escape(executable)}", value) for value in values
    )


def python_stage_parser(
    commands: list[str], variables: dict[str, set[str]]
) -> str | None:
    def _has(pat: re.Pattern[str]) -> bool:
        return any(command_contains_python_runner(c, pat, variables) for c in commands)

    has_pytest = _has(PYTEST_COMMAND_PATTERN)
    has_other = _has(UNITTEST_COMMAND_PATTERN) or _has(LEGACY_PYTHON_COMMAND_PATTERN)
    return (
        "pytest" if has_pytest and not has_other else ("generic" if has_other else None)
    )


_RUN_PREP_VARS = frozenset(
    {"$(RUN_PREPARED)", "${RUN_PREPARED}", "$(RUN_STAGE)", "${RUN_STAGE}"}
)
_ENV_ASSIGN_RX = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*")


def _skip_env(words: list[str], i: int = 0, extra: frozenset[str] = frozenset()) -> int:
    while i < len(words) and (_ENV_ASSIGN_RX.fullmatch(words[i]) or words[i] in extra):
        i += 1
    return i


def _parse_run_prepared_prefix(
    words: list[str], start: int = 0
) -> tuple[int, bool, str | None] | None:
    tok, base = words[start], Path(words[start]).name
    if tok in _RUN_PREP_VARS:
        scan, has_stage, is_macro = start + 1, "STAGE" in tok, True
    elif base in {"python", "python3"} or re.fullmatch(r"python3(?:\.\d+)+", base):
        scan = start + 1
        while scan < len(words) and words[scan].startswith("-") and words[scan] != "--":
            scan += 1
        if scan >= len(words) or not words[scan].endswith("run_prepared.py"):
            return None
        scan, has_stage, is_macro = scan + 1, False, False
    else:
        return None
    make_bin: str | None = None
    while scan < len(words) and words[scan].startswith("-") and words[scan] != "--":
        flag = words[scan]
        if flag == "--substages" and scan + 1 < len(words):
            make_bin, scan = words[scan + 1], scan + 2
        elif flag.startswith("--substages="):
            make_bin, scan = flag.split("=", 1)[1], scan + 1
        elif flag in {"--repository", "--stage"} and scan + 1 < len(words):
            has_stage, scan = has_stage or flag == "--stage", scan + 2
        elif flag.startswith("--stage="):
            has_stage, scan = True, scan + 1
        elif flag == "--no-mise" or flag.startswith("--repository="):
            scan += 1
        else:
            return None
    if scan < len(words) and words[scan] == "--":
        return scan + 1, has_stage, make_bin
    return (scan, False, None) if is_macro and not has_stage and not make_bin else None


_ENV_SKIP = frozenset({"env", "-i", "-0"})
_STAGE_ENV_SKIP = _ENV_SKIP | {"$(NO_NETWORK_ENV)", "${NO_NETWORK_ENV}"}


def _substages_call(words: list[str]) -> list[str] | None:
    i = _skip_env(words, 0, _STAGE_ENV_SKIP)
    p = _parse_run_prepared_prefix(words, i) if i < len(words) else None
    if p is None or not p[1] or p[2] not in {"$(MAKE)", "${MAKE}"}:
        return None
    subs = words[p[0] :]
    return subs if subs and not any(s.startswith("-") for s in subs) else None


def _command_uses_run_stage(cmd: str) -> bool:
    for words in recipe_sequence(cmd) or []:
        i = _skip_env(words, 0, _STAGE_ENV_SKIP)
        if i < len(words) and (p := _parse_run_prepared_prefix(words, i)) and p[1]:
            return True
    return False


def unwrap_command_words(words: list[str]) -> list[str]:
    """Strip leading env/run_prepared.py/mise exec wrappers before runner matching."""
    i = 0
    while i < len(words):
        j = _skip_env(words, i, _STAGE_ENV_SKIP)
        if j > i:
            i = j
        elif (parsed := _parse_run_prepared_prefix(words, i)) is not None:
            i = parsed[0]
        elif (
            Path(words[i]).name == "mise"
            and words[i + 1 : i + 2] == ["exec"]
            and "--" in words[i + 2 :]
        ):
            i = words.index("--", i + 2) + 1
        else:
            break
    return words[i:] if i < len(words) else words


def stage_output_parser(commands: list[str], variables: dict[str, set[str]]) -> str:
    families: set[str] = set()
    for command in commands:
        sequence = recipe_sequence(command)
        if not sequence or not command_executes_tests(command):
            return "generic"
        for words in sequence:
            words = unwrap_command_words(words)
            text = shlex.join(words)
            if command_matches_python_runner(text, PYTEST_COMMAND_PATTERN, variables):
                families.add("pytest")
                continue
            if words[0] in {"$(CARGO)", "${CARGO}"} and runner_variable_is(
                text, "CARGO", "cargo", variables
            ):
                words = ["cargo", *words[1:]]
            if words[:1] == ["cargo"] and len(words) > 1 and words[1].startswith("+"):
                words = [words[0], *words[2:]]
            if words[:2] == ["bun", "run"]:
                words = words[2:]
                if words[:1] == ["--no-install"]:
                    words = words[1:]
            if words[:2] == ["go", "test"] and "-json" not in words[2:]:
                families.add("go-test")
                continue
            fam = "generic"
            for pfx, lbl in (
                (["ginkgo"], "ginkgo"),
                (["cargo", "test"], "cargo-test"),
                (["vitest"], "vitest"),
                (["playwright", "test"], "playwright"),
                (["flutter", "test"], "flutter-test"),
                (["dart", "test"], "dart-test"),
                (["patrol", "test"], "patrol"),
            ):
                if words[: len(pfx)] == pfx:
                    fam = lbl
                    break
            families.add(fam)
    return families.pop() if len(families) == 1 else "generic"


def source_contains(repository: Path, suffix: str, patterns: tuple[str, ...]) -> bool:
    ignored = _words(".git .tox .venv node_modules vendor venv")
    for p in repository.rglob(f"*{suffix}"):
        if ignored.intersection(
            p.relative_to(repository).parts
        ) or sensitive_relative_path(p, repository):
            continue
        try:
            if not safe_repository_file(p, repository) or p.stat().st_size > 1_000_000:
                continue
        except OSError:
            continue
        if any(re.search(pat, read_optional_text(p, repository)) for pat in patterns):
            return True
    return False


def _is_not_applicable_int(
    targets: dict[str, list[dict[str, Any]]], cmds: list[str]
) -> bool:
    defs = targets.get("test-int", [])
    if len(defs) != 1:
        return bool(cmds) and all(literal_logging(c) for c in cmds)
    if not (set(defs[0]["prerequisites"]) <= {"|", "test-requirements"}):
        return False
    recipe = defs[0]["recipe"]
    return bool(recipe) and all(literal_logging(c) for c in recipe)


def inspect_frameworks(
    repository: Path,
    languages: list[str],
    package: dict[str, Any] | None,
    make_result: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    entries: list[dict[str, Any]] = []
    findings: list[dict[str, str]] = []
    commands = stage_commands(repository, package)
    make_targets, _, _ = parse_makefile(
        read_optional_text(repository / "Makefile", repository)
    )
    int_na = _is_not_applicable_int(make_targets, commands["test-int"])
    make_variables = make_variable_values(repository)

    if "go" in languages:
        go_mod = read_optional_text(repository / "go.mod", repository)
        go_sum = read_optional_text(repository / "go.sum", repository)
        go_mod_deps = {
            f[1] if f[0] == "require" else f[0]
            for ln in go_mod.splitlines()
            if (s := ln.strip())
            and not s.startswith("//")
            and len(f := s.split()) >= 2
            and (f[0] != "require" or len(f) >= 3)
        }
        go_sum_deps = {
            f[0]
            for ln in go_sum.splitlines()
            if (s := ln.strip()) and not s.startswith("//") and len(f := s.split()) >= 2
        }
        go_cmds = "\n".join(c for st in ("test-unit", "test-int") for c in commands[st])
        has_ginkgo_cmd = _stages_run_canonical(commands, int_na, r"^ginkgo(?:\s|$)")
        has_ginkgo_src = all(
            source_contains(
                repository,
                "_test.go",
                (
                    rf'(?m)^\s*(?:import\s+)?(?:[._A-Za-z][A-Za-z0-9_]*\s+)?"{re.escape(n)}(?:/[^"]*)?"',
                ),
            )
            for n in (GO_GINKGO_MODULE, GO_GOMEGA_MODULE)
        )
        mods = (GO_GINKGO_MODULE, GO_GOMEGA_MODULE)
        detected = [
            n
            for n in mods
            if n in go_mod_deps or n in go_sum_deps or n in go_cmds or has_ginkgo_src
        ]
        pinned = all(n in go_mod_deps and n in go_sum_deps for n in mods)
        status = (
            "canonical"
            if pinned and has_ginkgo_cmd and has_ginkgo_src
            else "waiver_required"
        )
        entries.append(
            framework_entry(
                "go",
                ["ginkgo-v2", "gomega"],
                detected,
                status,
                "ginkgo" if status == "canonical" else "generic",
            )
        )

    python_harness_stages = {
        stage
        for stage, values in commands.items()
        if any(
            command_contains_python_runner(command, pattern, make_variables)
            for command in values
            for pattern in (
                PYTEST_COMMAND_PATTERN,
                UNITTEST_COMMAND_PATTERN,
                LEGACY_PYTHON_COMMAND_PATTERN,
            )
        )
    }
    if "python" in languages or python_harness_stages:
        invalid_configs = invalid_python_config_authorities(repository)
        for name in sorted(invalid_configs):
            _err(findings, "python_config_invalid", f"Invalid {name} config.")
        pyproject_content = read_optional_text(
            repository / "pyproject.toml", repository
        )
        pyproject_valid, pyproject = True, {}
        if pyproject_content:
            try:
                pyproject = tomllib.loads(pyproject_content)
            except tomllib.TOMLDecodeError:
                pyproject_valid = False
                _err(findings, "pyproject_invalid", "Invalid pyproject.toml config.")
        authority_paths = [
            repository / "setup.cfg",
            repository / "setup.py",
            *sorted(repository.glob("requirements*.txt")),
        ]
        has_pytest_declaration = (
            pyproject_valid and pyproject_declares_pytest(pyproject)
        ) or any(
            python_authority_declares_pytest(path, repository)
            for path in authority_paths
            if path.name not in invalid_configs
            and not sensitive_relative_path(path, repository)
        )
        required_py_stages = ("test-unit",) if int_na else ("test-unit", "test-int")
        stage_parsers = {
            stage: python_stage_parser(commands[stage], make_variables)
            for stage in (
                required_py_stages
                if "python" in languages
                else sorted(python_harness_stages)
            )
        }
        pytest_control_only = pytest_control_only_configuration(
            repository, make_variables
        )
        if pytest_control_only:
            stage_parsers = {stage: None for stage in stage_parsers}

        def _py_has(pat: re.Pattern[str], stages: tuple[str, ...]) -> bool:
            return any(
                command_contains_python_runner(c, pat, make_variables)
                for s in stages
                for c in commands[s]
            )

        py_stages = ("test-unit", "test-int", "test-e2e")
        has_pytest_command = "pytest" in stage_parsers.values()
        has_unittest_command = _py_has(UNITTEST_COMMAND_PATTERN, py_stages)
        has_legacy_runner = _py_has(LEGACY_PYTHON_COMMAND_PATTERN, py_stages)
        has_unittest = has_unittest_command or source_contains(
            repository,
            ".py",
            (r"(?m)^\s*(?:from\s+unittest\s+import|import\s+unittest\b)",),
        )
        detected = [
            n
            for n, ok in (
                ("pytest", has_pytest_declaration or has_pytest_command),
                ("unittest", has_unittest),
                ("legacy-python-runner", has_legacy_runner),
            )
            if ok
        ]
        status = (
            "canonical"
            if pyproject_valid
            and not invalid_configs
            and has_pytest_declaration
            and all(p == "pytest" for p in stage_parsers.values())
            and not has_unittest
            and not has_legacy_runner
            else "waiver_required"
        )
        py_parser = (
            "pytest"
            if status == "canonical"
            and any(s in {"test-unit", "test-int"} for s in stage_parsers)
            else "generic"
        )
        py_entry = framework_entry("python", ["pytest"], detected, status, py_parser)
        py_entry["stages"] = sorted(set(stage_parsers) | python_harness_stages)
        if "test-e2e" in python_harness_stages and not pytest_control_only:
            py_entry["e2e_parser"] = stage_output_parser(
                commands["test-e2e"], make_variables
            )
        py_entry["legacy_stages"] = sorted(
            s
            for s, vals in commands.items()
            if any(
                command_contains_python_runner(c, p, make_variables)
                for c in vals
                for p in (UNITTEST_COMMAND_PATTERN, LEGACY_PYTHON_COMMAND_PATTERN)
            )
        )
        entries.append(py_entry)

    if "typescript" in languages:
        scripts_ui = [c for s in ("test-unit", "test-int") for c in commands[s]]
        joined_ui = "\n".join(v for v in scripts_ui if isinstance(v, str))
        deps = package_dependencies(package)
        detected = (
            ["bun-test"]
            if any(
                isinstance(c, str)
                and command_preserves_failure(c)
                and command_executes_tests(c)
                and command_has_runner(r"^bun\s+test(?:\s|$)", c)
                for c in scripts_ui
            )
            else []
        )
        detected += [
            lbl
            for dep, lbl in (
                ("vitest", "vitest"),
                ("jest", "jest"),
                ("node:test", "node-test"),
            )
            if dep in deps or re.search(rf"(?:^|\s){re.escape(dep)}(?:\s|$)", joined_ui)
        ]

        def _vitest_stage(s: str) -> bool:
            if s == "test-int" and int_na:
                return True
            cs = commands[s]
            return (
                bool(cs)
                and any(
                    command_preserves_failure(c)
                    and any(
                        command_executes_tests(shlex.join(w))
                        and command_has_runner(
                            r"^(?:bun\s+run\s+)?vitest(?:\s|$)", shlex.join(w)
                        )
                        for w in recipe_sequence(c) or []
                    )
                    for c in cs
                )
                and all(
                    command_preserves_failure(c)
                    and all(
                        literal_logging(shlex.join(w))
                        or stage_output_parser([shlex.join(w)], make_variables)
                        != "generic"
                        for w in recipe_sequence(c) or []
                    )
                    for c in cs
                )
            )

        bad_py = any(
            isinstance(c, str)
            and any(
                command_contains_python_runner(c, p, make_variables)
                for p in (UNITTEST_COMMAND_PATTERN, LEGACY_PYTHON_COMMAND_PATTERN)
            )
            for c in scripts_ui
        )
        ok = (
            detected == ["vitest"]
            and "vitest" in deps
            and bool(commands["test-unit"])
            and all(_vitest_stage(s) for s in ("test-unit", "test-int"))
            and not bad_py
        )
        st = "canonical" if ok else "waiver_required"
        entries.append(
            framework_entry(
                "typescript",
                ["vitest"],
                sorted(set(detected)),
                st,
                "vitest" if ok else "generic",
            )
        )

    if "rust" in languages:
        pat = (
            r"^\s*[@+]*\s*(?:cargo|\$\(CARGO\)|\$\{CARGO\})(?:\s+\+\S+)?\s+test(?:\s|$)"
        )
        ok = _stages_run_canonical(
            commands,
            int_na,
            pat,
            lambda c: runner_variable_is(c, "CARGO", "cargo", make_variables),
        )
        st, p = ("canonical", "cargo-test") if ok else ("waiver_required", "generic")
        entries.append(
            framework_entry("rust", ["cargo-test"], ["cargo-test"] if ok else [], st, p)
        )

    if "dart" in languages:
        pub = read_optional_text(repository / "pubspec.yaml", repository)
        if re.search(r"(?m)^\s*flutter:\s*$", pub) or "sdk: flutter" in pub:
            det = [
                n
                for n in ("flutter_test", "patrol")
                if re.search(rf"(?m)^\s*{n}:\s*", pub)
            ]
            ok = "flutter_test" in det and _stages_run_canonical(
                commands, int_na, r"^flutter\s+test(?:\s|$)"
            )
            st, p = (
                ("canonical", "flutter-test") if ok else ("waiver_required", "generic")
            )
            ep = (
                "patrol"
                if "patrol" in det
                and commands_use_only_runner(commands["test-e2e"], "patrol test")
                else "generic"
            )
            entry = framework_entry(
                "flutter", ["flutter_test", "patrol-e2e"], det, st, p
            )
            entry.update(
                e2e_parser=ep,
                e2e_parser_support="experimental" if ep == "patrol" else "supported",
            )
            entries.append(entry)
        else:
            ht = bool(re.search(r"(?m)^\s*test:\s*", pub))
            ok = ht and _stages_run_canonical(commands, int_na, r"^dart\s+test(?:\s|$)")
            st = "canonical" if ok else "waiver_required"
            dp = (
                "dart-test"
                if ok
                and all(
                    commands_use_only_runner(commands[s], "dart test")
                    for s in ("test-unit", "test-int")
                )
                else "generic"
            )
            sup = "experimental" if dp == "dart-test" else "supported"
            entries.append(
                framework_entry(
                    "dart",
                    ["package:test"],
                    ["package:test"] if ht else [],
                    st,
                    dp,
                    sup,
                )
            )

    for entry in entries:
        if entry["status"] == "waiver_required":
            layers = ", ".join(
                entry.get("legacy_stages")
                or entry.get("stages", ["test-unit", "test-int"])
            )
            _unv(
                findings,
                "framework_waiver_required",
                f"{entry['language']} AQTEST-009: {layers}.",
            )

    unproven_stages: set[str] = set()
    output_commands = dict(commands)
    if make_result["present"]:
        for stage in commands:
            defs = make_result.get("targets", {}).get(stage, {}).get("definitions", [])
            if (
                make_result.get("global_shell_semantics", True)
                or make_result.get("authority_includes_unresolved", True)
                or len(defs) != 1
                or not defs[0]["recipe_command_count"]
                or defs[0]["execution_unverifiable"]
                or make_result.get("output_unverifiable", True)
                or make_stage_commands(make_targets, stage) is None
            ):
                unproven_stages.add(stage)

    specialized = [entry["unit_int_parser"] for entry in entries]
    unit_int_parser = specialized[0] if len(specialized) == 1 else "generic"
    for entry in entries:
        if unproven_stages & {"test-unit", "test-int"}:
            entry.update(unit_int_parser="generic", parser_support="supported")
        if "test-e2e" in unproven_stages and "e2e_parser" in entry:
            entry.update(e2e_parser="generic", e2e_parser_support="supported")

    stage_parser_defaults = {
        "test": "generic",
        "test-prepare": "generic",
        "test-unit": unit_int_parser,
        "test-int": unit_int_parser,
        "test-e2e": "inspect_e2e_runner",
    }
    for stage in ("test-unit", "test-int"):
        stage_parser_defaults[stage] = stage_output_parser(
            output_commands[stage], make_variables
        )
        if (
            ("python" in languages or python_harness_stages)
            and pytest_control_only
            and stage_parser_defaults[stage] == "pytest"
        ):
            stage_parser_defaults[stage] = "generic"
    for entry in entries:
        if entry["unit_int_parser"] != "generic" and any(
            stage_parser_defaults[stage] != entry["unit_int_parser"]
            for stage in ("test-unit", "test-int")
        ):
            entry.update(unit_int_parser="generic", parser_support="supported")
        if entry.get("e2e_parser", "generic") != "generic":
            entry["e2e_parser"] = stage_output_parser(
                output_commands["test-e2e"], make_variables
            )
            if entry["e2e_parser"] == "generic":
                entry["e2e_parser_support"] = "supported"
        if "e2e_parser" in entry:
            stage_parser_defaults["test-e2e"] = entry["e2e_parser"]
    for stage in unproven_stages:
        stage_parser_defaults[stage] = "generic"
    cfg = repository / ".gaori/tester.yaml"
    gaori = {
        "config_path": str(cfg),
        "config_present": safe_repository_file(cfg, repository),
        "parser_availability": "not_evaluated",
        "stage_parser_defaults": stage_parser_defaults,
    }
    return {"entries": entries, "gaori": gaori}, findings


def read_package(repository: Path) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    path = repository / "package.json"
    res: dict[str, Any] = {
        "path": str(path),
        "present": safe_repository_file(path, repository),
        "valid": False,
    }
    if not res["present"]:
        return None, res
    try:
        value = strict_json_loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as err:
        return None, {**res, "error": type(err).__name__}
    if not isinstance(value, dict):
        return None, {**res, "error": "root_not_object"}
    return value, {**res, "valid": True}


def make_logical_lines(content: str) -> list[tuple[int, str]]:
    lines, out, i = content.splitlines(), [], 0
    while i < len(lines):
        num, ln, rec = i + 1, lines[i], lines[i].startswith("\t")
        while ln.endswith("\\") and i + 1 < len(lines):
            i += 1
            nxt = lines[i]
            ln = (
                ln + "\n" + nxt.removeprefix("\t")
                if rec
                else ln[:-1].rstrip() + " " + nxt.lstrip()
            )
        out.append((num, ln))
        i += 1
    return out


def parse_makefile(
    content: str,
) -> tuple[dict[str, list[dict[str, Any]]], set[str], list[str]]:
    targets: dict[str, list[dict[str, Any]]] = {}
    phony, cond_phony, includes, scoped = set(), set(), [], []
    active: dict[str, Any] | None = None
    cdepth = ddepth = 0
    for number, line in make_logical_lines(content):
        stripped = line.split("#", 1)[0].strip()
        is_def = bool(re.match(r"(?:override\s+)?define\b", stripped))
        if ddepth:
            ddepth += 1 if is_def else (-1 if stripped == "endef" else 0)
            continue
        if is_def:
            ddepth, active = ddepth + 1, None
            continue
        if not stripped or stripped.startswith("#"):
            continue
        if line.startswith("\t"):
            if active is not None:
                active["recipe"].append(line[1:].strip())
                active["execution_unverifiable"] |= cdepth > 0
            continue
        if re.match(r"(?:ifeq|ifneq|ifdef|ifndef)\b", stripped):
            cdepth += 1
            continue
        if re.match(r"(?:else|endif)\b", stripped):
            cdepth = max(0, cdepth - 1) if stripped == "endif" else cdepth
            continue
        active = None
        if re.match(r"^-?include\s+", stripped):
            includes.append(stripped)
        if stripped.startswith(".PHONY:"):
            (cond_phony if cdepth else phony).update(stripped.split(":", 1)[1].split())
            continue
        match = TARGET_PATTERN.match(line)
        if not match:
            continue
        if re.match(
            r"\s*(?:(?:override|export)\s+)*[A-Za-z_.][A-Za-z0-9_.]*\s*[:?+]?=",
            match.group(2),
        ):
            scoped.extend(match.group(1).split())
            continue
        names = [n for n in match.group(1).split() if "%" not in n]
        raw_rest = match.group(2).split("#", 1)[0]
        prereq, _, inline = raw_rest.partition(";")
        active = {
            "line": number,
            "prerequisites": prereq.split(),
            "recipe": [inline.strip()] if inline.strip() else [],
            "execution_unverifiable": cdepth > 0,
        }
        for name in names:
            targets.setdefault(name, []).append(active)
    for name, defs in targets.items():
        defs = [dict(d) for d in defs]
        targets[name] = defs
        is_scoped = any(fnmatch.fnmatchcase(name, p.replace("%", "*")) for p in scoped)
        for d in defs:
            d["phony_unverifiable"] = name in cond_phony - phony
            d["execution_unverifiable"] |= d["phony_unverifiable"] or is_scoped
    return targets, phony, includes


def make_stage_commands(
    targets: dict[str, list[dict[str, Any]]],
    name: str,
    seen: frozenset[str] = frozenset(),
) -> list[str] | None:
    defs = targets.get(name, [])
    if name in seen or len(defs) != 1 or defs[0]["execution_unverifiable"]:
        return None
    definition = defs[0]
    commands: list[str] = []
    for prerequisite in definition["prerequisites"]:
        if prerequisite == "|":
            continue
        inherited = make_stage_commands(targets, prerequisite, seen | {name})
        if inherited is None:
            return None
        commands.extend(inherited)
    return commands + definition["recipe"]


def _parse_recursive_calls(recipe: list[str]) -> tuple[list[str], bool]:
    calls, only_ok = [], True
    for cmd in recipe:
        seq = recipe_sequence(cmd)
        if seq is None:
            return calls, False
        for w in seq:
            if (subs := _substages_call(w)) is not None:
                calls.extend(subs)
                continue
            uw = unwrap_command_words(w)
            args = uw[2:] if uw[1:2] == ["--no-print-directory"] else uw[1:]
            if (
                uw[:1] in (["$(MAKE)"], ["${MAKE}"])
                and len(args) == 1
                and not args[0].startswith("-")
            ):
                calls.append(args[0])
                continue
            if not _is_literal_log(w):
                only_ok = False
    return calls, only_ok


def _prepare_is_mutating(
    commands: list[str],
    targets: dict[str, list[dict[str, Any]]] | None = None,
    _depth: int = 0,
) -> bool:
    for cmd in commands:
        for words in recipe_sequence(cmd) or []:
            w = unwrap_command_words(words)
            if targets and _depth < 1:
                a = w[2:] if w[1:2] == ["--no-print-directory"] else w[1:]
                sub = _substages_call(words)
                if not sub and w[:1] in (["$(MAKE)"], ["${MAKE}"]) and len(a) == 1:
                    sub = a
                nested = [
                    c for s in sub or () for c in make_stage_commands(targets, s) or ()
                ]
                if nested and _prepare_is_mutating(nested, targets, 1):
                    return True
            if w[1:3] == ["-m", "ruff"] and (
                Path(w[0]).name.startswith("python")
                or w[0] in {"$(PYTHON)", "${PYTHON}"}
            ):
                w = w[2:]
            h, arg1, flags = (w[0] if w else ""), w[1:2], set(w)
            is_ruff = h in {"ruff", "$(RUFF)", "${RUFF}"} and arg1 == ["format"]
            is_cargo = h in {"cargo", "$(CARGO)", "${CARGO}"} and arg1 == ["fmt"]
            if (
                (is_ruff and not ({"--check", "--diff"} & flags))
                or (h == "gofmt" and "-w" in flags)
                or (is_cargo and "--check" not in flags)
            ):
                return True
    return False


def _unsafe_release_cmd(w: list[str], uw: list[str]) -> bool:
    if any(re.search(r"^(?:--substages(?:=.*)?)$|\$[({]MAKE[)}]", t) for t in w):
        return True
    wr = _words("exec command env nohup nice time builtin")
    p0 = w[: len(w) - len(uw)]
    cw = ["env", *uw] if uw and uw[0].startswith("-") and "env" in p0 else list(uw)
    while cw and not _ENV_ASSIGN_RX.fullmatch(cw[0]) and Path(cw[0]).name in wr:
        hd, cw = Path(cw[0]).name, cw[1:]
        while cw and cw[0].startswith("-"):
            f, cw = cw[0], cw[1:]
            if f == "--":
                break
            if hd == "env" and f.startswith(("-S", "--split-string")):
                return True
            cw = cw[1:] if f in {"-u", "-a", "-n", "-C"} else cw
        nu = unwrap_command_words(cw)
        p1 = cw[: len(cw) - len(nu)]
        cw = ["env", *nu] if nu and nu[0].startswith("-") and "env" in p1 else nu
    sh = _words("sh bash dash zsh ksh $(SHELL) ${SHELL}")
    cflg = any(re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", t) for t in cw[1:])
    hd = Path(cw[0]).name if cw else ""
    return bool(cw and (hd in {"make", "gmake", "eval"} or (hd in sh and cflg)))


def _release_recipe_valid(d: dict[str, Any], pn: str, leaves: Any = None) -> bool:
    if d["prerequisites"] or d["execution_unverifiable"] or not d["recipe"]:
        return False
    calls, bad = [], re.compile(r"^-|[=$`]")
    for cmd in d["recipe"]:
        if not command_preserves_failure(cmd) or not (seq := recipe_sequence(cmd)):
            return False
        for w in seq:
            if _is_literal_log(w):
                continue
            i = _skip_env(w, 0, _STAGE_ENV_SKIP)
            p = _parse_run_prepared_prefix(w, i) if i < len(w) else None
            if p is not None and p[2] is not None:
                subs = _substages_call(w)
                if not subs or any(bad.search(a) for a in subs):
                    return False
                if not calls and subs[0] != pn:
                    return False
                calls.extend(subs)
                continue
            uw, mks = unwrap_command_words(w), {"$(MAKE)", "${MAKE}"}
            if uw and (uw[0] in mks or Path(uw[0]).name in {"make", "gmake"}):
                args = uw[2:] if uw[1:2] == ["--no-print-directory"] else uw[1:]
                if uw[0] not in mks or len(args) != 1 or bad.search(args[0]):
                    return False
                calls.append(args[0])
            elif not calls or _unsafe_release_cmd(w, uw):
                return False
    if not calls or calls[0] != pn:
        return False
    chk = calls[1:] + [s for c in calls for s in (leaves(c)[0] if leaves else ())]
    return not any(c == "test" or c.startswith("test-") for c in chk)


def _uses_gaori_binary(commands: list[str]) -> bool:
    rx = re.compile(
        r"(?:^|[;&|()]\s*|^\s*[@+-]*\s*)(?:\S*/)?(?:gaori|\$[({]GAORI[)}])(?:\s|$)"
    )
    for cmd in commands:
        seq = recipe_sequence(cmd)
        if seq is None:
            if rx.search(cmd.lstrip()):
                return True
            continue
        for words in seq:
            w = unwrap_command_words(words)
            if w and (Path(w[0]).name == "gaori" or w[0] in {"$(GAORI)", "${GAORI}"}):
                return True
    return False


def inspect_makefile(
    repository: Path, profile: str
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    path = repository / "Makefile"
    result: dict[str, Any] = {
        "path": str(path),
        "present": safe_repository_file(path, repository),
    }
    findings: list[dict[str, str]] = []
    if not result["present"]:
        _err(findings, "makefile_missing", "Root Makefile is missing.")
        return result, findings
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        result["read_error"] = type(error).__name__
        _err(findings, "makefile_unreadable", "Root Makefile is unreadable.")
        return result, findings

    targets, phony, includes = parse_makefile(content)
    declarations = "\n".join(
        line.split("#", 1)[0]
        for _, line in make_logical_lines(content)
        if not line.startswith("\t")
    )
    make_variables = make_variable_values(repository)
    pytest_addopts_bare_export = bool(
        re.search(
            r"(?m)^\s*(?:(?:export|unexport|undefine)\s+)+PYTEST_ADDOPTS\s*$", content
        )
    ) and make_variables.get("PYTEST_ADDOPTS") != {""}
    result.update(
        include_count=len(includes),
        not_parallel=bool(re.search(r"(?m)^\s*\.NOTPARALLEL\s*:", declarations)),
        declared_targets=sorted(targets),
    )
    if not result["not_parallel"]:
        _err(
            findings, "make_notparallel_missing", "Makefile must declare .NOTPARALLEL:."
        )
    special = r"(?:SHELL|\.SHELLFLAGS|MAKE|MAKEFLAGS|MFLAGS|GNUMAKEFLAGS)"
    result["global_shell_semantics"] = bool(
        re.search(r"(?m)^\s*\.(?:ONESHELL|IGNORE)\s*:", content)
        or re.search(r"(?m)^\s*\.RECIPEPREFIX\s*[:?+]?=", content)
        or re.search(r"(?m)^\s*\$\((?:eval|call|foreach|if)\b", declarations)
        or any(re.search(r"[:!]=.*\$\(eval\b", ln) for ln in declarations.splitlines())
        or any(
            re.search(r"\$[({]eval\b", c)
            for n in MAKE_TARGETS
            for c in (make_stage_commands(targets, n) or [])
        )
        or re.search(rf"(?m)^\s*(?:override\s+)?define\s+{special}\b", content)
        or re.search(
            rf"(?m)^\s*(?:(?:export|unexport|undefine)\s+)+{special}\s*$", content
        )
        or pytest_addopts_bare_export
        or re.search(
            rf"(?m)^\s*(?:override\s+)?(?:export\s+)?{special}\s*[:?+]?=", content
        )
    )
    result["authority_includes_unresolved"] = bool(includes)
    result["output_unverifiable"] = any(
        re.search(r"\$[({](?:info|warning|error|shell)\b", ln)
        and (ln.lstrip().startswith("$") or re.search(r"[:!]=", ln))
        for ln in declarations.splitlines()
    )
    if bad := ", ".join(sorted(set(targets) & PROHIBITED_OFFLINE_TARGETS)):
        _err(findings, "prohibited_test_offline_target", f"Retired target: {bad}.")
    if (set(targets) & PROHIBITED_DIST_TARGETS) or re.search(
        r"(?m)\bDIST_DIR\b", declarations
    ):
        _err(findings, "prohibited_legacy_dist_target", "Use release / RELEASE_DIR.")
    for tname, defs in targets.items():
        if any(_uses_gaori_binary(d["recipe"]) for d in defs):
            _err(findings, "gaori_in_makefile_recipe", f"{tname} invokes gaori.")
    if "test-prepare" in targets and _prepare_is_mutating(
        make_stage_commands(targets, "test-prepare") or [], targets
    ):
        _err(findings, "prepare_mutating_command", "test-prepare must be read-only.")
    required_targets = list(MAKE_TARGETS)
    if "release" in targets:
        required_targets.extend(["release", "release-preflight"])
    result["targets"], missing, duplicates = {}, [], []
    for name in required_targets:
        definitions = targets.get(name, [])
        result["targets"][name] = {
            "present": bool(definitions),
            "phony": name in phony,
            "definitions": [
                {
                    "line": d["line"],
                    "prerequisite_count": len(d["prerequisites"]),
                    "recipe_command_count": len(d["recipe"]),
                    "execution_unverifiable": d["execution_unverifiable"],
                }
                for d in definitions
            ],
        }
        if any(d["execution_unverifiable"] for d in definitions):
            _unv(
                findings, "make_target_execution_unverifiable", f"{name} unverifiable."
            )
        if not definitions:
            missing.append(name)
        elif len(definitions) > 1:
            duplicates.append(name)
        if name not in phony and not any(d["phony_unverifiable"] for d in definitions):
            _err(findings, "make_target_not_phony", f"{name} is not declared phony.")
    if missing:
        (_unv if includes else _err)(
            findings, "make_targets_missing", f"Missing: {', '.join(missing)}."
        )
    if duplicates:
        _unv(findings, "make_targets_ambiguous", f"Duplicate: {', '.join(duplicates)}.")

    def _tier_leaves(
        root: str, seen: frozenset[str] = frozenset()
    ) -> tuple[set[str], set[str]]:
        defs = targets.get(root, [])
        if root in seen or root == "test-requirements" or len(defs) != 1:
            return set(), set()
        if defs[0]["execution_unverifiable"]:
            return set(), set()
        d, sub, cmds, nxt = defs[0], {root}, set(), seen | {root}
        for pre in d["prerequisites"]:
            if pre not in {"|", "test-requirements"}:
                st, sc = _tier_leaves(pre, nxt)
                sub, cmds = sub | st, cmds | sc
        for cmd in d["recipe"]:
            if literal_logging(cmd):
                continue
            calls, _ = _parse_recursive_calls([cmd])
            for c in calls:
                if c != "test-requirements":
                    st, sc = _tier_leaves(c, nxt)
                    sub, cmds = sub | st, cmds | sc
            if not calls:
                cmds.add(cmd)
        return sub, cmds

    if not missing and not duplicates:
        if (
            result["global_shell_semantics"]
            or result["authority_includes_unresolved"]
            or targets["test"][0]["execution_unverifiable"]
        ):
            result["aggregate_mode"] = "unverifiable"
            _unv(
                findings,
                "make_authority_unverifiable",
                "Global semantics unverifiable.",
            )
        else:
            agg = targets["test"][0]
            recursive_calls, only_ok = _parse_recursive_calls(agg["recipe"])
            result["aggregate_recursive_calls"] = recursive_calls
            if agg["prerequisites"]:
                result["aggregate_mode"] = "prerequisites"
                _err(findings, "make_aggregate_parallel_unsafe", "test has prereqs.")
            elif only_ok and recursive_calls == list(MAKE_STAGES):
                result["aggregate_mode"] = "recursive_recipe"
            else:
                result["aggregate_mode"] = "unverifiable"
                _unv(findings, "make_aggregate_order_unverifiable", "test order bad.")
        for agg, kids in (
            ("test-e2e", ("test-e2e-system", "test-e2e-ui")),
            ("test-deploy", ("test-deploy-unit", "test-deploy-int", "test-deploy-e2e")),
            (
                "test-release",
                ("test-release-unit", "test-release-int", "test-release-e2e"),
            ),
        ):
            if agg not in targets or len(targets[agg]) != 1:
                continue
            d = targets[agg][0]
            calls, ok = _parse_recursive_calls(d["recipe"])
            rx = r"\b(?:" + "|".join(re.escape(t) for t in kids) + r")\b"
            split = bool(
                ((set(d["prerequisites"]) | set(calls)) & set(kids))
                or re.search(rx, "\n".join(d["recipe"]))
            )
            if split and (
                d["prerequisites"]
                or not ok
                or not calls
                or calls != [t for t in kids if t in calls]
            ):
                _err(findings, "make_aggregate_parallel_unsafe", f"{agg} order/prereq.")
        for rn, pn in (
            ("release", "release-preflight"),
            ("release-patch", "release-patch-preflight"),
        ):
            if rn not in targets:
                continue
            if len(targets[rn]) != 1:
                _err(findings, "release_aggregate_invalid", f"{rn} duplicate.")
            elif not _release_recipe_valid(targets[rn][0], pn, _tier_leaves):
                _err(findings, "release_aggregate_invalid", f"{rn} order/prereq.")

    tnames = [t for t in ("test", "test-deploy", "test-release") if t in targets]
    tmap = {t: _tier_leaves(t) for t in tnames}
    if any(
        ((sa - {a}) & (sb - {b})) | (sa & {b}) | (sb & {a}) | (ca & cb)
        for i, a in enumerate(tnames)
        for b in tnames[i + 1 :]
        for sa, ca, sb, cb in [(*tmap[a], *tmap[b])]
    ):
        _err(findings, "make_tiers_not_disjoint", "Tiers overlap.")

    def reenters_stage(name: str, seen: frozenset[str] = frozenset()) -> bool:
        return name in seen or any(
            p in MAKE_TARGETS or reenters_stage(p, seen | {name})
            for d in targets.get(name, [])
            for p in d["prerequisites"]
        )

    enrolled = [s for s in ("test", *MAKE_STAGES) if s in targets]
    result["stage_timing_enrolled"] = "test" in targets and all(
        len(targets[s]) == 1
        and any(_command_uses_run_stage(c) for c in targets[s][0]["recipe"])
        for s in enrolled
    )
    result["bun_stage_delegation"] = False
    for stage in MAKE_STAGES:
        seen, stack = {stage}, list(make_stage_commands(targets, stage) or [])
        repeated, bun_calls, dir_deleg = reenters_stage(stage), 0, False
        while stack:
            cmd, chdir = stack.pop(0), False
            for words in recipe_sequence(cmd) or []:
                subs = _substages_call(words)
                uw = bun_run_words(unwrap_command_words(words))
                if uw[:1] == ["cd"] and uw[1:] not in (["."], ["--", "."]):
                    chdir = dir_deleg = True
                mk = uw[:1] in (["make"], ["gmake"], ["$(MAKE)"], ["${MAKE}"])
                margs = uw[2:] if uw[1:2] == ["--no-print-directory"] else uw[1:]
                dflg = mk and (
                    chdir
                    or any(
                        w.startswith(("-C", "--directory=")) or w == "--directory"
                        for w in uw[1:]
                    )
                )
                if (subs and set(subs) & set(MAKE_TARGETS)) or (
                    mk and set(uw[1:]) & set(MAKE_TARGETS)
                ):
                    if dflg:
                        dir_deleg = True
                    else:
                        repeated = True
                elif not dflg:
                    hlist = subs or (
                        [margs[0]]
                        if mk and len(margs) == 1 and not margs[0].startswith("-")
                        else []
                    )
                    for h in hlist:
                        if h not in seen:
                            seen.add(h)
                            stack.extend(make_stage_commands(targets, h) or [])
                if (
                    not chdir
                    and uw[:2] in ([r, "run"] for r in ("bun", "$(BUN)", "${BUN}"))
                    and len(uw) >= 3
                    and (uw[2] == "test" or uw[2].startswith("test:"))
                ):
                    repeated |= uw[2] != stage.replace("test-", "test:")
                    bun_calls += 1
        result["bun_stage_delegation"] |= bool(bun_calls)
        if dir_deleg:
            _unv(findings, "make_stage_directory_unverifiable", f"{stage} changes dir.")
        if repeated or bun_calls > 1:
            _err(findings, "make_stage_reentry", f"{stage} reenters a common stage.")
    return result, findings


def inspect_bun(
    repository: Path,
    package: dict[str, Any] | None,
    package_result: dict[str, Any],
    required: bool,
    check_edges: bool = False,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    result = dict(package_result)
    findings: list[dict[str, str]] = []
    if not package_result["present"]:
        if required:
            _err(findings, "package_json_missing", "Missing package.json.")
        return result, findings
    if package is None:
        _err(findings, "package_json_invalid", "package.json is invalid.")
        return result, findings
    scripts = package.get("scripts") if isinstance(package.get("scripts"), dict) else {}

    def _calls_make(val: str) -> bool:
        n = normalize_shell_token_joins(val)
        return bool(
            re.search(
                r"(?:^|[\s;&|()\"'])(?:(?:\S*/)?g?make|\$\(MAKE\)|\$\{MAKE\})(?:\s|[\"']|$)",
                n,
            )
            or MAKE_ALIAS_PATTERN.search(n)
            or OPAQUE_PARAMETER_DEFAULT.search(n)
            or OPAQUE_SHELL_EXPANSION.search(n)
        )

    make_cycles = sorted(
        k
        for k, v in scripts.items()
        if isinstance(v, str)
        and not (k == "test" and v.strip() == "make test")
        and _calls_make(v)
    )
    result["make_cycles"] = make_cycles
    bun_stages = ("test:prepare", "test:unit", "test:int", "test:e2e")

    def _stage_reentry(name: str, seen: frozenset[str] = frozenset()) -> bool:
        val = scripts.get(name)
        if name in seen:
            return True
        return isinstance(val, str) and any(
            w[:2] == ["bun", "run"]
            and len(w) >= 3
            and w[2] in scripts
            and (w[2] in ("test", *bun_stages) or _stage_reentry(w[2], seen | {name}))
            for w in recipe_sequence(val) or []
        )

    if (required or check_edges) and any(_stage_reentry(s) for s in bun_stages):
        _err(findings, "bun_stage_reentry", "Bun stage scripts reenter stages.")
    pm = package.get("packageManager")
    result["bun_version_pinned"] = isinstance(pm, str) and bool(
        PINNED_BUN_PATTERN.fullmatch(pm)
    )
    result["lockfile"] = {
        k: nonempty_repository_file(repository / k, repository)
        for k in ("bun.lock", "bun.lockb")
    }
    lp = ["package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock"]
    legacy_pm = [n for n in lp if safe_repository_file(repository / n, repository)]
    result["legacy_package_manager_files"] = legacy_pm
    if (required or check_edges) and make_cycles:
        _err(findings, "bun_make_cycle", "Bun leaf scripts call Make.")
    if required:
        if not result["bun_version_pinned"]:
            _err(findings, "bun_version_unpinned", "packageManager must pin Bun.")
        if not result["lockfile"]["bun.lock"]:
            _err(findings, "bun_lock_missing", "Tracked bun.lock is missing.")
        if result["lockfile"]["bun.lockb"]:
            _unv(
                findings, "bun_legacy_lock_waiver_required", "bun.lockb waiver needed."
            )
        if legacy_pm:
            _unv(
                findings,
                "typescript_package_manager_waiver_required",
                f"Legacy PM: {', '.join(legacy_pm)}.",
            )
    return result, findings


def _parse_yaml_scalar(raw: str) -> Any:
    v = raw.strip()
    if not v:
        return None
    if v[0] == "[" and v[-1] == "]":
        inner = v[1:-1].strip()
        return (
            [
                _parse_yaml_scalar(p)
                for p in re.split(r",(?=(?:[^\"']*[\"'][^\"']*[\"'])*[^\"']*$)", inner)
            ]
            if inner
            else []
        )
    if len(v) >= 2 and v[0] == v[-1] and v[0] in {"'", '"'}:
        return v[1:-1]
    return int(v) if re.fullmatch(r"-?\d+", v) else v


def _strip_yaml_comment(raw: str) -> str:
    quote = ""
    for idx, ch in enumerate(raw):
        if quote:
            if ch == quote and (idx == 0 or raw[idx - 1] != "\\"):
                quote = ""
        elif ch in {"'", '"'}:
            quote = ch
        elif ch == "#" and (idx == 0 or raw[idx - 1].isspace()):
            return raw[:idx]
    return raw


def parse_gaori_tester_yaml(content: str) -> dict[str, Any]:
    """Stdlib-only parser for the closed .gaori/tester.yaml v2 subset."""
    data: dict[str, Any] = {"version": None, "commands": {}, "redaction_patterns": 0}
    sec = cmd = key = ""
    in_pat = False
    for raw in content.splitlines():
        clean = _strip_yaml_comment(raw).rstrip()
        if not clean.strip():
            continue
        ind, ln = len(clean) - len(clean.lstrip(" ")), clean.strip()
        if ind == 0 and ":" in ln:
            sec, v = (p.strip() for p in ln.split(":", 1))
            cmd = key = ""
            in_pat = False
            if sec == "version":
                data["version"] = _parse_yaml_scalar(v)
        elif sec == "commands" and ind == 2 and ":" in ln:
            cmd, key = ln.split(":", 1)[0].strip(), ""
            data["commands"][cmd] = {}
        elif sec == "commands" and ind >= 4 and cmd:
            entry = data["commands"][cmd]
            if ln.startswith("-") and key == "command":
                entry.setdefault("command", []).append(_parse_yaml_scalar(ln[1:]))
            elif ":" in ln:
                k, v = ln.split(":", 1)
                key = k.strip()
                p = _parse_yaml_scalar(v)
                entry[key] = [] if key == "command" and p is None else p
        elif sec == "redaction":
            if ind == 2 and ln.startswith("patterns:"):
                in_pat = True
            elif in_pat and ind >= 2 and ln.startswith("-"):
                data["redaction_patterns"] += 1
    return data


def inspect_gaori_and_gitignore(
    repository: Path, make_result: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    findings: list[dict[str, str]] = []
    cfg_path = repository / ".gaori/tester.yaml"
    cfg_present = safe_repository_file(cfg_path, repository)
    info: dict[str, Any] = {
        "config_present": cfg_present,
        "version": None,
        "command_ids": [],
    }
    if not cfg_present:
        _err(findings, "gaori_config_missing", ".gaori/tester.yaml v2 is required.")
    else:
        parsed = parse_gaori_tester_yaml(read_optional_text(cfg_path, repository))
        cmds: dict[str, Any] = parsed["commands"]
        info.update(version=parsed["version"], command_ids=sorted(cmds))
        if parsed["version"] != 2:
            _err(findings, "gaori_config_version_invalid", "Must declare version: 2.")
        bad = [
            c for c in sorted(cmds) if c in PROHIBITED_GAORI_IDS or c.startswith("dist")
        ]
        if bad:
            _err(findings, "gaori_prohibited_command_id", f"Bad: {', '.join(bad)}.")
        declared = set(make_result.get("declared_targets", []))
        miss = [c for c in sorted(REQUIRED_GAORI_IDS) if c not in cmds] + [
            c
            for c, t in CONDITIONAL_GAORI_IDS.items()
            if t in declared and c not in cmds
        ]
        if miss:
            _err(findings, "gaori_required_ids_missing", f"Missing: {', '.join(miss)}.")
        timeouts: dict[str, int] = {}
        for cid, entry in cmds.items():
            cmd, tsec = entry.get("command"), entry.get("timeout_sec")
            exp = REQUIRED_GAORI_IDS.get(cid) or CONDITIONAL_GAORI_IDS.get(cid)
            if exp and cmd != ["make", exp]:
                _err(findings, "gaori_make_parity_mismatch", f"{cid} != make {exp}.")
            elif (
                isinstance(cmd, list)
                and len(cmd) == 2
                and cmd[0] == "make"
                and declared
                and cmd[1] not in declared
            ):
                _err(findings, "gaori_make_parity_mismatch", f"{cid}: no {cmd[1]}.")
            if not isinstance(entry.get("parser"), str) or not entry["parser"].strip():
                _err(findings, "gaori_parser_missing", f"{cid} missing parser.")
            if isinstance(tsec, int) and tsec > 0:
                timeouts[cid] = tsec
            else:
                _err(findings, "gaori_timeout_invalid", f"{cid} timeout <= 0.")
        rules = (
            ("base", ("prepare", "unit", "int", "e2e")),
            ("e2e", ("e2e-system", "e2e-ui")),
            ("deploy", ("deploy-unit", "deploy-int", "deploy-e2e")),
            (
                "test-release",
                ("test-release-unit", "test-release-int", "test-release-e2e"),
            ),
        )
        for parent, kids in rules:
            present = [c for c in kids if c in timeouts]
            ok = len(present) == len(kids) if parent == "base" else bool(present)
            if (
                parent in timeouts
                and ok
                and timeouts[parent] < sum(timeouts[c] for c in present)
            ):
                _err(
                    findings,
                    "gaori_timeout_hierarchy_invalid",
                    f"{parent} timeout low.",
                )
        if parsed["redaction_patterns"] < 1:
            _err(findings, "gaori_redaction_missing", "Missing redaction.patterns.")
    gi_rules = [
        ln.strip()
        for ln in read_optional_text(repository / ".gitignore", repository).splitlines()
        if ln.strip() and not ln.lstrip().startswith("#")
    ]

    def _is_ignored(target: str) -> bool:
        ignored = False
        parent = target.rsplit("/", 1)[0] + "/" if "/" in target else ""
        parent_ignored = False
        for rule in gi_rules:
            neg = rule.startswith("!")
            pat = rule[1:] if neg else rule
            norm = pat.lstrip("/")
            if norm in {".gaori/", ".gaori"} and target.startswith(".gaori/"):
                parent_ignored = not neg
                if not neg:
                    ignored = True
            elif (
                fnmatch.fnmatchcase(target, norm)
                or (norm.endswith("/") and target.startswith(norm))
                or (parent and norm == parent)
            ):
                ignored = False if (neg and not parent_ignored) else (not neg)
        return ignored or parent_ignored

    info["gitignore_gaori_ok"] = (
        not _is_ignored(".gaori/tester.yaml")
        and _is_ignored(".gaori/runs/x")
        and _is_ignored(".gaori/stats/x")
    )
    info["gitignore_release_ok"] = _is_ignored("release/x")
    if not info["gitignore_gaori_ok"]:
        _err(findings, "gitignore_gaori_invalid", ".gitignore .gaori rules invalid.")
    if not info["gitignore_release_ok"]:
        _err(findings, "gitignore_release_missing", ".gitignore must ignore /release/.")
    return info, findings


def pyramid_summary(repository: Path) -> dict[str, int]:
    """Purely informational file-count summary across verification layers."""
    counts = {k: 0 for k in _words("unit int e2e deploy release")}
    skip = _words(".git .venv venv node_modules vendor target fixtures testdata")
    exts = tuple(
        _words("_test.py _test.go _test.dart .test.ts .test.tsx .spec.ts .spec.tsx")
    )
    for p in repository.rglob("*"):
        parts, n = set(p.relative_to(repository).parts), p.name
        if (
            parts & skip
            or not p.is_file()
            or not ((n.startswith("test_") and n.endswith(".py")) or n.endswith(exts))
        ):
            continue
        for key, hit in (
            ("deploy", "deploy" in parts or "test-deploy" in n),
            ("release", "release" in parts or "test-release" in n),
            ("e2e", "e2e" in parts),
            ("int", bool(parts & {"int", "integration"})),
            ("unit", "unit" in parts),
        ):
            if hit:
                counts[key] += 1
                break
    return counts


def inspect_testing_document(
    repository: Path, expected_profile: str
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    path = repository / "TESTING.md"
    result: dict[str, Any] = {
        "path": str(path),
        "present": safe_repository_file(path, repository),
        "contract_registered": False,
        "contract_state": "absent_or_invalid",
        "profile": None,
        "sections": {heading: False for heading in TESTING_HEADINGS},
    }
    findings: list[dict[str, str]] = []
    if not result["present"]:
        _err(findings, "testing_document_missing", "Root TESTING.md is missing.")
        return result, findings
    try:
        content = re.sub(r"(?s)<!--.*?-->", "", path.read_text(encoding="utf-8"))
        visible_lines: list[str] = []
        fence = ""
        for line in content.splitlines():
            marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
            if marker:
                mk = marker.group(1)
                if not fence:
                    fence = mk
                elif mk[0] == fence[0] and len(mk) >= len(fence):
                    fence = ""
                continue
            visible_lines.append(
                line if not fence else ("    [code example]" if line.strip() else "")
            )
        content = "\n".join(visible_lines)
        section_content: dict[str, str] = {}
        result["sections"] = {}
        for heading in TESTING_HEADINGS:
            section = re.search(
                rf"(?ims)^ {{0,3}}##[ \t]+{re.escape(heading)}[ \t]*#*[ \t]*\n(.*?)(?=^ {{0,3}}##[ \t]+|\Z)",
                content,
            )
            body = section.group(1) if section else ""
            section_content[heading] = body
            result["sections"][heading] = bool(body.strip())
        contract_lines = [
            re.sub(r"[`*_]", "", ln) for ln in section_content["Contract"].splitlines()
        ]
        decl_rx = lambda k: {
            m.group(1)
            for ln in contract_lines
            if (
                m := re.fullmatch(
                    rf" {{0,3}}(?:[-+*][ \t]+)?{k}:[ \t]*(\S+)\s*", ln, re.IGNORECASE
                )
            )
        }
        contract_values = decl_rx("Contract")
        if contract_values == {CONTRACT_MARKER}:
            result.update(contract_registered=True, contract_state="v2")
        elif contract_values == {LEGACY_CONTRACT_MARKER}:
            result["contract_state"] = "legacy_v1_migration_required"
        profile_values = {v.lower() for v in decl_rx("Profile")}
        if len(profile_values) == 1:
            dec = next(iter(profile_values))
            if dec in {"make", "polyglot-make", "typescript-bun"}:
                result["profile"] = dec
    except (OSError, UnicodeError):
        _err(findings, "testing_document_unreadable", "Root TESTING.md is unreadable.")
        return result, findings
    if result["contract_state"] == "legacy_v1_migration_required":
        _err(findings, "contract_v1_upgrade_required", f"Upgrade to {CONTRACT_MARKER}.")
    elif not result["contract_registered"]:
        _err(findings, "testing_contract_unregistered", f"Missing {CONTRACT_MARKER}.")
    if result["profile"] == "typescript-bun":
        _err(findings, "retired_profile_migration_required", "Profile retired in v2.")
    elif result["profile"] is None:
        _err(findings, "testing_profile_missing", "Missing supported Profile.")
    elif result["profile"] != expected_profile:
        _err(
            findings,
            "testing_profile_mismatch",
            f"{result['profile']} != {expected_profile}.",
        )
    miss_sec = [h for h, ok in result["sections"].items() if not ok]
    if miss_sec:
        _err(findings, "testing_sections_missing", f"Missing: {', '.join(miss_sec)}.")
    return result, findings


def inspect_repository(repository: Path) -> dict[str, Any]:
    package, package_result = read_package(repository)
    root_languages = detect_languages(repository, package)
    workspaces = product_workspaces(repository)
    languages = sorted(
        set(root_languages).union(
            *(set(row["languages"]) for row in workspaces["modules"])
        )
    )
    profile = selected_profile(languages)
    declared_document, _ = inspect_testing_document(repository, profile)
    declared_profile = declared_document["profile"]
    make_result, make_findings = inspect_makefile(repository, profile)
    if declared_profile == "make" or (
        declared_profile == "polyglot-make" and len(languages) > 1
    ):
        profile = declared_profile
    bun_result, bun_findings = inspect_bun(
        repository,
        package,
        package_result,
        required="typescript" in root_languages,
        check_edges=make_result.get("bun_stage_delegation", False),
    )
    framework_result, framework_findings = inspect_frameworks(
        repository, root_languages, package, make_result
    )
    for m in workspaces["modules"]:
        _unv(framework_findings, "workspace_handlers_unverified", f"Check {m['path']}.")
    if (
        not languages
        or workspaces["unsupported_languages"]
        or workspaces["unverified_paths"]
    ):
        _unv(
            framework_findings, "product_discovery_unverified", "Discovery incomplete."
        )
    gaori_v2, gaori_findings = inspect_gaori_and_gitignore(repository, make_result)
    document_result, document_findings = inspect_testing_document(repository, profile)
    findings = [
        *make_findings,
        *bun_findings,
        *framework_findings,
        *gaori_findings,
        *document_findings,
    ]
    if unsafe := unsafe_root_authorities(repository):
        _err(findings, "root_authority_symlinked", f"Symlinked: {', '.join(unsafe)}")
    sevs = {i["severity"] for i in findings}
    status = (
        "nonconforming"
        if "error" in sevs
        else ("unverifiable" if "unverifiable" in sevs else "conforming")
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "repository": str(repository),
        "detected_languages": languages,
        "product_workspaces": workspaces,
        "selected_profile": profile,
        "contract_state": document_result["contract_state"],
        "structural_status": status,
        "make": make_result,
        "bun": bun_result,
        "frameworks": framework_result,
        "gaori_config": gaori_v2,
        "pyramid_summary": pyramid_summary(repository),
        "testing_document": document_result,
        "findings": findings,
        "semantic_scope": "not_evaluated",
        "waiver_equivalence": "not_evaluated",
    }


def main(arguments: list[str] | None = None) -> int:
    try:
        parser = JsonArgumentParser(description=__doc__)
        parser.add_argument("--repository", required=True)
        raw = sys.argv[1:] if arguments is None else arguments
        req = Path(parser.parse_args(raw).repository).expanduser()
        if lexical_path_symlinked(req):
            raise InspectionError(
                "repository_symlinked", "repository and ancestors must not be symlinks"
            )
        if not req.is_dir():
            raise InspectionError(
                "repository_not_found", "repository must be an existing directory"
            )
        payload = inspect_repository(req.resolve())
    except InspectionError as err:
        err_doc = {
            "schema_version": ERROR_SCHEMA_VERSION,
            "error": {"code": err.code, "message": str(err)},
        }
        print(json.dumps(err_doc, sort_keys=True))
        return 2
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
