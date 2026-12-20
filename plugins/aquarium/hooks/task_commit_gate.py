"""Deny direct roadmap-repository commits that bypass task-commit."""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

GATE_ASSIGNMENT = "AQUARIUM_COMMIT_GATE=task-commit-v1"
GATE_NAME, GATE_VALUE = GATE_ASSIGNMENT.split("=", 1)
LIFECYCLE_PATTERN = re.compile(
    r"\b(?:In[ \t]+Progress|In[ \t]+Review|Completed|Blocked|Deferred)\b"
)
SEPARATOR_CHARS = frozenset(";&|\n")
SUBSHELL_PAREN_CHARS = frozenset("()")
MAX_SHELL_DEPTH = 16
SHELL_INTERPRETERS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
REDIRECTION_PREFIX_OPERATORS = (
    "<<<",
    "<<-",
    "<<",
    "&>>",
    "&>",
    ">>",
    "<>",
    ">&",
    "<&",
    ">|",
    ">",
    "<",
)
ASSIGNMENT_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$", re.DOTALL)
OPTIONS_WITH_VALUES = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
COMMIT_VALUE_LONG_OPTIONS = frozenset(
    {
        "--message",
        "--file",
        "--reedit-message",
        "--reuse-message",
        "--template",
        "--fixup",
        "--squash",
        "--date",
        "--cleanup",
        "--trailer",
    }
)
COMMIT_VALUE_SHORT_OPTIONS = frozenset({"m", "F", "c", "C", "t"})
COMMIT_ATTACHED_ONLY_SHORT_OPTIONS = frozenset({"u", "S"})
COMMIT_FORBIDDEN_LONG_OPTIONS = frozenset(
    {
        "--no-verify",
        "--all",
        "--include",
        "--only",
        "--interactive",
        "--patch",
        "--author",
        "--pathspec-from-file",
    }
)
COMMIT_FORBIDDEN_SHORT_OPTIONS = frozenset({"n", "a", "i", "o", "p"})
SHELL_FLAG_LONG_WITH_VALUES = frozenset({"--rcfile", "--init-file"})
REPOSITORY_IDENTITY_SCOPES = frozenset({"local", "worktree"})
REPOSITORY_IDENTITY_KEYS = ("user.name", "user.email")
MISSING_GATE_REASON = (
    "This roadmap repository requires commits through $aquarium:task-commit. "
    "Resume the active Aquarium handler or invoke that skill before committing."
)
MISSING_IDENTITY_REASON = (
    "This roadmap repository requires $aquarium:task-commit with non-empty "
    "user.name and user.email from Git local or worktree configuration. "
    "Configure the repository identity, then resume the active Aquarium handler "
    "or invoke that skill before committing."
)
SUBSHELL_WRAPPED_REASON = (
    "This roadmap repository denies git commit invocations wrapped inside "
    "subshell (-c) or eval commands even when AQUARIUM_COMMIT_GATE is set. "
    "Run the direct gated command from $aquarium:task-commit instead."
)
DEPTH_EXCEEDED_REASON = (
    "Command exceeds maximum shell nesting depth (16) with git and commit "
    "tokens present; failing closed."
)
FORBIDDEN_COMMIT_FLAGS_REASON = (
    "This roadmap repository denies git commit invocations using partial, "
    "hook-bypassing, author-overriding, or pathspec flags "
    "(-n/--no-verify, -a/--all, -i/--include, -o/--only, --interactive, "
    "-p/--patch, --author, --pathspec-from-file, or positional pathspecs). "
    "Stage only authorized paths and commit through $aquarium:task-commit."
)


