#!/usr/bin/env python3
"""Structural validator for the virtuoso plugin. Exit 0 = all checks pass.

Beyond the manifest and frontmatter checks, this validator enforces the
portability and single-authority rules the v2 redesign introduced (item 99):

  * absolute user paths and machine-specific paths
  * bundled resources referenced but missing
  * product-, vendor-, and model-specific host terms in shipped content
  * project-specific names, thresholds, and directory assumptions
  * non-portable shell syntax in documented commands
  * contradictory authority claims (more than one "source of truth")
  * duplicated readiness rubrics (there must be exactly one)
  * script/skill status-token mismatches against the published contract
  * retired tools still referenced anywhere
  * unsafe fallback path creation (a helper that creates a directory to answer
    a query)
  * the project-overlay clause, in every shipped skill and agent
  * overlay pairings: every declared policy key and mirror path actually exists
  * agent memory directory names, against both disk and git's index
  * the frontmatter hosts load: every file under agents/ is an agent, and every
    skill's name and description meet the documented host rules

Run from anywhere: paths resolve from __file__.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_rules  # noqa: E402

from tools.governance import (  # noqa: E402
    overlays as overlays_mod, policy as policy_mod, result as result_mod,
)
from tools.governance.timing import EFFORT_LEVELS  # noqa: E402

fails: list[str] = []
oks: list[str] = []

#: The per-host plugin manifests this plugin ships. Each is an install surface,
#: and every one of them must advertise the same version.
INSTALL_MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json",
                     ".antigravity-plugin/plugin.json")

TEXT_SUFFIXES = (".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".sh")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"}

#: Lines carrying this marker opt out of the text scans — for deliberate
#: fixtures and for the validator's own pattern tables.
EXEMPT = "validate-ok:"

# --- pattern tables -----------------------------------------------------------

ABSOLUTE_PATH_PATTERNS = [
    (r"C:\\\\Users", "Windows user path"),
    (r"/Users/[A-Za-z0-9._-]+/", "macOS home path"),
    (r"/home/[A-Za-z0-9._-]+/", "Linux home path"),
    (r"~/\.claude/plugins/", "hardcoded plugin install path"),
    (r"~/\.virtuoso/plugin-root", "retired unversioned plugin-root pointer"),
]

#: Product, vendor, and model names must not appear in shipped content. A host
#: adapter file may name its host; nothing else may.
HOST_TERM_PATTERNS = [
    (r"\bCowork\b", "product name"),
    (r"\bCodex\b", "product name"),
    (r"\bChatGPT\b", "product name"),
    (r"\bOpenAI\b", "vendor name"),
    (r"\b(?:Opus|Sonnet|Haiku)\b", "model name"),
    (r"(?<![\w-])(?:opus|sonnet|haiku)(?![\w-])", "model name"),
]
#: Files allowed to name a host, because naming one is their entire purpose.
HOST_ADAPTER_FILES = {
    "skills/dispatch-closeout/agents/openai.yaml",
}
#: Directories whose every file is a host adapter or a fixture captured from a host.
HOST_ADAPTER_DIRS = ("tools/governance/hosts/", "scripts/fixtures/hosts/")
#: The one table that names model aliases (tier → alias → model id → effort).
MODEL_TABLE_FILES = {"references/model-tiers.md", "references/model-prices.json"}
#: The agent frontmatter `model:` field is host configuration, not prose.
MODEL_FRONTMATTER_RE = re.compile(r"^model:\s*\S+\s*$")

#: Names, thresholds, and directory layouts belonging to one specific project.
PROJECT_SPECIFIC_PATTERNS = [
    (r"\bICM\b(?!\s)", "project subsystem name"),
    (r"\bicm_[a-z]+\.py\b", "project script name"),
    (r"\bAGENT_FINDINGS\.md\b", "project document name"),
    (r"\b2\. Project Documentation/", "project directory assumption"),
    (r"\bN=1,?200\b", "project-specific threshold"),
    (r"\bSRL-\d{3}\b", "project-specific rule identifier"),
    (r"\bCL-WF-\d+\b", "project-specific rule identifier"),
]

#: The owner's and their other projects' names, one pattern a line. The file is in the
#: development repository only: publishing the list would publish the names.
PRIVATE_NAMES = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "docs", "virtuoso", "private-names.txt")


def private_patterns(path: str = PRIVATE_NAMES) -> list[tuple[str, str]]:
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as handle:
        lines = (line.strip() for line in handle)
        return [(line, "private name") for line in lines if line and not line.startswith("#")]


#: Residue a real project left in shipped agents and skills. Checked in shipped
#: files only: tests legitimately carry such names as fixtures (adopting a real
#: layout, a foreign lesson prefix).
SHIPPED_PROJECT_PATTERNS = [
    (r"\b2 operational/", "project directory assumption"),
    (r"\bSession 1\d\d\b", "project session history"),
    (r"\b(?:AR-[1-9]|DC-\d|LL-\d{3})\b", "project-specific rule identifier"),
    (r"\b(?:IMMEDIATE_BASE_PROB|V4_DAMAGE_MULTIPLIER|_v4_snapshot)\b", "project constant"),
    (r"\bfeedback\.log\b", "agent memory outside the shared guide"),
    (r"git diff origin/main\b", "a default branch assumed"),
]

#: Shell constructs that only work on one platform.
NONPORTABLE_SHELL_PATTERNS = [
    (r"\$\(cat\s+~/", "Unix-only command substitution over a home path"),
    (r"\bsource\s+~/", "Unix-only `source` over a home path"),
    (r"(?<![\w.])%USERPROFILE%", "Windows-only environment expansion"),
    (r"\bGet-Content\b.*\|\s*python\b", "PowerShell-only pipeline into python"),
]

#: Phrases that assert an authority the registry alone may assign.
AUTHORITY_CLAIM_RE = re.compile(
    r"(?:is|as|the)\s+(?:the\s+)?(?:single\s+)?source of truth", re.IGNORECASE)
#: An authority claim is acceptable only when it names the manifest.
AUTHORITY_ALLOWED_RE = re.compile(r"workspace-layout\.json|the registry|registry is the authority",
                                  re.IGNORECASE)

#: Tools removed in v2. A reference to one anywhere is a defect.
RETIRED_TOOLS = ["recalc.py", "build_sprint_queue.py", "prepare_closeout_files.py",
                 "sprint-queue.template.xlsx"]

#: A helper answering a query must not create a directory as a side effect.
UNSAFE_CREATE_RE = re.compile(r"(?:os\.makedirs|mkdir\(parents=True|\.mkdir\()")
#: Files where directory creation is legitimate (they exist to write).
CREATE_ALLOWED = {
    "scripts/virtuoso_preflight.py", "scripts/build_register_report.py",
    # Direct creation exists only behind --prepare/--out. mutation-plan delegates
    # its explicit recovery write to providers/recovery.py.
    "scripts/virtuoso_registry.py",
    "tools/governance/backup.py", "tools/governance/textio.py",
    "tools/governance/install.py", "tools/governance/repair.py",
    # The progress file and its lock, only where the registered `progress` role points.
    "tools/governance/progress.py",
    # Guard state, only under the user's own ~/.virtuoso/guard/ (it refuses any other path).
    "tools/governance/guardstate.py",
    "tools/governance/providers/csv_provider.py",
    "tools/governance/providers/ledger.py",
    "tools/governance/providers/recovery.py",
    "tools/roadmap_visualizer/generate.py",
    "scripts/release.py", "scripts/validate.py",
}


def ok(message: str) -> None:
    oks.append(message)


def fail(message: str) -> None:
    fails.append(message)


def walk_text_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not name.lower().endswith(TEXT_SUFFIXES):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            try:
                with open(full, encoding="utf-8") as handle:
                    yield rel, handle.read()
            except (OSError, UnicodeDecodeError):
                continue


def scan(rel: str, text: str, patterns, label: str, hits: list) -> None:
    for number, line in enumerate(text.splitlines(), start=1):
        if EXEMPT in line:
            continue
        for pattern, why in patterns:
            if re.search(pattern, line):
                hits.append("%s:%d %s (%s)" % (rel, number, why, label))
                break


def check_frontmatter_and_manifests(skills_dir: str) -> list[str]:
    skill_names = sorted(d for d in os.listdir(skills_dir)
                         if os.path.isdir(os.path.join(skills_dir, d)))
    for name in skill_names:
        path = os.path.join(skills_dir, name, "SKILL.md")
        if not os.path.isfile(path):
            fail("skill %s: no SKILL.md" % name)
            continue
        text = open(path, encoding="utf-8").read()
        if not re.match(r"^---\s*\n", text):
            fail("skill %s: missing frontmatter" % name)
        match = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
        if not match:
            fail("skill %s: no name: field" % name)
        elif match.group(1).strip() != name:
            fail("skill %s: name %r != folder" % (name, match.group(1).strip()))
    ok("%d skills; frontmatter/folder names checked" % len(skill_names))

    manifests = [(rel, os.path.join(ROOT, *rel.split("/"))) for rel in INSTALL_MANIFESTS]
    manifests += [
        (".claude-plugin/marketplace.json",
         os.path.join(ROOT, "..", "..", ".claude-plugin", "marketplace.json")),
        ("hooks/hooks.json", os.path.join(ROOT, "hooks", "hooks.json")),
    ]
    versions = {}
    for rel, path in manifests:
        try:
            data = json.load(open(path, encoding="utf-8"))
            ok("json valid: %s" % rel)
        except Exception as exc:  # noqa: BLE001
            fail("json INVALID: %s: %s" % (rel, exc))
            continue
        if rel.endswith("plugin.json") and data.get("name") != "virtuoso":
            fail("plugin name = %r in %s" % (data.get("name"), rel))
        if rel in INSTALL_MANIFESTS:
            versions[rel] = data.get("version")
        if rel.endswith("marketplace.json"):
            plugins = data.get("plugins", [])
            versions[rel] = plugins[0].get("version") if plugins else None
            if not (plugins and plugins[0].get("source") == "./plugins/virtuoso"):
                fail("marketplace source = %r (want './plugins/virtuoso')"
                     % (plugins and plugins[0].get("source")))

    # Every install surface advertises one version. A host that installs from a
    # manifest left behind at the previous release ships last release's plugin
    # while every other surface claims the new one.
    distinct = sorted({v for v in versions.values() if v is not None})
    if len(distinct) > 1 or None in versions.values():
        fail("install surfaces advertise different versions: %s"
             % {k: v for k, v in sorted(versions.items())})
    elif distinct:
        ok("%d install surface(s) all advertise %s" % (len(versions), distinct[0]))
    return skill_names


#: A skill name hosts accept: lowercase letters, digits and single hyphens, with no hyphen
#: at either end, 64 characters at most.
SKILL_NAME_RE = re.compile(r"(?!.*--)[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?")
#: Words no skill name may contain.
RESERVED_NAME_WORDS = ("anthropic", "claude")
#: The longest skill description hosts accept, in characters.
MAX_DESCRIPTION = 1024


#: The escapes a double-quoted YAML scalar uses in practice.
_YAML_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", " ": " ", "/": "/",
                 '"': '"', "\\": "\\"}


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return re.sub(r"\\(.)", lambda m: _YAML_ESCAPES.get(m.group(1), m.group(0)),
                      value[1:-1])
    return value


def frontmatter_fields(text: str) -> dict[str, str]:
    """The top-level scalar fields of the YAML frontmatter that opens ``text``.

    Just enough YAML to read a skill's or an agent's header without a YAML dependency,
    which CI does not install: plain, quoted, folded (``>``) and literal (``|``)
    scalars, with their indented continuation lines. ``{}`` when ``text`` does not open
    with frontmatter.
    """
    match = re.match(r"---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not match:
        return {}
    entries: list[tuple[str, str, list[str]]] = []
    for line in match.group(1).splitlines():
        key = None if line[:1].isspace() else \
            re.match(r"([A-Za-z_][\w-]*):(?:[ \t]+(.*))?$", line)
        if key:
            head = (key.group(2) or "").strip()
            if not head.startswith(("'", '"')):
                head = re.sub(r"[ \t]+#.*$", "", head)
            entries.append((key.group(1), head, []))
        elif entries and not line.startswith("#"):
            entries[-1][2].append(line.strip())
    fields = {}
    for key, head, lines in entries:
        block = re.fullmatch(r"[>|][0-9+-]*", head)
        if head and not block:
            lines = [head] + lines
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        if block and head[0] == "|":
            fields[key] = "\n".join(lines)
            continue
        # Folding: lines join with a space, and each blank line becomes a line break.
        paragraphs: list[list[str]] = [[]]
        for part in lines:
            if part:
                paragraphs[-1].append(part)
            else:
                paragraphs.append([])
        value = "\n".join(" ".join(p) for p in paragraphs)
        fields[key] = value if block else _unquote(value)
    return fields


def check_host_frontmatter() -> None:
    """The frontmatter hosts load must be what they expect (VIR-001).

    Every .md under agents/ is loaded as an agent, so each must open with frontmatter
    declaring a name and a description; guidance about agents belongs in references/.
    Every skill's name and description must meet the rules the strictest published skill
    validator applies: a name of at most 64 lowercase letters, digits and single hyphens,
    with no hyphen at either end and no reserved word; a non-empty description of at most
    1,024 characters, with no `<` or `>` at all. Uploads refuse a description that
    "cannot contain XML tags", and a validator reads the raw string, so a tag inside
    backticks is still a tag. The command-line plugin validator checks none of the skill
    rules, and claude.ai's marketplace import is stricter than it, so this check stands
    in for the stricter one.
    """
    problems = []
    agents = shipped_agent_files()
    for name in agents:
        rel = "agents/%s" % name
        with open(os.path.join(ROOT, "agents", name), encoding="utf-8") as handle:
            fields = frontmatter_fields(handle.read())
        if not fields:
            problems.append("%s: no frontmatter. Hosts load every .md under agents/ as an "
                            "agent; guidance about agents belongs in references/" % rel)
            continue
        problems.extend("%s: no %s" % (rel, field) for field in ("name", "description")
                        if not fields.get(field))
        if "effort" in fields and fields["effort"] not in EFFORT_LEVELS:
            problems.append("%s: effort %r is not one of %s"
                            % (rel, fields["effort"], ", ".join(EFFORT_LEVELS)))

    skills = shipped_skill_names()
    for skill in skills:
        rel = "skills/%s/SKILL.md" % skill
        path = os.path.join(ROOT, "skills", skill, "SKILL.md")
        if not os.path.isfile(path):
            continue    # check_frontmatter_and_manifests reports it
        with open(path, encoding="utf-8") as handle:
            fields = frontmatter_fields(handle.read())
        name, description = fields.get("name", ""), fields.get("description", "")
        if not SKILL_NAME_RE.fullmatch(name):
            problems.append("%s: name %r is not 1-64 lowercase letters, digits and single "
                            "hyphens, with no hyphen at either end" % (rel, name))
        problems.extend("%s: name %r contains the reserved word %r" % (rel, name, word)
                        for word in RESERVED_NAME_WORDS if word in name)
        if not description:
            problems.append("%s: no description" % rel)
        elif len(description) > MAX_DESCRIPTION:
            problems.append("%s: description is %d characters; hosts accept %d at most"
                            % (rel, len(description), MAX_DESCRIPTION))
        bracket = re.search(r"[<>]", description)
        if bracket:
            at = bracket.start()
            problems.append("%s: description contains %r, in %r; hosts refuse any < or > "
                            "there, inside backticks too"
                            % (rel, bracket.group(), description[max(0, at - 20):at + 20]))

    (ok if not problems else fail)(
        "%d skill(s) and %d agent(s) carry frontmatter the hosts accept"
        % (len(skills), len(agents)) if not problems
        else "frontmatter the hosts would refuse: %s" % "; ".join(problems))


#: The hook file read from the plugin root (Antigravity's plugin loader reads no other), in
#: its own schema: ``{"<name>": {"<Event>": [handler, …]}}``, where a tool event's entries
#: are ``{"matcher", "hooks": [handler, …]}`` groups and every other event's are handlers.
ROOT_HOOK_FILE = "hooks.json"
#: The events that host fires, and whether each takes matcher groups.
ROOT_HOOK_EVENTS = {"SessionStart": False, "PreInvocation": False, "PostInvocation": False,
                    "Stop": False, "PreToolUse": True, "PostToolUse": True}
#: The manifest whose host reads the root hook file.
ROOT_HOOK_MANIFEST = ".antigravity-plugin/plugin.json"


def _root_hook_commands(data) -> tuple[dict[str, list[str]], list[str]]:
    """``(event -> commands, problems)`` of a root hook file. That host substitutes no
    variable into a command and runs it in the plugin folder, so a command names its script
    by a relative ``./scripts/`` path, and the preflight takes its project from the hook
    input (``--hook-input``), never from ``--root``."""
    events: dict[str, list[str]] = {}
    problems: list[str] = []
    if not isinstance(data, dict) or not data:
        return events, ["it is not an object of named hooks"]
    for group, spec in data.items():
        if not isinstance(spec, dict):
            problems.append("hook %r is not an object" % group)
            continue
        for event, entries in spec.items():
            if event == "enabled":
                continue
            if event not in ROOT_HOOK_EVENTS:
                problems.append("hook %r names an event the host never fires: %s"
                                % (group, event))
                continue
            if not isinstance(entries, list):
                problems.append("%s.%s is not a list" % (group, event))
                continue
            for entry in entries:
                if not isinstance(entry, dict):
                    problems.append("%s.%s holds a non-object" % (group, event))
                    continue
                grouped = "hooks" in entry or "matcher" in entry
                if grouped != ROOT_HOOK_EVENTS[event]:
                    problems.append("%s.%s %s" % (group, event, "needs matcher groups" if
                                                  ROOT_HOOK_EVENTS[event] else
                                                  "takes handlers, not matcher groups"))
                    continue
                handlers = entry.get("hooks") if grouped else [entry]
                for handler in handlers if isinstance(handlers, list) else []:
                    command = handler.get("command", "") if isinstance(handler, dict) else ""
                    if not command:
                        problems.append("%s.%s has a handler with no command" % (group, event))
                        continue
                    if "${" in command or "$CLAUDE" in command:
                        problems.append("%s.%s uses a variable the host never substitutes: %s"
                                        % (group, event, command))
                    if "./scripts/" not in command:
                        problems.append("%s.%s does not name its script by a ./scripts/ path "
                                        "(hooks run in the plugin folder): %s"
                                        % (group, event, command))
                    if "virtuoso_preflight" in command and (
                            "--hook-input" not in command or "--root" in command):
                        problems.append("%s.%s runs the preflight without --hook-input, or "
                                        "with --root (the hook runs in the plugin folder, so "
                                        "the project comes from the hook input): %s"
                                        % (group, event, command))
                    events.setdefault(event, []).append(command)
    return events, problems


def _hook_file_commands(data) -> dict[str, list[str]]:
    """``event -> commands`` of a ``hooks/`` file: ``{"hooks": {"<Event>": [{"hooks":
    [handler, …]}]}}``."""
    hooks = data.get("hooks", {}) if isinstance(data, dict) else {}
    return {event: [h.get("command", "") for entry in entries for h in entry.get("hooks", [])]
            for event, entries in hooks.items()}


def check_session_hook() -> None:
    """Every shipped hook file's SessionStart command must run a read-only mode (item 2).

    The hook files are enumerated from the folder rather than named here: the
    plugin ships one install surface per host, each with its own hook file, and a
    rule that only covers the ones this function remembers is a rule the next
    surface ships without. The root ``hooks.json`` is one of them, in its host's own
    schema, and must exist wherever that host's manifest does.
    """
    hooks_dir = os.path.join(ROOT, "hooks")
    hook_files = sorted(f for f in os.listdir(hooks_dir)) if os.path.isdir(hooks_dir) else []
    hook_files = ["hooks/" + f for f in hook_files if f.endswith(".json")]
    if not hook_files:
        fail("no hook configuration found under hooks/")
        return
    if os.path.isfile(os.path.join(ROOT, ROOT_HOOK_FILE)):
        hook_files.append(ROOT_HOOK_FILE)
    elif os.path.isfile(os.path.join(ROOT, *ROOT_HOOK_MANIFEST.split("/"))):
        fail("%s ships, but no %s at the plugin root: that host reads hooks from there only"
             % (ROOT_HOOK_MANIFEST, ROOT_HOOK_FILE))
        return

    from tools.governance import hosts
    for name in hook_files:
        try:
            data = json.load(open(os.path.join(ROOT, *name.split("/")), encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            fail("%s unreadable: %s" % (name, exc))
            return
        if name == ROOT_HOOK_FILE:
            events, problems = _root_hook_commands(data)
            if problems:
                fail("%s: %s" % (name, "; ".join(problems)))
                return
        else:
            events = _hook_file_commands(data)
        preflight = [c for c in events.get("SessionStart", []) if "virtuoso_preflight" in c]
        if not preflight:
            fail("%s declares no SessionStart preflight command" % name)
            return
        for command in preflight:
            mode = re.search(r"--mode\s+(\S+)", command)
            if not mode or mode.group(1) not in ("check", "detect"):
                fail("%s runs SessionStart with --mode %s; it must be read-only "
                     "(check/detect)" % (name, mode.group(1) if mode else "<unset>"))
                return
        # Every other hook command, in any event, is the cost-guard entry, which writes only
        # the user's own ~/.virtuoso/guard/ and nothing at all outside a Virtuoso project.
        others = [c for commands in events.values() for c in commands
                  if "virtuoso_preflight" not in c]
        stray = [c for c in others if not re.search(r"scripts/virtuoso_guard\.py\"? ", c + " ")]
        if stray:
            fail("%s runs a command that is neither preflight (check/detect) nor the "
                 "guard entry: %s" % (name, stray[0]))
            return
        # The host a hook names must have an adapter, or every guard there is silently off.
        named = {m.group(1) for c in others + preflight
                 for m in re.finditer(r"--(?:host|hook-input)\s+(\S+)", c)}
        unknown = sorted(h for h in named if hosts.adapter(h) is None)
        if unknown:
            fail("%s names a host with no adapter: %s" % (name, ", ".join(unknown)))
            return
    ok("%d hook file(s); every SessionStart preflight runs a read-only mode, every other "
       "hook is the guard entry" % len(hook_files))


def check_relative_resources() -> None:
    """Every bundled resource a skill links to must exist (item 80)."""
    missing = []
    link_re = re.compile(r"\[[^\]]+\]\(((?!https?:)[^)#]+)")
    for rel, text in walk_text_files():
        # `assets/` holds templates whose links point at files the *generated*
        # packet will contain, not at bundled resources shipped with the plugin.
        if not rel.startswith("skills/") or not rel.endswith(".md") or "/assets/" in rel:
            continue
        base = os.path.dirname(os.path.join(ROOT, rel))
        for number, line in enumerate(text.splitlines(), start=1):
            if EXEMPT in line:
                continue
            for target in link_re.findall(line):
                target = target.strip()
                if not target or target.startswith("<"):
                    continue
                if not os.path.exists(os.path.normpath(os.path.join(base, target))):
                    missing.append("%s:%d -> %s" % (rel, number, target))
    (ok if not missing else fail)(
        "all bundled resource links resolve" if not missing
        else "missing relative resources: %s" % missing[:10])


def check_status_tokens() -> None:
    """Every status token documented in skills/references must exist in the
    published contract, and every contract status must be documented."""
    documented = set()
    token_re = re.compile(r"`?virtuoso-status:\s*([a-z-]+)`?")
    corpus = []
    for rel, text in walk_text_files():
        if rel.startswith(("skills/", "references/")) and rel.endswith(".md"):
            corpus.append((rel, text))
            for token in token_re.findall(text):
                documented.add(token)
    unknown = sorted(documented - set(result_mod.STATUSES))
    if unknown:
        fail("skills document status token(s) the contract does not define: %s" % unknown)
    else:
        ok("every documented status token exists in the contract")

    joined = "\n".join(text for _rel, text in corpus)
    undocumented = [s for s in result_mod.STATUSES if s not in joined]
    (ok if not undocumented else fail)(
        "every contract status is documented" if not undocumented
        else "contract statuses never documented: %s" % undocumented)


def check_single_rubric() -> None:
    """Exactly one readiness rubric may exist (item 52)."""
    canonical = os.path.join(ROOT, "references", "readiness-rubric.md")
    if not os.path.isfile(canonical):
        fail("references/readiness-rubric.md is missing — the rubric has no home")
        return
    duplicates = []
    rubric_heading = re.compile(r"(?m)^#{2,4}\s+Rubric\s+[A-Z]?\d", re.IGNORECASE)
    for rel, text in walk_text_files():
        if rel == "references/readiness-rubric.md" or not rel.endswith(".md"):
            continue
        if rubric_heading.search(text):
            duplicates.append(rel)
    (ok if not duplicates else fail)(
        "exactly one readiness rubric (references/readiness-rubric.md)" if not duplicates
        else "duplicated readiness rubric in: %s" % duplicates)

    # The rubric must declare its version and check count.
    text = open(canonical, encoding="utf-8").read()
    if not re.search(r"(?m)^\s*version:\s*\d", text):
        fail("readiness rubric does not declare a version")
    if not re.search(r"(?m)^\s*universal-checks:\s*\d", text):
        fail("readiness rubric does not declare its universal-check count")


def _is_test_file(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return name.startswith("test_") or name == "conftest.py"


def check_retired_tools() -> None:
    hits = []
    for rel, text in walk_text_files():
        # The validator names them; the tests assert their absence.
        if rel == "scripts/validate.py" or _is_test_file(rel):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if EXEMPT in line:
                continue
            for tool in RETIRED_TOOLS:
                if tool in line:
                    hits.append("%s:%d -> %s" % (rel, number, tool))
    (ok if not hits else fail)(
        "no references to retired tools" if not hits
        else "retired tools still referenced: %s" % hits[:10])


def check_unsafe_fallback_creation() -> None:
    """A read-only query helper must not create directories (item 86)."""
    hits = []
    for rel, text in walk_text_files():
        # Tests build fixtures on disk; that is their job.
        if not rel.endswith(".py") or rel in CREATE_ALLOWED or _is_test_file(rel):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if EXEMPT in line or line.lstrip().startswith("#"):
                continue
            if UNSAFE_CREATE_RE.search(line):
                hits.append("%s:%d" % (rel, number))
    (ok if not hits else fail)(
        "no unsafe fallback path creation" if not hits
        else "path creation in a module that should not write: %s" % hits)

    # Direct directory creation in virtuoso_registry.py may occur only behind an
    # explicit --prepare/--out path. mutation-plan's deliberate recovery write is
    # delegated to providers/recovery.py and covered by command-level tests.
    registry_cli = os.path.join(ROOT, "scripts", "virtuoso_registry.py")
    if os.path.isfile(registry_cli):
        text = open(registry_cli, encoding="utf-8").read()
        for match in re.finditer(r"os\.makedirs\(", text):
            window = text[max(0, match.start() - 300):match.start()]
            if "args.prepare" not in window and "args.out" not in window:
                fail("virtuoso_registry.py creates a directory outside an explicit "
                     "--prepare/--out path")
                break
        else:
            ok("virtuoso_registry.py creates directories directly only behind --prepare/--out")


def check_authority_claims() -> None:
    hits = []
    for rel, text in walk_text_files():
        if not rel.endswith(".md"):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if EXEMPT in line:
                continue
            if AUTHORITY_CLAIM_RE.search(line) and not AUTHORITY_ALLOWED_RE.search(line):
                hits.append("%s:%d %s" % (rel, number, line.strip()[:80]))
    (ok if not hits else fail)(
        "no contradictory authority claims" if not hits
        else "authority claimed outside the registry: %s" % hits[:6])


#: Register tools, by identifier scheme or brand spelling (common words like "linear" and
#: "notion" count only in those forms). One tool shown alone reads as a dependency.
REGISTER_TOOL_PATTERNS = {
    "monday": r"\bmonday(?::|\.com\b)", "notion": r"\bnotion:|(?<![\w-])Notion\b",
    "linear": r"\blinear:|(?<![\w-])Linear\b", "jira": r"(?i)\bjira\b",
    "asana": r"(?i)\basana\b", "clickup": r"(?i)\bclickup\b", "trello": r"(?i)\btrello\b",
    "airtable": r"(?i)\bairtable\b", "github": r"\bgithub:|GitHub Issues",
}
#: The documented convenience reader for one connector's raw page may name it alone.
SINGLE_TOOL_EXEMPT = {"tools/governance/providers/snapshot_provider.py", "scripts/validate.py"}


def single_tool_files(files) -> list[str]:
    """Shipped files that name exactly one register tool."""
    lonely = []
    for rel, text in files:
        if rel in SINGLE_TOOL_EXEMPT or _is_test_file(rel) or "/fixtures/" in "/" + rel:
            continue
        named = {tool for tool, pattern in REGISTER_TOOL_PATTERNS.items()
                 if re.search(pattern, text)}
        if len(named) == 1:
            lonely.append("%s (%s)" % (rel, named.pop()))
    return lonely


def check_single_tool_examples() -> None:
    lonely = single_tool_files(walk_text_files())
    (ok if not lonely else fail)(
        "no single-tool register examples" if not lonely
        else "register examples naming one tool alone: %s" % lonely)


def check_text_scans(skill_names: list[str]) -> None:
    absolute, host, project, shell = [], [], [], []
    private = private_patterns()
    for rel, text in walk_text_files():
        if rel == "scripts/validate.py":
            continue
        scan(rel, text, ABSOLUTE_PATH_PATTERNS, "absolute path", absolute)
        scan(rel, text, PROJECT_SPECIFIC_PATTERNS + private, "project-specific", project)
        if not _is_test_file(rel):
            scan(rel, text, SHIPPED_PROJECT_PATTERNS, "project-specific", project)
        scan(rel, text, NONPORTABLE_SHELL_PATTERNS, "non-portable shell", shell)
        if (rel in HOST_ADAPTER_FILES or rel in MODEL_TABLE_FILES
                or rel.startswith(HOST_ADAPTER_DIRS)):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if EXEMPT in line or MODEL_FRONTMATTER_RE.match(line):
                continue
            for pattern, why in HOST_TERM_PATTERNS:
                if re.search(pattern, line):
                    host.append("%s:%d %s" % (rel, number, why))
                    break

    for hits, message in ((absolute, "absolute/machine-specific paths"),
                          (host, "product-, vendor-, or model-specific host terms"),
                          (project, "project-specific names, thresholds, or directories"),
                          (shell, "non-portable shell syntax")):
        (ok if not hits else fail)(
            "no %s" % message if not hits else "%s: %s" % (message, hits[:8]))

    # Skill bodies still cannot use ${CLAUDE_PLUGIN_ROOT} (hooks/MCP only).
    root_hits = [rel for rel, text in walk_text_files()
                 if rel.startswith("skills/") and "${CLAUDE_PLUGIN_ROOT}/" in text]
    (ok if not root_hits else fail)(
        "no ${CLAUDE_PLUGIN_ROOT}/ path-uses in skill bodies" if not root_hits
        else "${CLAUDE_PLUGIN_ROOT}/ used in: %s" % root_hits)

    dangling = [rel for rel, text in walk_text_files()
                if rel.startswith("skills/") and "WORKFLOW_REFERENCE.md §" in text]
    (ok if not dangling else fail)(
        "no dangling WORKFLOW_REFERENCE.md section refs" if not dangling
        else "dangling refs in: %s" % dangling)


def check_launchers_match_source() -> None:
    """The shipped launchers must be byte-identical to what install.py writes,
    so a package-relative copy can never drift from the installed one."""
    from tools.governance import install
    for name, expected in (("virtuoso", install.POSIX_LAUNCHER),
                           ("virtuoso.ps1", install.POWERSHELL_LAUNCHER)):
        path = os.path.join(ROOT, "bin", name)
        if not os.path.isfile(path):
            fail("bin/%s is missing" % name)
            continue
        with open(path, encoding="utf-8", newline="") as handle:
            actual = handle.read()
        if actual != expected:
            fail("bin/%s has drifted from tools/governance/install.py" % name)
    if not [f for f in fails if "bin/" in f]:
        ok("bundled launchers match their source of record")


def check_commands() -> None:
    skills_dir = os.path.join(ROOT, "skills")
    cmd_dir = os.path.join(ROOT, "commands")
    if not os.path.isdir(cmd_dir):
        ok("no commands/ dir (skills invoked via virtuoso: namespace)")
        return
    commands = sorted(c[:-3] for c in os.listdir(cmd_dir) if c.endswith(".md"))
    for command in commands:
        if not os.path.isdir(os.path.join(skills_dir, command)):
            fail("command %s: no matching skill" % command)
        if not open(os.path.join(cmd_dir, command + ".md"),
                    encoding="utf-8").read().startswith("---"):
            fail("command %s: no frontmatter" % command)
    ok("%d commands; all map to skills" % len(commands))


#: A documented memory directory, e.g. `.claude/agent-memory/socrates/`.
MEMORY_DIR_RE = re.compile(r"agent-memory/([^/`\s]+)/")
#: The agent frontmatter field that turns persistent memory on.
MEMORY_FIELD_RE = re.compile(r"(?m)^memory:\s*(\S+)\s*$")


def shipped_skill_names() -> list[str]:
    """Skill folders, read off disk."""
    skills_dir = os.path.join(ROOT, "skills")
    return sorted(d for d in os.listdir(skills_dir)
                  if os.path.isdir(os.path.join(skills_dir, d)))


def shipped_agent_files() -> list[str]:
    """Agent bodies, read off disk. Hosts load every .md under agents/ as an agent, so
    every one is audited as one; guidance about agents lives in references/."""
    agents_dir = os.path.join(ROOT, "agents")
    if not os.path.isdir(agents_dir):
        return []
    return sorted(f for f in os.listdir(agents_dir) if f.endswith(".md"))


#: Words that follow an agent-reference construct and are not agent names
#: ("escalate to the planner", "escalate to Type 5", "(→ cross-cutting)").
_NOT_AGENT_WORDS = {"the", "a", "an", "type", "deep", "cross", "user", "planner",
                    "unassigned", "zeus"}   # zeus: the orchestrator persona (skills/virtuoso/zeus.md)

#: Slash commands the host CLI provides, not this plugin. A shipped file may name one;
#: it resolves to the host, so it is never a missing skill. Kept to the ones named.
HOST_COMMANDS = {"goal",   # /goal: the CLI's run-until-achieved command (epic Step 5)
                 "compact", "clear"}   # preserve-session: compaction, and the clear it enables

_COMMAND_REF_RE = re.compile(r"`/(?:virtuoso:)?([a-z][a-z0-9-]*)`")
_SKILL_CALL_RE = re.compile(r"(?:\bInvoke|\(use) `([a-z][a-z0-9-]*)`")
_AGENT_REF_RE = re.compile(r"\(→ ([A-Za-z]+)|\bescalate to ([A-Za-z]+)|\brun on ([A-Za-z]+)"
                           r"|^□ \d+\. ([A-Za-z]+):", re.MULTILINE)


def unresolved_references(text: str, skills, agents) -> list[str]:
    """Skill and agent names ``text`` points at that the plugin does not ship.

    A reference to a skill or agent that does not exist sends the reader nowhere —
    `write-spec` and the agents `athena`, `solon` and `herodotus` were named for
    releases after they stopped existing, because nothing checked."""
    skills = set(skills)
    agents = {a.lower() for a in agents}
    found = []
    for match in _COMMAND_REF_RE.finditer(text):
        if match.group(1) not in skills and match.group(1) not in HOST_COMMANDS:
            found.append("/" + match.group(1))
    for match in _SKILL_CALL_RE.finditer(text):
        if match.group(1) not in skills:
            found.append(match.group(1))
    for match in _AGENT_REF_RE.finditer(text):
        name = next(g for g in match.groups() if g)
        if name.lower() not in agents and name.lower() not in _NOT_AGENT_WORDS \
                and name not in skills:
            found.append(name)
    return found


def check_references_resolve() -> None:
    skills = shipped_skill_names()
    agents = [os.path.splitext(f)[0] for f in shipped_agent_files()]
    hits = []
    for rel, text in walk_text_files():
        if rel.endswith(".md") and rel.split("/")[0] in ("skills", "agents", "references"):
            hits.extend("%s: %s" % (rel, name)
                        for name in unresolved_references(text, skills, agents))
    (ok if not hits else fail)(
        "every skill and agent a shipped file names is shipped" if not hits
        else "references to skills or agents the plugin does not ship: %s" % hits[:8])


def check_overlay_clause() -> None:
    """Every shipped skill and agent carries the project-overlay clause, verbatim.

    Both rosters are enumerated from the folders, never from a list kept here. A
    list is exactly the thing a sixteenth skill gets added without touching — and
    the clause it would then be missing is the one telling it to read its project's
    overlay instead of being forked. Comparing against
    ``overlays.OVERLAY_CLAUSE`` rather than a second copy of the words means the
    clause has one home, so "present" and "still says the same thing" are the same
    check.
    """
    targets = ["skills/%s/SKILL.md" % name for name in shipped_skill_names()]
    targets += ["agents/%s" % name for name in shipped_agent_files()]
    if not targets:
        fail("no skills or agents found to check for the overlay clause")
        return

    missing, drifted = [], []
    for rel in targets:
        try:
            with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8") as handle:
                text = handle.read()
        except OSError:
            missing.append(rel)
            continue
        if overlays_mod.CLAUSE_MARKER not in text:
            missing.append(rel)
        elif overlays_mod.OVERLAY_CLAUSE not in text:
            drifted.append(rel)

    if missing:
        fail("overlay clause missing from: %s" % missing)
    if drifted:
        fail("overlay clause has drifted from tools/governance/overlays.py in: %s" % drifted)
    if not missing and not drifted:
        ok("overlay clause present and verbatim in %d skill(s) and %d agent(s)"
           % (len(shipped_skill_names()), len(shipped_agent_files())))


def check_overlay_pairings() -> None:
    """Every pairing must name a real policy key and a real, overlayable file.

    A pairing is a promise to a project: declare an id under this policy key and
    define it in that overlay, and the plugin will tell you when one is missing. A
    pairing pointing at a policy key with no documented default, or at a file the
    plugin does not ship, or at one overlays exclude, cannot keep that promise —
    and would report every declared id as undefined forever.
    """
    defaults = policy_mod.load({})
    problems = []
    for pairing in overlays_mod.PAIRINGS:
        if defaults.get(pairing.policy_key, None) is None:
            problems.append("policy.%s has no documented default, so nothing can declare it"
                            % pairing.policy_key)
        if not os.path.isfile(os.path.join(ROOT, *pairing.mirror.split("/"))):
            problems.append("pairing %s names %s, which this plugin does not ship"
                            % (pairing.policy_key, pairing.mirror))
        elif not overlays_mod.is_overlayable(pairing.mirror):
            problems.append("pairing %s names %s, which overlays exclude, so its bodies "
                            "could never be read" % (pairing.policy_key, pairing.mirror))
    (ok if not problems else fail)(
        "%d overlay pairing(s) resolve" % len(overlays_mod.PAIRINGS) if not problems
        else "overlay pairing problems: %s" % problems)


def _git_tracked(relative_dir: str) -> list[str] | None:
    """Paths git's index carries under ``relative_dir``, or ``None`` when there is
    no index to ask (an export, a tarball, git absent)."""
    try:
        completed = subprocess.run(
            ["git", "-C", ROOT, "ls-files", "-z", "--", relative_dir],
            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if completed.returncode != 0:
        return None
    return [p for p in completed.stdout.split("\0") if p]


def check_agent_memory_names() -> None:
    """Agent memory directory names must be the agent's own name, lowercased.

    Audited against two records, because either one alone can lie. The filesystem
    answers case-insensitively on Windows and on a default macOS volume, so a
    memory directory spelled with the wrong case reads back as correct there and
    resolves to nothing on Linux — where the agent then starts every session with
    an empty memory and says nothing about it. Git's index stores the case it was
    given, so it catches a case-only rename the filesystem hides; but it only knows
    tracked files, so it cannot see one that was never added. Agreement between the
    two is the check.
    """
    problems = []
    agent_files = shipped_agent_files()
    for name in agent_files:
        stem = name[:-3]
        rel = "agents/%s" % name
        with open(os.path.join(ROOT, "agents", name), encoding="utf-8") as handle:
            text = handle.read()

        declared = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
        if not declared:
            problems.append("%s: no name: field" % rel)
            continue
        if declared.group(1).strip() != stem:
            problems.append("%s: frontmatter name %r != filename"
                            % (rel, declared.group(1).strip()))

        directories = set(MEMORY_DIR_RE.findall(text))
        wrong = sorted(d for d in directories if d != stem.lower())
        if wrong:
            problems.append("%s: memory directory %s should be %r"
                            % (rel, wrong, stem.lower()))
        if MEMORY_FIELD_RE.search(text) and not directories:
            problems.append("%s: declares a memory: field but documents no memory location, "
                            "so nothing tells the agent where to read or write it" % rel)

    tracked = _git_tracked("agents")
    if tracked is None:
        note = " (git index unavailable; disk only)"
    else:
        note = " (disk and git index agree)"
        on_disk = set(agent_files)
        in_index = {p.split("/")[-1] for p in tracked}
        # Compared as exact strings: a case-only rename is invisible to the
        # filesystem on Windows and macOS but plainly visible here.
        for missing in sorted(on_disk - in_index):
            problems.append("agents/%s is on disk but not in git's index (untracked, or "
                            "tracked under a different spelling)" % missing)
        for stale in sorted(in_index - on_disk):
            problems.append("agents/%s is in git's index but not on disk under that exact "
                            "name" % stale)

    (ok if not problems else fail)(
        "%d agent memory name(s) audited%s" % (len(agent_files), note) if not problems
        else "agent memory name audit: %s" % problems)


def check_promoted_rule_anchors() -> None:
    """Every promoted rule must still be present in its skill body.

    A rule promoted into a project's lessons catalog is documentation, not
    enforcement: execution paths read skill bodies at session start, never the
    catalog, and a promoted rule with no dispatch-time machinery is applied at
    agent discretion. This is that machinery for prose.
    """
    missing = skill_rules.missing_anchors(os.path.join(ROOT, "skills"))
    total = sum(len(v) for v in skill_rules.REQUIRED_RULE_ANCHORS.values())
    (ok if not missing else fail)(
        "%d promoted-rule anchors present" % total if not missing
        else "missing rule anchors: %s" % missing)


def check_promoted_rule_text() -> None:
    """Every promoted rule still says what it said when it was promoted. An anchor
    proves a marker; the hash proves the rule beneath it."""
    changed = skill_rules.changed_rules(os.path.join(ROOT, "skills"))
    (ok if not changed else fail)(
        "%d promoted rules unchanged" % len(skill_rules.RULE_TEXT_HASHES) if not changed
        else "promoted rule text changed without its hash (update RULE_TEXT_HASHES — "
             "`python scripts/skill_rules.py --hashes`): %s" % changed)


#: Antigravity loads only this many bytes of a SKILL.md body (after the frontmatter);
#: the rest is silently dropped. Counted with CRLF line endings, the larger form a
#: Windows checkout writes.
SKILL_BODY_LIMIT = 24000


def skill_body_bytes(text: str) -> int:
    """A SKILL.md body's size in bytes as a CRLF checkout stores it."""
    text = text.replace("\r\n", "\n")
    match = re.match(r"^---\s*\n.*?\n---[ \t]*\n", text, re.S)
    body = text[match.end():] if match else text
    return len(body.encode("utf-8")) + body.count("\n")


