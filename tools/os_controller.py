import subprocess
import logging
import re

logger = logging.getLogger("jarvis.tools.os_controller")

# ═══════════════════════════════════════════════════════════
# SECURITY: Blocklists to prevent dangerous command execution
# ═══════════════════════════════════════════════════════════

# Dangerous shell commands that must NEVER be executed via AppleScript
BLOCKED_SHELL_PATTERNS = [
    r"\brm\s+(-[rfRF]+\s+)?",      # rm -rf
    r"\bsudo\b",                     # Any sudo command
    r"\bcurl\b",                     # Network exfiltration
    r"\bwget\b",                     # Network download
    r"\bchmod\b",                    # Permission changes
    r"\bchown\b",                    # Ownership changes
    r"\bmkfs\b",                     # Filesystem format
    r"\bdd\b\s+",                    # Disk destroyer
    r"\bkill\b",                     # Process killing
    r"\bkillall\b",                  # Mass process killing
    r"\bshutdown\b",                 # System shutdown
    r"\breboot\b",                   # System reboot
    r"\beval\b",                     # Eval injection
    r"\bexec\b",                     # Exec injection
    r"\bnc\b\s+",                    # Netcat
    r"\bpython[23]?\b",             # Python execution
    r"\bnode\b\s+",                  # Node execution
    r"\bbash\b",                     # Shell spawning
    r"\bsh\b\s+",                    # Shell spawning
    r"\bzsh\b",                      # Shell spawning
    r"\bopen\s+(-a\s+)?Terminal",   # Terminal spawning via AppleScript (use open_app instead)
    r"\blaunchctl\b",               # Launch daemon manipulation
    r"\bdefaults\s+write\b",        # System defaults manipulation
    r"\bsecurity\b",                 # Keychain manipulation attempt
    r"\bscp\b",                      # Secure copy (exfiltration)
    r"\brsync\b",                    # Remote sync (exfiltration)
    r"\bssh\b",                      # SSH connections
    r">\s*/",                        # Redirect to root filesystem
    r"\|",                           # Pipe chaining
    r"&&",                           # Command chaining
    r";",                            # Command separator
    r"`",                            # Backtick execution
    r"\$\(",                         # Subshell execution
    r"osascript\s+-e",               # Nested osascript
    r"system\s+events",              # Potential for broad System Events manipulation
    r"do\s+shell\s+script"           # Do shell script catchall
]

# Only these app names are allowed (whitelist approach for safety)
ALLOWED_APPS = {
    "safari", "google chrome", "firefox", "arc",
    "calculator", "notes", "textedit", "preview",
    "finder", "system preferences", "system settings",
    "music", "spotify", "messages", "mail",
    "calendar", "reminders", "photos",
    "terminal", "iterm", "iterm2",
    "visual studio code", "code", "xcode",
    "slack", "discord", "zoom", "teams",
    "pages", "numbers", "keynote",
    "activity monitor",
}


def _is_script_safe(script: str) -> tuple[bool, str]:
    """
    Validates an AppleScript against the blocklist.
    Returns (is_safe, reason).
    """
    script_lower = script.lower()

    # Block 'do shell script' entirely — this is the primary attack vector
    if "do shell script" in script_lower:
        return False, "BLOCKED: 'do shell script' commands are not allowed for security reasons. Use open_app() for launching apps."

    # Check against pattern blocklist for any residual risk
    for pattern in BLOCKED_SHELL_PATTERNS:
        if re.search(pattern, script, re.IGNORECASE):
            return False, f"BLOCKED: Script contains dangerous pattern matching '{pattern}'."

    # Check for excessive quotes that could be used for escaping
    if script.count("'") > 4 or script.count('"') > 4:
         return False, "BLOCKED: Script contains too many quotes, possible injection attempt."

    return True, "Script is safe."


def _is_app_name_safe(app_name: str) -> tuple[bool, str]:
    """
    Validates app name against injection and whitelist.
    Returns (is_safe, reason).
    """
    # Check for shell injection characters
    dangerous_chars = [";", "|", "&", "`", "$", "(", ")", "{", "}", "<", ">", "\\", "'", '"', "\n", "\r", "\x00"]
    for char in dangerous_chars:
        if char in app_name:
            return False, f"BLOCKED: App name contains dangerous character '{char}'."

    # Check for path traversal
    if ".." in app_name or "/" in app_name or "~" in app_name:
        return False, "BLOCKED: App name contains path traversal characters."

    # Whitelist check
    if app_name.lower().strip() not in ALLOWED_APPS:
        return False, f"BLOCKED: '{app_name}' is not in the allowed apps list. Allowed: {', '.join(sorted(ALLOWED_APPS))}"

    return True, "App name is safe."