def heredoc_specs(
    line: str, initial_quote: str | None
) -> tuple[list[tuple[str, bool, bool]], str | None]:
    specs: list[tuple[str, bool, bool]] = []
    index = 0
    quote = initial_quote
    while index < len(line):
        char = line[index]
        if quote is not None:
            if char == "\\" and quote == '"' and index + 1 < len(line):
                index += 2
                continue
            if char == quote:
                quote = None
            index += 1
            continue
        if char in {"'", '"'}:
            quote = char
            index += 1
            continue
        if char == "\\":
            index += 2
            continue
        if line.startswith("<<<", index):
            index += 3
            continue
        if not line.startswith("<<", index):
            index += 1
            continue

        cursor = index + 2
        strip_tabs = cursor < len(line) and line[cursor] == "-"
        cursor += int(strip_tabs)
        while cursor < len(line) and line[cursor] in " \t":
            cursor += 1
        if cursor >= len(line) or line[cursor] in "\r\n":
            index += 2
            continue

        delimiter_chars: list[str] = []
        delimiter_quote: str | None = None
        ansi_c_quote = False
        delimiter_quoted = False
        while cursor < len(line):
            char = line[cursor]
            if delimiter_quote is not None:
                if char == delimiter_quote:
                    delimiter_quote = None
                    ansi_c_quote = False
                elif char == "\\" and cursor + 1 < len(line):
                    next_char = line[cursor + 1]
                    if ansi_c_quote:
                        ansi_escapes = {
                            "a": "\a",
                            "b": "\b",
                            "e": "\x1b",
                            "f": "\f",
                            "n": "\n",
                            "r": "\r",
                            "t": "\t",
                            "v": "\v",
                            "\\": "\\",
                            "'": "'",
                            '"': '"',
                        }
                        delimiter_chars.append(ansi_escapes.get(next_char, next_char))
                        cursor += 2
                        continue
                    if delimiter_quote == '"' and next_char in {"$", "`", '"', "\\"}:
                        delimiter_chars.append(next_char)
                        cursor += 2
                        continue
                    delimiter_chars.append(char)
                else:
                    delimiter_chars.append(char)
                cursor += 1
                continue
            if char in " \t\r\n;&|<>()":
                break
            if (
                char == "$"
                and cursor + 1 < len(line)
                and line[cursor + 1] in {"'", '"'}
            ):
                delimiter_quoted = True
                delimiter_quote = line[cursor + 1]
                ansi_c_quote = delimiter_quote == "'"
                cursor += 2
                continue
            if char in {"'", '"'}:
                delimiter_quoted = True
                delimiter_quote = char
                cursor += 1
                continue
            if char == "\\" and cursor + 1 < len(line):
                delimiter_quoted = True
                cursor += 1
                delimiter_chars.append(line[cursor])
                cursor += 1
                continue
            delimiter_chars.append(char)
            cursor += 1
        if delimiter_quote is not None:
            index += 2
            continue
        delimiter = "".join(delimiter_chars)
        index = cursor
        if delimiter:
            specs.append((delimiter, strip_tabs, not delimiter_quoted))
    return specs, quote


def without_heredoc_bodies(command: str) -> str:
    output: list[str] = []
    pending: list[tuple[str, bool, bool]] = []
    quote: str | None = None
    for line in command.splitlines(keepends=True):
        if pending:
            delimiter, strip_tabs, _expands = pending[0]
            body_line = line.rstrip("\r\n")
            comparison = body_line.lstrip("\t") if strip_tabs else body_line
            output.append("\n" if line.endswith(("\n", "\r")) else "")
            if comparison == delimiter:
                pending.pop(0)
            continue
        output.append(line)
        specs, quote = heredoc_specs(line, quote)
        pending.extend(specs)
    return "".join(output)


def strip_unquoted_redirections(command: str) -> str:
    """Remove unquoted shell I/O redirections and their target operands."""
    output: list[str] = []
    index = 0
    length = len(command)
    quote: str | None = None
    ansi_c_quote = False
    word_boundaries = frozenset(" \t\r\n;&|()")

    def match_operator(pos: int) -> str | None:
        for op in REDIRECTION_PREFIX_OPERATORS:
            if command.startswith(op, pos):
                return op
        return None

    def skip_word(pos: int) -> int:
        word_quote: str | None = None
        word_ansi = False
        while pos < length:
            ch = command[pos]
            if word_quote is not None:
                if ch == "\\" and (word_quote == '"' or word_ansi) and pos + 1 < length:
                    pos += 2
                    continue
                if ch == word_quote:
                    word_quote = None
                    word_ansi = False
                pos += 1
                continue
            if ch == "$" and pos + 1 < length and command[pos + 1] == "'":
                word_quote = "'"
                word_ansi = True
                pos += 2
                continue
            if ch in {"'", '"'}:
                word_quote = ch
                pos += 1
                continue
            if ch == "\\" and pos + 1 < length:
                pos += 2
                continue
            if ch in " \t\r\n;&|()<>":
                break
            pos += 1
        return pos

    while index < length:
        char = command[index]
        if quote is not None:
            output.append(char)
            if char == "\\" and (quote == '"' or ansi_c_quote) and index + 1 < length:
                output.append(command[index + 1])
                index += 2
                continue
            if char == quote:
                quote = None
                ansi_c_quote = False
            index += 1
            continue
        if char == "#" and (index == 0 or command[index - 1] in word_boundaries):
            newline_pos = command.find("\n", index)
            if newline_pos == -1:
                break
            index = newline_pos
            continue
        if char == "$" and index + 1 < length and command[index + 1] == "'":
            quote = "'"
            ansi_c_quote = True
            output.append("$'")
            index += 2
            continue
        if char in {"'", '"'}:
            quote = char
            output.append(char)
            index += 1
            continue
        if char == "\\" and index + 1 < length:
            output.append(command[index : index + 2])
            index += 2
            continue

        # Check optional numeric fd prefix immediately preceding a redirection operator.
        fd_end = index
        if char.isdigit() and (index == 0 or command[index - 1] in word_boundaries):
            while fd_end < length and command[fd_end].isdigit():
                fd_end += 1
            op = match_operator(fd_end) if fd_end < length else None
            if op is not None and op[0] in "<>":
                cursor = fd_end + len(op)
                while cursor < length and command[cursor] in " \t":
                    cursor += 1
                index = skip_word(cursor)
                output.append(" ")
                continue

        op = match_operator(index)
        if op is not None:
            cursor = index + len(op)
            while cursor < length and command[cursor] in " \t":
                cursor += 1
            index = skip_word(cursor)
            output.append(" ")
            continue

        output.append(char)
        index += 1
    return "".join(output)


