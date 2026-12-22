"""Install a verified Codex profile. Without --apply, only print the plan."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
CODEX = Path(os.environ.get("CODEX_HOME") or HOME / ".codex").expanduser().resolve()
AGENTS = HOME / ".agents"
MARKET = "pstack-for-codex-local"
PLUGIN = "pstack-for-codex@" + MARKET
SOURCE = "https://github.com/Aqua-123/pstack-for-codex.git"
REF = "8d21ce03235e59f4cd3b7f3c5ea1bec11c16c96a"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply", action="store_true")
parser.add_argument("--replace", action="store_true", help="Back up and replace conflicting profile files")
args = parser.parse_args()
os.umask(0o077)
files = {}
for line in (ROOT / "manifest.sha256").read_text().splitlines():
    digest, name = line.split("  ", 1)
    src = ROOT / name
    prefix, area, *parts = Path(name).parts
    if prefix != "profile" or ".." in parts or not src.resolve().is_relative_to(ROOT / "profile"):
        raise SystemExit("Invalid path in manifest")
    data = src.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("Checksum mismatch: " + name)
    dest = {"codex": CODEX, "agents": AGENTS}[area].joinpath(*parts)
    if dest.is_symlink() or not dest.resolve().is_relative_to({"codex": CODEX, "agents": AGENTS}[area].resolve()):
        raise SystemExit(f"Check linked destination: {dest}")
    files[dest] = data

config = CODEX / "config.toml"
base = files.pop(config)
settings = tomllib.loads(config.read_text()) if config.exists() else {}
if not config.exists():
    files[config] = base
market = settings.get("marketplaces", {}).get(MARKET)
if market and market.get("source") != SOURCE:
    raise SystemExit("Marketplace name already in use by another source")
hooks = CODEX / "hooks.json"
desired = json.loads(files[hooks])["hooks"]["SessionStart"]
existing = json.loads(hooks.read_bytes()) if hooks.exists() else {}
groups = existing.setdefault("hooks", {}).setdefault("SessionStart", [])
commands = {h.get("command") for g in groups for h in g.get("hooks", [])}
for group in desired:
    tool = group["hooks"][0]["command"]
    if tool in commands:
        continue
    binary = "rex" if tool.startswith("/bin/sh ") else tool
    if shutil.which(binary):
        groups.append(group)
    else:
        print(f"Skipping unavailable hook: {binary}")
files[hooks] = (json.dumps(existing, indent=2, ensure_ascii=False) + "\n").encode()
changes = {p: d for p,d in files.items() if not p.exists() or p.read_bytes() != d}
conflicts = [p for p in changes if p.exists() and p != hooks]
for p in changes:
    print("Conflict" if p in conflicts else "Install", p)
plugin = CODEX / "plugins/cache" / MARKET / "pstack-for-codex/0.5.0/.codex-plugin/plugin.json"
enabled = settings.get("plugins", {}).get(PLUGIN, {}).get("enabled")
print("Codex hooks and pstack-for-codex", REF)
if not args.apply:
    raise SystemExit("Preview only. Run with --apply to install.")
if conflicts and not args.replace:
    raise SystemExit("Review conflicts. --apply --replace backs up and replaces conflicting files.")
if not shutil.which("codex"):
    raise SystemExit("Install the Codex CLI first.")
backup = None
for p in set(changes) | {config}:
    if p.exists():
        if backup is None:
            backup = Path(tempfile.mkdtemp(prefix="codex-profile-backup-", dir=HOME))
            print("Local backup:", backup)
        target = backup / ("codex" if p.is_relative_to(CODEX) else "agents") / p.relative_to(CODEX if p.is_relative_to(CODEX) else AGENTS)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p,target)
for p,data in changes.items():
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as out:
        out.write(data)
    os.replace(out.name,p)

def codex(*options):
    subprocess.run(["codex", *options], env={**os.environ,"CODEX_HOME":str(CODEX)}, check=True)

if settings.get("features",{}).get("hooks") is not True:
    codex("features","enable","hooks")
if not market:
    codex("plugin","marketplace","add",SOURCE,"--ref",REF)
elif market.get("ref") != REF:
    print("Keeping the existing marketplace revision.")
if not enabled or not plugin.exists():
    codex("plugin","add",PLUGIN)
print("Restart Codex and review hook permissions on this computer.")
