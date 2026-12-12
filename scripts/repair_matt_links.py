"""Repair existing Matt Skill links after a Codex plugin cache upgrade."""
import argparse
import json
from pathlib import Path


def repairs(home, cache):
    manifests = list(cache.glob("*/.claude-plugin/plugin.json"))
    if len(manifests) != 1:
        raise SystemExit("Expected exactly one installed Matt plugin version. Check the cache first.")
    manifest = manifests[0]
    plugin = json.loads(manifest.read_text(encoding="utf-8"))
    root = manifest.parents[1]
    if plugin["name"] != "mattpocock-skills" or plugin["version"] != root.name:
        raise SystemExit("Plugin identity or version does not match its directory.")
    for item in plugin["skills"]:
        target = (root / item).resolve()
        if target.name == "ask-matt" or not target.is_relative_to(root / "skills"):
            continue
        if not (target / "SKILL.md").is_file():
            continue
        for host in (".agents", ".cursor"):
            link = home / host / "skills" / target.name
            if not link.is_symlink() or link.exists():
                continue
            old = (link.parent / link.readlink()).resolve()
            if old.is_relative_to(cache) and old.name == target.name:
                yield link, target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Replace only the listed broken links")
    args = parser.parse_args()
    home = Path.home()
    cache = home / ".codex/plugins/cache/mattpocock/mattpocock-skills"
    for link, target in repairs(home, cache):
        print(f"{link} -> {target}")
        if args.apply:
            temporary = link.with_name(f".{link.name}.repair")
            temporary.symlink_to(target)
            temporary.replace(link)


if __name__ == "__main__":
    main()