def _command_tokens(source: str) -> list[tuple[str, bool]]:
    """Tokenize shell text into (value, is_unquoted_operator) pairs."""
    tokens: list[tuple[str, bool]] = []
    current: list[str] = []
    in_token = False
    index = 0
    length = len(source)

    def flush() -> None:
        nonlocal in_token
        if in_token:
            tokens.append(("".join(current), False))
            current.clear()
            in_token = False

    while index < length:
        char = source[index]
        if char in " \t\r":
            flush()
            index += 1
            continue
        if char == "#" and not in_token:
            newline_pos = source.find("\n", index)
            if newline_pos == -1:
                break
            index = newline_pos
            continue
        if char in SUBSHELL_PAREN_CHARS:
            flush()
            tokens.append((char, True))
            index += 1
            continue
        if char in SEPARATOR_CHARS:
            flush()
            start = index
            while index < length and source[index] in SEPARATOR_CHARS:
                index += 1
            tokens.append((source[start:index], True))
            continue
        if char == "$" and index + 1 < length and source[index + 1] == "'":
            in_token = True
            index += 2
            ansi_escapes = {
                "a": "\a",
                "b": "\b",
                "e": "\x1b",
                "f": "\f",
                "n": "\n",
                "r": "\r",
                "t": "\t",
                "v": "\v",
                "\\": "\\",
                "'": "'",
                '"': '"',
            }
            while index < length:
                inner = source[index]
                if inner == "\\" and index + 1 < length:
                    nxt = source[index + 1]
                    current.append(ansi_escapes.get(nxt, nxt))
                    index += 2
                    continue
                if inner == "'":
                    index += 1
                    break
                current.append(inner)
                index += 1
            else:
                flush()
                return tokens
            continue
        if char == "'":
            in_token = True
            index += 1
            end = source.find("'", index)
            if end == -1:
                current.append(source[index:])
                flush()
                return tokens
            current.append(source[index:end])
            index = end + 1
            continue
        if char == '"':
            in_token = True
            index += 1
            while index < length:
                inner = source[index]
                if inner == "\\" and index + 1 < length:
                    nxt = source[index + 1]
                    if nxt in {'"', "\\", "$", "`"}:
                        current.append(nxt)
                    else:
                        current.append(inner)
                        current.append(nxt)
                    index += 2
                    continue
                if inner == '"':
                    index += 1
                    break
                current.append(inner)
                index += 1
            else:
                flush()
                return tokens
            continue
        if char == "\\":
            in_token = True
            if index + 1 < length:
                current.append(source[index + 1])
                index += 2
            else:
                index += 1
            continue
        in_token = True
        current.append(char)
        index += 1

    flush()
    return tokens


def shell_segments(command: str) -> list[tuple[list[str], str | None]]:
    source = command.replace("\\\r\n", "").replace("\\\n", "")
    source = strip_unquoted_redirections(source)

    segments: list[tuple[list[str], str | None]] = []
    current: list[str] = []
    for token, is_operator in _command_tokens(source):
        if is_operator:
            if token in SUBSHELL_PAREN_CHARS:
                if current:
                    segments.append((current, None))
                    current = []
                segments.append(([], token))
                continue
            if token and all(char in SEPARATOR_CHARS for char in token):
                if current:
                    segments.append((current, token))
                    current = []
                else:
                    segments.append(([], token))
                continue
            current.append(token)
            continue
        current.append(token)
    if current:
        segments.append((current, None))
    return segments