def check_skill_body_size(skill_names: list[str]) -> None:
    """Every SKILL.md body fits the smallest skill loader we ship to. A longer skill keeps
    its core flow in SKILL.md and hands detail off to its references/."""
    over = []
    for name in skill_names:
        path = os.path.join(ROOT, "skills", name, "SKILL.md")
        if os.path.isfile(path):
            size = skill_body_bytes(open(path, encoding="utf-8").read())
            if size > SKILL_BODY_LIMIT:
                over.append("%s (%d bytes)" % (name, size))
    if over:
        fail("SKILL.md bodies over %d bytes (move detail to the skill's references/): %s"
             % (SKILL_BODY_LIMIT, ", ".join(over)))
    else:
        ok("every SKILL.md body within %d bytes" % SKILL_BODY_LIMIT)


def main() -> int:
    skill_names = check_frontmatter_and_manifests(os.path.join(ROOT, "skills"))
    check_skill_body_size(skill_names)
    check_host_frontmatter()
    check_session_hook()
    check_overlay_clause()
    check_overlay_pairings()
    check_agent_memory_names()
    check_promoted_rule_anchors()
    check_promoted_rule_text()
    check_text_scans(skill_names)
    check_single_tool_examples()
    check_relative_resources()
    check_status_tokens()
    check_single_rubric()
    check_retired_tools()
    check_unsafe_fallback_creation()
    check_authority_claims()
    check_launchers_match_source()
    check_commands()
    check_references_resolve()

    print("VALIDATION RESULTS")
    for message in oks:
        print("  [OK]   %s" % message)
    for message in fails:
        print("  [FAIL] %s" % message)
    if fails:
        print("\n%d failure(s)" % len(fails))
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
