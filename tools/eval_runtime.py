"""Provision the existing eval lock locally and smoke-test its Python bridge."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "verify", "repair-lock"))
    parser.add_argument("--node", required=True)
    parser.add_argument("--npm-cli", default="")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    runtime = root / "build" / "eval-runtime"
    for path in (root / "build", runtime):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            parser.error(f"linked runtime directory refused: {path}")
    node = Path(args.node)
    if not node.is_absolute() or not node.is_file():
        parser.error("--node must be an existing absolute executable path")
    version = subprocess.check_output([str(node), "--version"], text=True).strip()
    if tuple(map(int, version.lstrip("v").split("."))) < (22, 22, 0):
        parser.error(f"Node >=22.22.0 required; found {version}")
    runtime.mkdir(parents=True, exist_ok=True)
    assets = root / "bobp" / "tools" / "persona_eval_assets"
    expected = json.loads((assets / "package.json").read_text())["devDependencies"]["promptfoo"]
    env = os.environ.copy()
    env.update(PROMPTFOO_DISABLE_TELEMETRY="1", PROMPTFOO_DISABLE_UPDATE="1",
               PROMPTFOO_CONFIG_DIR=str(runtime / "config"), PROMPTFOO_PYTHON=sys.executable,
               npm_config_cache=str(runtime / "npm-cache"), npm_config_update_notifier="false")
    if args.action in ("install", "repair-lock"):
        npm = Path(args.npm_cli)
        if not npm.is_absolute() or not npm.is_file():
            parser.error("--npm-cli must name the installed npm-cli.js by absolute path")
        if args.action == "repair-lock":
            subprocess.run([str(node), str(npm), "install", "--package-lock-only",
                            "--ignore-scripts", "--no-audit", "--no-fund"],
                           cwd=assets, env=env, check=True, timeout=900)
            print("Lock reconciliation complete; review packaged lock diff before npm ci.")
            return
        for name in ("package.json", "package-lock.json"):
            target = runtime / name
            if target.is_symlink():
                parser.error(f"linked manifest refused: {target}")
            shutil.copyfile(assets / name, target)
        subprocess.run([str(node), str(npm), "ci", "--no-audit", "--no-fund"],
                       cwd=runtime, env=env, check=True, timeout=900)
    package = runtime / "node_modules" / "promptfoo"
    manifest = json.loads((package / "package.json").read_text())
    if manifest["version"] != expected:
        parser.error(f"Promptfoo version mismatch: expected {expected}")
    cli = package / manifest["bin"]["promptfoo"]
    for flag in ("--version", "--help"):
        subprocess.run([str(node), str(cli), flag], cwd=runtime, env=env, check=True, timeout=60)
    if args.action == "verify":
        # Fixed smoke fixture only: no agent source, shell tools, model or API key.
        probe = Path(tempfile.mkdtemp(prefix="bridge-probe-", dir=runtime))
        (probe / "provider.py").write_text('def call_api(prompt, options, context):\n    return {"output": "bridge-ok"}\n', encoding="utf-8")
        config = {"prompts": ["offline"], "providers": ["file://" + (probe / "provider.py").as_posix()],
                  "tests": [{"assert": [{"type": "python", "value": "output == 'bridge-ok'"}]}]}
        (probe / "config.json").write_text(json.dumps(config), encoding="utf-8")
        subprocess.run([str(node), str(cli), "eval", "--config", str(probe / "config.json"),
                        "--no-cache", "--output", str(probe / "report.json")],
                       cwd=runtime, env=env, check=True, timeout=120)
    print(f"Promptfoo {expected}; BOBP_PROMPTFOO={runtime / 'node_modules' / '.bin' / ('promptfoo.cmd' if os.name == 'nt' else 'promptfoo')}")


if __name__ == "__main__":
    main()