def executable_control_fragments(command: str) -> tuple[str, list[str]]:
    fragments: list[str] = []

    def quote_at(source: str, stop: int) -> str | None:
        quote: str | None = None
        escaped = False
        for char in source[:stop]:
            if escaped:
                escaped = False
            elif char == "\\" and quote != "'":
                escaped = True
            elif char in {"'", '"'}:
                if quote == char:
                    quote = None
                elif quote is None:
                    quote = char
        return quote

    def is_quoted(source: str, stop: int) -> bool:
        return quote_at(source, stop) is not None

    function_pattern = re.compile(
        r"(?ms)(?:\bfunction\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*\(\))?"
        r"|\b([A-Za-z_][A-Za-z0-9_]*)\s*\(\))\s*"
        r"(?:\{(.*?)\}|\((.*?)\))\s*;?"
    )

    def remove_function(match: re.Match[str]) -> str:
        if is_quoted(command, match.start()):
            return match.group(0)
        name = match.group(1) or match.group(2)
        body = next(group for group in match.groups()[2:] if group is not None)
        if re.search(
            rf"(?:^|[;&|()\s]){re.escape(name)}(?:$|[;&|()\s])",
            command[match.end() :],
        ):
            fragments.append(body)
        return " "

    remaining = function_pattern.sub(remove_function, command)

    case_pattern = re.compile(r"(?ms)\bcase\s+(\S+)\s+in\s+(.*?)\s*esac\b")

    def resolve_case(match: re.Match[str]) -> str:
        if is_quoted(remaining, match.start()):
            return match.group(0)
        word = match.group(1).strip("'\"")
        for arm in re.finditer(r"(?ms)([^)]+)\)(.*?)(?:;;|;&|;;&|$)", match.group(2)):
            patterns = [value.strip().strip("'\"") for value in arm.group(1).split("|")]
            if any(fnmatch.fnmatchcase(word, pattern) for pattern in patterns):
                fragments.append(arm.group(2))
                break
        return " "

    remaining = case_pattern.sub(resolve_case, remaining)

    conditional_pattern = re.compile(
        r"(?ms)\bif\s+(true|false)\s*;\s*then\s+(.*?)"
        r"(?:\s*;\s*else\s+(.*?))?\s*;\s*fi\b"
    )

    def resolve_conditional(match: re.Match[str]) -> str:
        if is_quoted(remaining, match.start()):
            return match.group(0)
        branch = match.group(2) if match.group(1) == "true" else match.group(3)
        if branch:
            fragments.append(branch)
        return " "

    remaining = conditional_pattern.sub(resolve_conditional, remaining)

    loop_pattern = re.compile(
        r"(?ms)\b(while|until)\s+(true|false)\s*;\s*do\s+(.*?)\s*;\s*done\b"
    )

    def resolve_loop(match: re.Match[str]) -> str:
        if is_quoted(remaining, match.start()):
            return match.group(0)
        runs = (match.group(1), match.group(2)) in {
            ("while", "true"),
            ("until", "false"),
        }
        if runs:
            fragments.append(match.group(3))
        return " "

    remaining = loop_pattern.sub(resolve_loop, remaining)

    def _scan_balanced_parens(
        source: str,
        start: int,
        *,
        respect_heredocs: bool,
        allow_paren_suffix: bool = False,
    ) -> int | None:
        depth = 1
        quote: str | None = None
        ansi_c_quote = False
        index = start
        length = len(source)
        pending_heredocs: list[tuple[str, bool, bool]] = []
        line_start = start

        while index < length:
            if respect_heredocs and index == line_start and pending_heredocs:
                newline_pos = source.find("\n", index)
                line_end = length if newline_pos == -1 else newline_pos
                body_line = source[index:line_end].rstrip("\r")
                delimiter, strip_tabs, _expands = pending_heredocs[0]
                comparison = body_line.lstrip("\t") if strip_tabs else body_line
                if comparison == delimiter:
                    pending_heredocs.pop(0)
                    if newline_pos == -1:
                        return None
                    index = newline_pos + 1
                    line_start = index
                    continue
                if allow_paren_suffix and comparison.startswith(f"{delimiter})"):
                    pending_heredocs.pop(0)
                    leading_tabs = len(body_line) - len(comparison)
                    index = index + leading_tabs + len(delimiter)
                    continue
                if newline_pos == -1:
                    return None
                index = newline_pos + 1
                line_start = index
                continue

            char = source[index]
            if char == "\n":
                if respect_heredocs:
                    line = source[line_start : index + 1]
                    specs, _ = heredoc_specs(line, quote)
                    pending_heredocs.extend(specs)
                index += 1
                line_start = index
                continue

            if quote is not None:
                if (
                    char == "\\"
                    and (quote == '"' or ansi_c_quote)
                    and index + 1 < length
                ):
                    index += 2
                    continue
                if quote == '"' and source.startswith("$(", index):
                    nested_end = _scan_balanced_parens(
                        source,
                        index + 2,
                        respect_heredocs=respect_heredocs,
                        allow_paren_suffix=allow_paren_suffix,
                    )
                    if nested_end is None:
                        return None
                    index = nested_end + 1
                    continue
                if char == quote:
                    quote = None
                    ansi_c_quote = False
                index += 1
                continue

            if char == "$" and index + 1 < length and source[index + 1] == "'":
                quote = "'"
                ansi_c_quote = True
                index += 2
                continue
            if char in {"'", '"'}:
                quote = char
                index += 1
                continue
            if char == "\\" and index + 1 < length:
                index += 2
                continue
            if char == "(":
                depth += 1
                index += 1
                continue
            if char == ")":
                depth -= 1
                if depth == 0:
                    return index
                index += 1
                continue
            index += 1
        return None

    def _find_substitution_end(
        source: str, start: int, outer_quote: str | None
    ) -> int | None:
        if outer_quote == '"':
            candidates = ((True, False), (True, True), (False, False))
        else:
            candidates = ((False, False), (True, False), (True, True))
        for respect_heredocs, allow_paren_suffix in candidates:
            close_pos = _scan_balanced_parens(
                source,
                start,
                respect_heredocs=respect_heredocs,
                allow_paren_suffix=allow_paren_suffix,
            )
            if close_pos is not None:
                return close_pos
        return None

    def extract_substitutions(source: str) -> str:
        output: list[str] = []
        index = 0
        length = len(source)
        quote: str | None = None
        ansi_c_quote = False
        while index < length:
            char = source[index]
            if quote == "'":
                if ansi_c_quote and char == "\\" and index + 1 < length:
                    output.append(source[index : index + 2])
                    index += 2
                    continue
                output.append(char)
                if char == "'":
                    quote = None
                    ansi_c_quote = False
                index += 1
                continue
            if char == "\\" and index + 1 < length:
                output.append(source[index : index + 2])
                index += 2
                continue
            if char == "`":
                cursor = index + 1
                while cursor < length:
                    if source[cursor] == "\\" and cursor + 1 < length:
                        cursor += 2
                        continue
                    if source[cursor] == "`":
                        break
                    cursor += 1
                if cursor < length:
                    fragment = source[index + 1 : cursor].replace(r"\`", "`")
                    fragments.append(fragment)
                    output.append("substitution")
                    index = cursor + 1
                    continue
                output.append(char)
                index += 1
                continue
            if source.startswith("$(", index):
                close_pos = _find_substitution_end(source, index + 2, quote)
                if close_pos is not None:
                    fragments.append(source[index + 2 : close_pos])
                    output.append("substitution")
                    index = close_pos + 1
                    continue
                output.append(char)
                index += 1
                continue
            if quote is None and (
                source.startswith("<(", index) or source.startswith(">(", index)
            ):
                close_pos = _find_substitution_end(source, index + 2, quote)
                if close_pos is not None:
                    fragments.append(source[index + 2 : close_pos])
                    output.append("substitution")
                    index = close_pos + 1
                    continue
                output.append(char)
                index += 1
                continue
            if (
                char == "$"
                and quote is None
                and index + 1 < length
                and source[index + 1] == "'"
            ):
                quote = "'"
                ansi_c_quote = True
                output.append("$'")
                index += 2
                continue
            if char == '"':
                quote = None if quote == '"' else '"'
            elif char == "'" and quote is None:
                quote = "'"
            output.append(char)
            index += 1
        return "".join(output)

    remaining = extract_substitutions(remaining)
    return remaining, fragments


