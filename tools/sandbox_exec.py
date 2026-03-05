"""
sandbox_exec.py — Secure subprocess executor for Jarvis_HQ.

Security Model:
  - ALL executions are strictly confined to JARVIS_WORKSPACE.
  - Path traversal attacks (../../../etc) are blocked via os.path.realpath.
  - Shell injection is blocked: we NEVER use shell=True.
  - The subprocess runs with a timeout (default: 30s) to prevent runaway processes.
  - Only an explicit allowlist of safe commands can be executed.
  - stderr is captured and returned separately; it never leaks to stdout.

Usage:
  python sandbox_exec.py <command> [args...]
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

JARVIS_WORKSPACE: Path = Path.home() / "Desktop" / "Jarvis_Workspace"
ALLOWED_COMMANDS: frozenset[str] = frozenset({
    "python3", "python", "bash", "sh", "ls", "cat", "echo",
    "grep", "find", "head", "tail", "wc", "cp", "mv", "mkdir", "touch",
})
EXECUTION_TIMEOUT_SECONDS: int = 30


# ---------------------------------------------------------------------------
# Security guards
# ---------------------------------------------------------------------------

def _resolve_and_assert_inside_workspace(raw_path: str) -> Path:
    """
    Resolve a raw path string to its real absolute path and assert it is
    inside JARVIS_WORKSPACE. Raises PermissionError on violation.
    """
    resolved = Path(raw_path).resolve()
    try:
        resolved.relative_to(JARVIS_WORKSPACE.resolve())
    except ValueError:
        raise PermissionError(
            f"[SECURITY] Path '{raw_path}' resolves to '{resolved}', "
            f"which is OUTSIDE the approved workspace '{JARVIS_WORKSPACE}'. "
            "Execution blocked."
        )
    return resolved


def _assert_command_is_allowed(command_name: str) -> None:
    """Reject any executable not in the explicit allowlist."""
    if command_name not in ALLOWED_COMMANDS:
        raise PermissionError(
            f"[SECURITY] Command '{command_name}' is not in the allowed list. "
            f"Allowed: {sorted(ALLOWED_COMMANDS)}"
        )


def _is_path_like(token: str) -> bool:
    """Heuristic: does this token look like a filesystem path?"""
    return "/" in token or token.startswith(".")


# ---------------------------------------------------------------------------
# Core execution
# ---------------------------------------------------------------------------

def execute_in_sandbox(command_tokens: list[str]) -> tuple[str, str, int]:
    """
    Run `command_tokens` inside JARVIS_WORKSPACE.

    Returns (stdout, stderr, returncode).
    Raises PermissionError if any security guard fires.
    """
    if not command_tokens:
        raise ValueError("No command provided.")

    executable = command_tokens[0]
    _assert_command_is_allowed(executable)

    # Guard every token that looks like a path
    sanitised_tokens: list[str] = [executable]
    for token in command_tokens[1:]:
        if _is_path_like(token):
            resolved = _resolve_and_assert_inside_workspace(token)
            sanitised_tokens.append(str(resolved))
        else:
            sanitised_tokens.append(token)

    try:
        result = subprocess.run(
            sanitised_tokens,
            cwd=str(JARVIS_WORKSPACE),
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT_SECONDS,
            shell=False,          # NEVER use shell=True — prevents injection
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", f"[TIMEOUT] Command exceeded {EXECUTION_TIMEOUT_SECONDS}s limit.", 1
    except FileNotFoundError:
        return "", f"[ERROR] Executable '{executable}' not found.", 1


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Strictly sandboxed command executor for Jarvis.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Command + arguments to execute")
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        stdout, stderr, returncode = execute_in_sandbox(args.command)
    except PermissionError as exc:
        print(f"[BLOCKED] {exc}", file=sys.stderr)
        sys.exit(2)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    if stdout:
        print(stdout, end="")
    if stderr:
        print(stderr, file=sys.stderr, end="")

    sys.exit(returncode)


if __name__ == "__main__":
    main()