def open_app(app_name: str) -> str:
    """
    Opens an application on macOS by its name.
    Validates against a whitelist and injection patterns.
    """
    is_safe, reason = _is_app_name_safe(app_name)
    if not is_safe:
        logger.warning(f"Security block on open_app: {reason}")
        return f"Failed to open {app_name}. {reason}"

    try:
        result = subprocess.run(["open", "-a", app_name], capture_output=True, text=True, check=True)
        logger.info(f"Opened application: {app_name}")
        return f"Successfully opened {app_name}."
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to open {app_name}: {e.stderr}")
        return f"Failed to open {app_name}. Make sure the app name is correct. Error: {e.stderr}"
    except Exception as e:
        logger.error(f"Error opening application {app_name}: {e}")
        return f"An error occurred while trying to open {app_name}: {e}"


def run_applescript(script: str) -> str:
    """
    Executes validated AppleScript to control macOS.
    All scripts are checked against a security blocklist first.
    """
    is_safe, reason = _is_script_safe(script)
    if not is_safe:
        logger.warning(f"Security block on AppleScript: {reason}")
        return f"Failed to execute AppleScript. {reason}"

    try:
        # Add a timeout to prevent hanging scripts
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, check=True,
            timeout=10
        )
        logger.info("Executed AppleScript successfully.")
        return f"AppleScript executed successfully. Output: {result.stdout.strip()}" if result.stdout.strip() else "AppleScript executed successfully."
    except subprocess.TimeoutExpired:
        logger.error("AppleScript execution timed out (10s limit).")
        return "Failed to execute AppleScript. Error: Script timed out after 10 seconds."
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to execute AppleScript. Error: {e.stderr}")
        return f"Failed to execute AppleScript. Error: {e.stderr}"
    except Exception as e:
        logger.error(f"Error executing AppleScript: {e}")
        return f"An error occurred executing AppleScript: {e}"


def is_app_running(app_name: str) -> str:
    """
    Check if a macOS application is currently running.
    Returns whether the app is running and its status.
    """
    try:
        result = subprocess.run(
            ["pgrep", "-x", app_name],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return f"{app_name} is currently running (PID: {result.stdout.strip()})."
        else:
            return f"{app_name} is not currently running."
    except Exception:
        pass

    # Fallback: use AppleScript to check (more reliable for GUI apps)
    check_script = f'tell application "System Events" to (name of processes) contains "{app_name}"'
    try:
        result = subprocess.run(
            ["osascript", "-e", check_script],
            capture_output=True, text=True, timeout=5
        )
        is_running = result.stdout.strip().lower() == "true"
        if is_running:
            return f"{app_name} is currently running."
        else:
            return f"{app_name} is not currently running."
    except Exception as e:
        return f"Could not check if {app_name} is running: {e}"


def list_running_apps() -> str:
    """
    List all currently running GUI applications on macOS.
    """
    script = 'tell application "System Events" to get name of every process whose background only is false'
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=5
        )
        if result.stdout.strip():
            apps = [a.strip() for a in result.stdout.strip().split(",")]
            return f"Running apps ({len(apps)}): {', '.join(apps)}"
        return "No GUI apps detected."
    except Exception as e:
        return f"Could not list running apps: {e}"


def execute_os_tool(action: str, **kwargs) -> str:
    """
    Dispatcher function for OS tools.
    Supports: open_app, run_applescript, is_app_running, list_running_apps.
    """
    if action == "open_app":
        app_name = kwargs.get("app_name")
        if not app_name:
            return "Error: 'app_name' is missing for action 'open_app'."
        return open_app(app_name)
    elif action == "run_applescript":
        script = kwargs.get("script")
        if not script:
            return "Error: 'script' is missing for action 'run_applescript'."
        return run_applescript(script)
    elif action == "is_app_running":
        app_name = kwargs.get("app_name")
        if not app_name:
            return "Error: 'app_name' is missing for action 'is_app_running'."
        return is_app_running(app_name)
    elif action == "list_running_apps":
        return list_running_apps()
    else:
        return f"Error: Unknown action '{action}'."