def heredoc_substitution_fragments(command: str) -> list[str]:
    fragments: list[str] = []
    pending: list[tuple[str, bool, bool, list[str]]] = []
    quote: str | None = None
    for line in command.splitlines(keepends=True):
        if pending:
            delimiter, strip_tabs, expands, body = pending[0]
            body_line = line.rstrip("\r\n")
            comparison = body_line.lstrip("\t") if strip_tabs else body_line
            if comparison == delimiter:
                if expands:
                    _remaining, substitutions = executable_control_fragments(
                        "".join(body)
                    )
                    fragments.extend(substitutions)
                pending.pop(0)
            else:
                body.append(line)
            continue
        specs, quote = heredoc_specs(line, quote)
        pending.extend((*spec, []) for spec in specs)
    return fragments


def _resolve_command_prefix(
    segment: list[str], cwd: Path
) -> tuple[list[str], int, Path, dict[str, str]] | None:
    segment = list(segment)
    index = 0
    split_expansions = 0
    env_iterations = 0
    shell_prefixes = {"!", "(", "{", "do", "else", "if", "then", "until", "while"}
    while index < len(segment) and segment[index] in shell_prefixes:
        index += 1
    assignments: dict[str, str] = {}
    while index < len(segment) and ASSIGNMENT_PATTERN.match(segment[index]):
        name, value = segment[index].split("=", 1)
        assignments[name] = value
        index += 1

    wrappers = {"builtin", "command", "exec", "nohup"}
    while index < len(segment):
        if segment[index] in wrappers:
            index += 1
            continue
        if segment[index] == "time":
            index += 1
            while index < len(segment) and segment[index].startswith("-"):
                index += 1
            continue
        if segment[index] == "env":
            env_iterations += 1
            if env_iterations > MAX_SHELL_DEPTH:
                return None
            index += 1
            while index < len(segment):
                token = segment[index]
                if token == "--":
                    index += 1
                    break
                if ASSIGNMENT_PATTERN.match(token):
                    name, value = token.split("=", 1)
                    assignments[name] = value
                    index += 1
                    continue
                if token in {"-i", "--ignore-environment"}:
                    assignments.clear()
                    index += 1
                    continue
                if token in {"-C", "--chdir"}:
                    if index + 1 >= len(segment):
                        return None
                    candidate = Path(segment[index + 1])
                    cwd = candidate if candidate.is_absolute() else cwd / candidate
                    index += 2
                    continue
                if token.startswith("--chdir="):
                    candidate = Path(token.split("=", 1)[1])
                    cwd = candidate if candidate.is_absolute() else cwd / candidate
                    index += 1
                    continue
                if token.startswith("-C") and len(token) > 2:
                    candidate = Path(token[2:])
                    cwd = candidate if candidate.is_absolute() else cwd / candidate
                    index += 1
                    continue
                if token.startswith("-iC") and len(token) > 3:
                    assignments.clear()
                    candidate = Path(token[3:])
                    cwd = candidate if candidate.is_absolute() else cwd / candidate
                    index += 1
                    continue
                if token in {"-S", "--split-string"}:
                    if index + 1 >= len(segment) or split_expansions >= 16:
                        return None
                    try:
                        replacement = shlex.split(segment[index + 1], posix=True)
                    except ValueError:
                        return None
                    segment[index : index + 2] = replacement
                    split_expansions += 1
                    continue
                if token.startswith("--split-string="):
                    if split_expansions >= 16:
                        return None
                    try:
                        replacement = shlex.split(token.split("=", 1)[1], posix=True)
                    except ValueError:
                        return None
                    segment[index : index + 1] = replacement
                    split_expansions += 1
                    continue
                if token.startswith("-S") and len(token) > 2:
                    if split_expansions >= 16:
                        return None
                    try:
                        replacement = shlex.split(token[2:], posix=True)
                    except ValueError:
                        return None
                    segment[index : index + 1] = replacement
                    split_expansions += 1
                    continue
                if token in {"-u", "--unset"}:
                    if index + 1 >= len(segment):
                        return None
                    assignments.pop(segment[index + 1], None)
                    index += 2
                    continue
                if token.startswith("--unset="):
                    assignments.pop(token.split("=", 1)[1], None)
                    index += 1
                    continue
                if token == "-P":
                    if index + 1 >= len(segment):
                        return None
                    index += 2
                    continue
                if token.startswith("-"):
                    index += 1
                    continue
                break
            continue
        break

    if index >= len(segment):
        return None
    return segment, index, cwd, assignments


