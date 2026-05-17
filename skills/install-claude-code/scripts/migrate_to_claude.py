#!/usr/bin/env python3
"""Migrate Kimi Code provider/model configuration to Claude Code.

Reads ~/.kimi/config.toml, maps providers to Anthropic-compatible endpoints,
and writes ~/.claude/settings.json + ~/.claude.json.

Usage:
  python3 migrate_to_claude.py              # full migration (install + config)
  python3 migrate_to_claude.py --dry-run     # preview config only
  python3 migrate_to_claude.py --no-install  # skip Claude Code installation
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Optional

KIMI_CONFIG = os.path.expanduser("~/.kimi/config.toml")
CLAUDE_SETTINGS = os.path.expanduser("~/.claude/settings.json")
CLAUDE_JSON = os.path.expanduser("~/.claude.json")

# Provider -> Anthropic-compatible base_url mapping
# Keyed by provider *name* (as it appears in Kimi config)
PROVIDER_ANTHROPIC_MAP = {
    "deepseek": "https://api.deepseek.com/anthropic",
    "zhipu": "https://open.bigmodel.cn/api/anthropic",
    "bigmodel": "https://open.bigmodel.cn/api/anthropic",
    "qwen": "https://dashscope.aliyuncs.com/apps/anthropic",
    "dashscope": "https://dashscope.aliyuncs.com/apps/anthropic",
    "anthropic": "https://api.anthropic.com",
}

# Auth mode: "token" means use ANTHROPIC_AUTH_TOKEN (Bearer),
# "key" means use ANTHROPIC_API_KEY (x-api-key).
# Default to "token" for third-party providers.
PROVIDER_AUTH_MODE = {
    "deepseek": "token",
    "zhipu": "token",
    "bigmodel": "token",
    "qwen": "token",
    "dashscope": "token",
    "anthropic": "key",
}


# ---------------------------------------------------------------------------
# TOML parsing (regex-based, no external deps)
# ---------------------------------------------------------------------------

def read_config(path: str) -> str:
    if not os.path.exists(path):
        print(f"Error: {path} not found.", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def get_default_model(content: str) -> Optional[str]:
    m = re.search(r'^default_model\s*=\s*"([^"]+)"', content, re.MULTILINE)
    return m.group(1) if m else None


def parse_toml_section(content: str, section: str) -> dict:
    """Extract key-value pairs from a [section] block."""
    # Find the section header
    escaped = re.escape(section)
    pattern = rf'^\[{escaped}\]\s*$(.*?)(?=^\[|\Z)'
    m = re.search(pattern, content, re.MULTILINE | re.DOTALL)
    if not m:
        return {}
    block = m.group(1)
    result = {}
    for line in block.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kv = re.match(r'^(\w+)\s*=\s*(.+)$', line)
        if kv:
            key = kv.group(1)
            val = kv.group(2).strip().strip('"').strip("'")
            result[key] = val
    return result


def list_sections(content: str, section_type: str) -> list:
    """List all section names of a given type (providers, models)."""
    names = []
    for m in re.finditer(
        rf'^\[{section_type}\.([^\]]+)\]', content, re.MULTILINE
    ):
        names.append(m.group(1).strip('"'))
    return names


def get_providers(content: str) -> dict:
    """Return {provider_name: {type, base_url, api_key}}."""
    result = {}
    for name in list_sections(content, "providers"):
        section = f"providers.{name}"
        data = parse_toml_section(content, section)
        result[name] = {
            "type": data.get("type", ""),
            "base_url": data.get("base_url", ""),
            "api_key": data.get("api_key", ""),
        }
    return result


def get_models(content: str) -> dict:
    """Return {model_name: {provider, model, max_context_size, capabilities}}."""
    result = {}
    for name in list_sections(content, "models"):
        section = f"models.{name}"
        data = parse_toml_section(content, section)
        # Parse capabilities list
        caps = []
        caps_str = data.get("capabilities", "")
        if caps_str:
            caps = [c.strip().strip('"') for c in caps_str.strip("[]").split(",")]
        result[name] = {
            "provider": data.get("provider", ""),
            "model": data.get("model", ""),
            "max_context_size": data.get("max_context_size", ""),
            "capabilities": caps,
        }
    return result


# ---------------------------------------------------------------------------
# Claude Code config generation
# ---------------------------------------------------------------------------

def generate_claude_settings(
    base_url: str,
    api_key: str,
    auth_mode: str,
    default_model: str,
    fast_model: Optional[str] = None,
) -> dict:
    """Generate ~/.claude/settings.json content."""
    env: dict = {
        "ANTHROPIC_BASE_URL": base_url,
    }
    if auth_mode == "token":
        env["ANTHROPIC_AUTH_TOKEN"] = api_key
    else:
        env["ANTHROPIC_API_KEY"] = api_key

    env["ANTHROPIC_MODEL"] = default_model
    env["ANTHROPIC_DEFAULT_OPUS_MODEL"] = default_model
    env["ANTHROPIC_DEFAULT_SONNET_MODEL"] = default_model

    if fast_model:
        env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = fast_model
        env["CLAUDE_CODE_SUBAGENT_MODEL"] = fast_model
    else:
        env["ANTHROPIC_DEFAULT_HAIKU_MODEL"] = default_model
        env["CLAUDE_CODE_SUBAGENT_MODEL"] = default_model

    return {"env": env}


def pick_fast_model(models: dict, default_model_name: str) -> Optional[str]:
    """Try to find a 'flash' / 'fast' / 'haiku' variant from configured models."""
    # Check if there's another model from the same provider with "flash" in name
    default_info = models.get(default_model_name, {})
    provider = default_info.get("provider", "")
    for name, info in models.items():
        if name == default_model_name:
            continue
        if info.get("provider") == provider and (
            "flash" in name.lower()
            or "haiku" in name.lower()
        ):
            return info.get("model", name)
    return None


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------

def check_nodejs() -> bool:
    """Check Node.js >= 18 is available."""
    try:
        result = subprocess.run(
            ["node", "--version"], capture_output=True, text=True, timeout=10
        )
        ver = result.stdout.strip().lstrip("v")
        major = int(ver.split(".")[0])
        if major >= 18:
            print(f"  Node.js {ver} ✓")
            return True
        else:
            print(f"  Node.js {ver} (need >= 18) ✗", file=sys.stderr)
            return False
    except Exception:
        print("  Node.js not found ✗", file=sys.stderr)
        return False


def install_claude_code() -> bool:
    """Install Claude Code globally via npm."""
    print("\nInstalling Claude Code...")
    try:
        result = subprocess.run(
            ["npm", "install", "-g", "@anthropic-ai/claude-code"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            print("  Installed successfully ✓")
            # Verify
            try:
                vr = subprocess.run(
                    ["claude", "--version"], capture_output=True, text=True, timeout=10
                )
                print(f"  Version: {vr.stdout.strip()}")
            except Exception:
                print("  Warning: claude command not found on PATH after install")
            return True
        else:
            # npm might output warnings on stderr even on success
            if "added" in result.stderr.lower() or result.stdout:
                print("  Installed (with warnings) ✓")
                return True
            print(f"  Install failed: {result.stderr}", file=sys.stderr)
            return False
    except FileNotFoundError:
        print("  npm not found. Please install Node.js first.", file=sys.stderr)
        return False
    except Exception as e:
        print(f"  Install error: {e}", file=sys.stderr)
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Migrate Kimi Code config to Claude Code"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview config without writing files or installing",
    )
    parser.add_argument(
        "--no-install",
        action="store_true",
        help="Skip Claude Code installation (config migration only)",
    )
    parser.add_argument(
        "--provider",
        default=None,
        help="Force a specific provider name (instead of auto-detecting)",
    )
    args = parser.parse_args()

    # 1. Install Claude Code
    if not args.dry_run and not args.no_install:
        print("=" * 50)
        print("Step 1: Check environment")
        if not check_nodejs():
            print(
                "\nPlease install Node.js >= 18 first:\n"
                "  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash\n"
                "  nvm install 22",
                file=sys.stderr,
            )
            sys.exit(1)

        if not install_claude_code():
            print("\nInstallation may have partially succeeded. Continuing...")

    # 2. Read Kimi Code config
    print("\n" + "=" * 50)
    print("Step 2: Read Kimi Code config")
    content = read_config(KIMI_CONFIG)
    default_model_name = get_default_model(content)
    providers = get_providers(content)
    models = get_models(content)

    print(f"  Default model: {default_model_name}")
    print(f"  Providers: {list(providers.keys())}")
    print(f"  Models: {list(models.keys())}")

    if not default_model_name:
        print("Error: No default_model found in Kimi config.", file=sys.stderr)
        sys.exit(1)

    # 3. Find the provider for the default model
    print("\n" + "=" * 50)
    print("Step 3: Map provider to Anthropic endpoint")
    model_info = models.get(default_model_name, {})
    provider_name = args.provider or model_info.get("provider", "")

    # Strip managed: prefix if present
    if provider_name.startswith("managed:"):
        provider_name = provider_name.split(":", 1)[1]

    provider_info = providers.get(provider_name, {})
    if not provider_info and not args.provider:
        # Try without quotes
        for pname, pinfo in providers.items():
            if pname.strip('"') == provider_name:
                provider_info = pinfo
                provider_name = pname.strip('"')
                break

    base_url = PROVIDER_ANTHROPIC_MAP.get(provider_name)

    if not base_url:
        print(f"\n  Provider '{provider_name}' not in known mapping table.")
        print(f"  Provider type: {provider_info.get('type', 'unknown')}")
        print(f"  Provider base_url: {provider_info.get('base_url', 'unknown')}")
        print(
            "\n  Known providers: "
            + ", ".join(PROVIDER_ANTHROPIC_MAP.keys())
        )
        print(
            "\n  To use this provider with Claude Code, you need an "
            "Anthropic-compatible API endpoint."
        )
        print(
            "  You can manually set ANTHROPIC_BASE_URL and ANTHROPIC_AUTH_TOKEN "
            "environment variables."
        )
        sys.exit(1)

    print(f"  Provider: {provider_name} → {base_url}")

    api_key = provider_info.get("api_key", "")
    auth_mode = PROVIDER_AUTH_MODE.get(provider_name, "token")

    if not api_key:
        print(f"  Warning: No API key found for provider '{provider_name}'.")
        print(f"  The key might be managed via OAuth. You may need to set it manually.")

    model_id = model_info.get("model", default_model_name)

    # 4. Pick fast model
    fast_model_name = pick_fast_model(models, default_model_name)
    fast_model_id = None
    if fast_model_name:
        fast_info = models.get(fast_model_name, {})
        fast_model_id = fast_info.get("model", fast_model_name)

    print(f"  Default model: {model_id}")
    if fast_model_id:
        print(f"  Fast/fallback model: {fast_model_id}")

    # 5. Generate Claude Code config
    print("\n" + "=" * 50)
    print("Step 4: Generate Claude Code config")
    settings = generate_claude_settings(
        base_url=base_url,
        api_key=api_key,
        auth_mode=auth_mode,
        default_model=model_id,
        fast_model=fast_model_id,
    )

    claude_json_content = {"hasCompletedOnboarding": True}

    print("\n  ~/.claude/settings.json:")
    print(json.dumps(settings, indent=2, ensure_ascii=False))
    print("\n  ~/.claude.json (merged):")
    print(json.dumps(claude_json_content, indent=2, ensure_ascii=False))

    if args.dry_run:
        print("\n[Dry run] No files written. Use without --dry-run to apply.")
        return

    # 6. Write files
    print("\n" + "=" * 50)
    print("Step 5: Write config files")
    os.makedirs(os.path.dirname(CLAUDE_SETTINGS), exist_ok=True)

    # Backup existing settings.json
    if os.path.exists(CLAUDE_SETTINGS):
        backup = CLAUDE_SETTINGS + ".backup"
        shutil.copy2(CLAUDE_SETTINGS, backup)
        print(f"  Backed up existing settings.json → {backup}")

    with open(CLAUDE_SETTINGS, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"  Written: {CLAUDE_SETTINGS}")

    # Merge claude.json
    existing_claude_json = {}
    if os.path.exists(CLAUDE_JSON):
        with open(CLAUDE_JSON, "r", encoding="utf-8") as f:
            try:
                existing_claude_json = json.load(f)
            except json.JSONDecodeError:
                pass
    existing_claude_json["hasCompletedOnboarding"] = True

    with open(CLAUDE_JSON, "w", encoding="utf-8") as f:
        json.dump(existing_claude_json, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"  Written: {CLAUDE_JSON}")

    # 7. Summary
    print("\n" + "=" * 50)
    print("Migration complete!")
    print(f"\n  Run Claude Code: cd /path/to/your-project && claude")
    print(f"  Model: {model_id}")
    print(f"  Endpoint: {base_url}")
    print(f"  Auth mode: {'ANTHROPIC_AUTH_TOKEN' if auth_mode == 'token' else 'ANTHROPIC_API_KEY'}")
    if not api_key:
        print(f"\n  ⚠  Remember to set your API key before running claude:")


if __name__ == "__main__":
    main()