def wrapped_shell_command(segment: list[str], cwd: Path) -> tuple[str, Path] | None:
    """Extract inner command string from shell `-c` or `eval` invocations."""
    resolved = _resolve_command_prefix(segment, cwd)
    if resolved is None:
        return None
    tokens, index, effective_cwd, assignments = resolved
    work_tree_value = assignments.get("GIT_WORK_TREE")
    if work_tree_value:
        candidate = Path(work_tree_value)
        effective_cwd = (
            candidate if candidate.is_absolute() else effective_cwd / candidate
        )
    else:
        git_dir_value = assignments.get("GIT_DIR")
        if git_dir_value:
            candidate = Path(git_dir_value)
            git_dir = (
                candidate if candidate.is_absolute() else effective_cwd / candidate
            )
            try:
                resolved_git_dir = git_dir.resolve()
                if resolved_git_dir.name == ".git":
                    effective_cwd = resolved_git_dir.parent
            except OSError:
                pass
    command_name = Path(tokens[index]).name

    if command_name == "eval":
        eval_args = tokens[index + 1 :]
        if eval_args and eval_args[0] == "--":
            eval_args = eval_args[1:]
        if not eval_args:
            return None
        return " ".join(eval_args), effective_cwd

    if command_name not in SHELL_INTERPRETERS:
        return None

    cursor = index + 1
    found_c = False
    while cursor < len(tokens):
        token = tokens[cursor]
        if token == "--":
            cursor += 1
            break
        if token in SHELL_FLAG_LONG_WITH_VALUES:
            cursor += 2
            continue
        if token.startswith("--"):
            cursor += 1
            continue
        if token in {"-o", "+o"}:
            cursor += 2
            continue
        if token.startswith("-") and len(token) > 1:
            if "c" in token[1:]:
                found_c = True
            cursor += 2 if token[-1] == "o" else 1
            continue
        if token.startswith("+") and len(token) > 1:
            cursor += 2 if token[-1] == "o" else 1
            continue
        break

    if not found_c or cursor >= len(tokens):
        return None
    return tokens[cursor], effective_cwd


def commit_args_are_forbidden(args: list[str]) -> bool:
    """Return True when post-`commit` arguments include forbidden flags or pathspecs."""
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--":
            return index + 1 < len(args)
        if token == "-" or not token.startswith("-"):
            return True
        if token.startswith("--"):
            option_name = token.split("=", 1)[0]
            if option_name in COMMIT_FORBIDDEN_LONG_OPTIONS or any(
                forbidden.startswith(option_name)
                for forbidden in COMMIT_FORBIDDEN_LONG_OPTIONS
            ):
                return True
            if option_name in COMMIT_VALUE_LONG_OPTIONS and "=" not in token:
                index += 2
                continue
            index += 1
            continue

        cluster = token[1:]
        consumed_separate_value = False
        for pos, flag in enumerate(cluster):
            if flag in COMMIT_FORBIDDEN_SHORT_OPTIONS:
                return True
            if flag in COMMIT_VALUE_SHORT_OPTIONS:
                if pos == len(cluster) - 1:
                    consumed_separate_value = True
                break
            if flag in COMMIT_ATTACHED_ONLY_SHORT_OPTIONS:
                break
        index += 2 if consumed_separate_value else 1
    return False


def git_commit_invocation(
    segment: list[str], cwd: Path
) -> tuple[Path, bool, list[str]] | None:
    resolved = _resolve_command_prefix(segment, cwd)
    if resolved is None:
        return None
    segment, index, cwd, assignments = resolved
    if Path(segment[index]).name != "git":
        return None
    index += 1

    git_path_base = cwd
    probe_cwd = cwd
    git_dir: Path | None = None
    work_tree_value = assignments.get("GIT_WORK_TREE")
    if work_tree_value:
        candidate = Path(work_tree_value)
        probe_cwd = candidate if candidate.is_absolute() else git_path_base / candidate
    git_dir_value = assignments.get("GIT_DIR")
    if git_dir_value:
        candidate = Path(git_dir_value)
        git_dir = candidate if candidate.is_absolute() else git_path_base / candidate
    while index < len(segment):
        token = segment[index]
        if token == "commit":
            if git_dir is not None:
                try:
                    resolved_git_dir = git_dir.resolve()
                except OSError:
                    return None
                if resolved_git_dir.name == ".git":
                    probe_cwd = resolved_git_dir.parent
            return (
                probe_cwd,
                assignments.get(GATE_NAME) == GATE_VALUE,
                segment[index + 1 :],
            )
        if token == "--":
            return None
        if token == "-C":
            if index + 1 >= len(segment):
                return None
            raw_path = segment[index + 1]
            if any(char in raw_path for char in "$`"):
                index += 2
                continue
            candidate = Path(os.path.expanduser(raw_path))
            git_path_base = (
                candidate if candidate.is_absolute() else git_path_base / candidate
            )
            probe_cwd = git_path_base
            index += 2
            continue
        if token in {"--git-dir", "--work-tree"}:
            if index + 1 >= len(segment):
                return None
            raw_path = segment[index + 1]
            if any(char in raw_path for char in "$`"):
                index += 2
                continue
            candidate = Path(os.path.expanduser(raw_path))
            candidate = (
                candidate if candidate.is_absolute() else git_path_base / candidate
            )
            if token == "--work-tree":
                probe_cwd = candidate
            else:
                git_dir = candidate
            index += 2
            continue
        if token.startswith("--work-tree="):
            candidate = Path(token.split("=", 1)[1])
            probe_cwd = (
                candidate if candidate.is_absolute() else git_path_base / candidate
            )
            index += 1
            continue
        if token.startswith("--git-dir="):
            candidate = Path(token.split("=", 1)[1])
            git_dir = (
                candidate if candidate.is_absolute() else git_path_base / candidate
            )
            index += 1
            continue
        if token in OPTIONS_WITH_VALUES or token.startswith("--namespace="):
            index += 2 if token in OPTIONS_WITH_VALUES else 1
            continue
        if token.startswith("-"):
            index += 1
            continue
        return None
    return None


def git_output(cwd: Path, *args: str) -> bytes | None:
    try:
        result = subprocess.run(
            ["git", "-C", os.fspath(cwd), *args],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def repository_root(cwd: Path) -> Path | None:
    output = git_output(cwd, "rev-parse", "--show-toplevel")
    if output is None:
        return None
    return Path(os.fsdecode(output).strip()).resolve()


def repository_has_commit_identity(root: Path) -> bool:
    for key in REPOSITORY_IDENTITY_KEYS:
        output = git_output(root, "config", "--null", "--show-scope", "--get", key)
        if output is None:
            return False
        fields = output.split(b"\0")
        if len(fields) != 3 or fields[-1] != b"":
            return False
        scope = os.fsdecode(fields[0])
        value = os.fsdecode(fields[1])
        if scope not in REPOSITORY_IDENTITY_SCOPES or not value.strip():
            return False
    return True


def is_roadmap_repository(root: Path) -> bool:
    output = git_output(root, "ls-files", "-z")
    if output is None:
        return False
    for raw_path in output.split(b"\0"):
        if not raw_path:
            continue
        relative = os.fsdecode(raw_path)
        if not any(
            "roadmap" in part.casefold() for part in PurePosixPath(relative).parts
        ):
            continue
        candidate = root / relative
        try:
            if candidate.is_symlink() or not candidate.is_file():
                continue
            candidate.resolve().relative_to(root)
            with candidate.open(encoding="utf-8", errors="ignore") as roadmap_file:
                content = roadmap_file.read(2_000_000)
            if LIFECYCLE_PATTERN.search(content):
                return True
        except (OSError, ValueError):
            continue
    return False


def deny_payload(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def agy_deny_payload(reason: str) -> dict[str, Any]:
    return {
        "decision": "deny",
        "reason": reason,
    }


def is_agy_payload(payload: dict[str, Any]) -> bool:
    return isinstance(payload, dict) and isinstance(payload.get("toolCall"), dict)


def _payload_command_and_cwd(payload: dict[str, Any]) -> tuple[str, Path] | None:
    if not isinstance(payload, dict):
        return None
    if is_agy_payload(payload):
        args = payload["toolCall"].get("args")
        if not isinstance(args, dict):
            return None
        command = args.get("CommandLine")
        if not isinstance(command, str) or not command:
            command = args.get("command")
        if not isinstance(command, str):
            return None
        cwd_value = args.get("Cwd")
        if not isinstance(cwd_value, str) or not cwd_value:
            cwd_value = payload.get("cwd")
    else:
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict):
            return None
        command = tool_input.get("command")
        if not isinstance(command, str):
            return None
        cwd_value = payload.get("cwd")
    cwd = Path(cwd_value) if isinstance(cwd_value, str) and cwd_value else Path.cwd()
    return command, cwd


def _contains_git_and_commit_tokens(command: str) -> bool:
    return (
        re.search(r"\bgit\b", command) is not None
        and re.search(r"\bcommit\b", command) is not None
    )


def _command_denial_reason(
    command: str,
    cwd: Path,
    *,
    depth: int = 0,
    subshell_wrapped: bool = False,
) -> str | None:
    if depth > MAX_SHELL_DEPTH:
        return (
            DEPTH_EXCEEDED_REASON if _contains_git_and_commit_tokens(command) else None
        )

    heredoc_fragments = heredoc_substitution_fragments(command)
    command, fragments = executable_control_fragments(without_heredoc_bodies(command))
    fragments = heredoc_fragments + fragments
    for fragment in fragments:
        reason = _command_denial_reason(
            fragment,
            cwd,
            depth=depth + 1,
            subshell_wrapped=subshell_wrapped,
        )
        if reason is not None:
            return reason

    probe_base = cwd
    previous_separator: str | None = None
    last_status: bool | None = None
    subshell_stack: list[tuple[Path, str | None, bool | None, bool]] = []
    for segment, separator in shell_segments(command):
        if not segment and separator == "(":
            outer_should_execute = all(entry[3] for entry in subshell_stack) and not (
                (previous_separator == "&&" and last_status is False)
                or (previous_separator == "||" and last_status is True)
            )
            subshell_stack.append(
                (probe_base, previous_separator, last_status, outer_should_execute)
            )
            previous_separator = None
            last_status = None
            continue
        if not segment and separator == ")":
            if subshell_stack:
                saved_base, _saved_prev, saved_status, outer_should_execute = (
                    subshell_stack.pop()
                )
                probe_base = saved_base
                previous_separator = None
                if not outer_should_execute:
                    last_status = saved_status
            continue
        if not segment and separator is not None:
            previous_separator = separator
            continue
        in_skipped_subshell = any(not entry[3] for entry in subshell_stack)
        should_execute = not in_skipped_subshell and not (
            (previous_separator == "&&" and last_status is False)
            or (previous_separator == "||" and last_status is True)
        )
        if not should_execute:
            previous_separator = separator
            continue
        if segment and segment[0] == "cd" and len(segment) == 2:
            candidate_text = segment[1]
            if any(char in candidate_text for char in "$`*?[~"):
                last_status = None
                previous_separator = separator
                continue
            candidate = Path(candidate_text)
            destination = (
                candidate if candidate.is_absolute() else probe_base / candidate
            )
            succeeded = destination.is_dir()
            if succeeded:
                probe_base = destination
                last_status = True
            elif subshell_stack or "substitution" in candidate_text:
                last_status = None
            else:
                last_status = False
            previous_separator = separator
            continue
        wrapped = wrapped_shell_command(segment, probe_base)
        if wrapped is not None:
            inner_command, inner_cwd = wrapped
            reason = _command_denial_reason(
                inner_command,
                inner_cwd,
                depth=depth + 1,
                subshell_wrapped=True,
            )
            if reason is not None:
                return reason
            last_status = None
            previous_separator = separator
            continue
        invocation = git_commit_invocation(segment, probe_base)
        if invocation is None:
            if segment and segment[0] in {"true", ":", "echo"}:
                last_status = True
            elif segment and segment[0] == "false":
                last_status = False
            else:
                last_status = None
            previous_separator = separator
            continue
        probe_cwd, gated, commit_args = invocation
        root = repository_root(probe_cwd)
        if root is not None and is_roadmap_repository(root):
            if subshell_wrapped:
                return SUBSHELL_WRAPPED_REASON
            if not gated:
                return MISSING_GATE_REASON
            if commit_args_are_forbidden(commit_args):
                return FORBIDDEN_COMMIT_FLAGS_REASON
            if not repository_has_commit_identity(root):
                return MISSING_IDENTITY_REASON
        last_status = None
        previous_separator = separator
    return None


def denial_reason(payload: dict[str, Any]) -> str | None:
    extracted = _payload_command_and_cwd(payload)
    if extracted is None:
        return None
    command, cwd = extracted
    return _command_denial_reason(command, cwd)


def should_deny(payload: dict[str, Any]) -> bool:
    return denial_reason(payload) is not None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        return 0
    if not isinstance(payload, dict):
        return 0
    reason = denial_reason(payload)
    if reason is not None:
        response = (
            agy_deny_payload(reason)
            if is_agy_payload(payload)
            else deny_payload(reason)
        )
        json.dump(response, sys.stdout, separators=(",", ":"))
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
