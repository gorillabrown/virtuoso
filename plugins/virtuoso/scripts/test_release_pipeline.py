"""Hermetic tests for release.py (DEP-01) — no git, no network, no real machine state.

The pipeline's end-to-end behaviour is exercised by its --dry-run mode and the journaled
failure-path demonstrations; these tests lock the pure logic a regression could silently
break: the version gate, the registry shape validator (charter A1 — the non-string
installPath is the known poison shape), the atomic registry write, and the tripwire's
derivation from bump_version.py's own config.
"""
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("release_pipeline", os.path.join(_HERE, "release.py"))
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)


def test_version_regex_accepts_and_rejects():
    assert rp._VERSION_RE.match("1.3.6")
    assert rp._VERSION_RE.match("10.0.99")
    for bad in ("v1.3.6", "1.3", "1.3.6-beta", "1.3.6.7", "", "1.a.3"):
        assert not rp._VERSION_RE.match(bad), bad


def _write_registry(tmp_path, entry):
    p = tmp_path / "installed_plugins.json"
    p.write_text(json.dumps({"plugins": {rp.PLUGIN_KEY: [entry]}}), encoding="utf-8")
    return str(p)


def test_registry_validator_accepts_good_shape(tmp_path, monkeypatch):
    good = {"installPath": str(tmp_path), "version": "1.3.5"}
    monkeypatch.setattr(rp, "REGISTRY", _write_registry(tmp_path, good))
    _data, e = rp._validated_registry()
    assert e["version"] == "1.3.5"


def test_registry_validator_refuses_non_string_install_path(tmp_path, monkeypatch):
    monkeypatch.setattr(rp, "REGISTRY", _write_registry(tmp_path, {"installPath": 12345, "version": "1.3.5"}))
    try:
        rp._validated_registry()
        raise AssertionError("non-string installPath must raise Gate")
    except rp.Gate as exc:
        assert "shape" in str(exc)


def test_registry_validator_refuses_malformed_json(tmp_path, monkeypatch):
    p = tmp_path / "installed_plugins.json"
    p.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(rp, "REGISTRY", str(p))
    try:
        rp._validated_registry()
        raise AssertionError("malformed JSON must raise Gate")
    except rp.Gate:
        pass


def test_update_registry_is_atomic_and_backed_up(tmp_path, monkeypatch):
    reg = _write_registry(tmp_path, {"installPath": str(tmp_path), "version": "1.3.5"})
    monkeypatch.setattr(rp, "REGISTRY", reg)
    monkeypatch.setattr(rp, "LAST_UPDATE_CHECK", str(tmp_path / ".last-update-check"))
    cache_dir = str(tmp_path / "cache" / "1.3.6")
    rp.update_registry("1.3.6", cache_dir)
    data = json.loads(open(reg, encoding="utf-8").read())
    e = data["plugins"][rp.PLUGIN_KEY][0]
    assert e["version"] == "1.3.6" and e["installPath"] == cache_dir
    names = os.listdir(str(tmp_path))
    assert not any(n.endswith(".tmp") for n in names), "tmp file must not survive os.replace"
    assert any(".bak-" in n for n in names), "a timestamped backup must exist"


def test_porcelain_paths_immune_to_first_line_strip():
    """Regression for the v1.3.6 attempt-1 tripwire false positive: a whole-blob .strip()
    ate the first line's leading status space and shifted the fixed slice. The parser must
    produce identical paths whether a line leads with ' M ', 'M  ', or '?? '."""
    out = " M .claude-plugin/marketplace.json\n M plugins/virtuoso/.claude-plugin/plugin.json\n"
    assert rp._porcelain_paths(out) == {".claude-plugin/marketplace.json",
                                        "plugins/virtuoso/.claude-plugin/plugin.json"}
    assert rp._porcelain_paths("?? new-file.txt\nA  staged.txt\n") == {"new-file.txt", "staged.txt"}
    assert rp._porcelain_paths("") == set()


def test_tripwire_derivation_matches_bump_config():
    # Calls the REAL derivation (SR-1 loop 2: an inline re-implementation would let the
    # actual code regress unnoticed). Every per-host install manifest is in the set:
    # one left out is a host advertising the previous release.
    assert rp._expected_release_files() == {"plugins/virtuoso/.claude-plugin/plugin.json",
                                            "plugins/virtuoso/.codex-plugin/plugin.json",
                                            "plugins/virtuoso/.antigravity-plugin/plugin.json",
                                            ".claude-plugin/marketplace.json"}


def test_the_release_commit_stages_every_file_the_bumper_wrote():
    """The tripwire set and the staged set must be the same list. They were two
    lists, and the second one was short by a manifest — so a release could bump a
    host's manifest and then commit without it."""
    source = (Path(rp.__file__).read_text(encoding="utf-8")
              if hasattr(rp, "__file__") else "")
    assert 'run(["git", "add", "--", *sorted(expected)])' in source
    assert 'run(["git", "add", PLUGIN_JSON, MARKETPLACE_JSON])' not in source


def test_release_fixture_writers_explicitly_authorize_create(tmp_path):
    """Both release probes must satisfy the writer's fail-closed create contract."""
    cache = tmp_path / "cache"
    writer = cache / "scripts" / "virtuoso_preflight.py"
    writer.parent.mkdir(parents=True)
    writer.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        "args = sys.argv[1:]\n"
        "if '--help' in args:\n"
        "    print('--authorize')\n"
        "    raise SystemExit(0)\n"
        "root = Path(args[args.index('--root') + 1])\n"
        "mode = args[args.index('--mode') + 1]\n"
        "if mode == 'create':\n"
        "    if '--authorize' not in args:\n"
        "        raise SystemExit(7)\n"
        "    (root / 'created.txt').write_text('stable', encoding='utf-8')\n"
        "elif mode == 'adopt':\n"
        "    print('nothing to do')\n",
        encoding="utf-8")

    assert rp._writer_outputs(str(writer), "fixture")
    rp.verify_installed(str(cache))

    legacy = tmp_path / "legacy_preflight.py"
    legacy.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        "args = sys.argv[1:]\n"
        "if '--help' in args:\n"
        "    print('--mode create')\n"
        "    raise SystemExit(0)\n"
        "if '--authorize' in args:\n"
        "    raise SystemExit(8)\n"
        "root = Path(args[args.index('--root') + 1])\n"
        "(root / 'created.txt').write_text('legacy', encoding='utf-8')\n",
        encoding="utf-8")
    assert rp._writer_outputs(str(legacy), "legacy fixture")


def test_regen_diff_ignores_the_writers_own_identity_records(tmp_path):
    """The install record (v1.4+) and the retired plugin-root bridge record WHERE the
    running writer lives, so two installs always differ there. The gate compares
    output, not identity, and must not fail a release on either file."""
    body = (
        "from pathlib import Path\n"
        "import sys\n"
        "args = sys.argv[1:]\n"
        "if '--help' in args:\n"
        "    print('--authorize')\n"
        "    raise SystemExit(0)\n"
        "root = Path(args[args.index('--root') + 1])\n"
        "(root / 'created.txt').write_text('stable', encoding='utf-8')\n"
        "(root / '.virtuoso').mkdir()\n"
        "(root / '.virtuoso' / 'installs.json').write_text(__file__, encoding='utf-8')\n"
        "(root / '.virtuoso' / 'plugin-root').write_text(__file__, encoding='utf-8')\n"
    )
    first = tmp_path / "install-a" / "scripts" / "virtuoso_preflight.py"
    second = tmp_path / "install-b" / "scripts" / "virtuoso_preflight.py"
    for writer in (first, second):
        writer.parent.mkdir(parents=True)
        writer.write_text(body, encoding="utf-8")
    a = rp._writer_outputs(str(first), "a")
    b = rp._writer_outputs(str(second), "b")
    assert a == b
    assert "created.txt" in a
    assert ".virtuoso/installs.json" not in a and ".virtuoso/plugin-root" not in a


def _write_sweep_fixture(root, body):
    writer = root / rp.WRITER_REL
    writer.parent.mkdir(parents=True, exist_ok=True)
    writer.write_text(body, encoding="utf-8")
    return writer


def test_dry_run_sweep_accepts_clone_matching_repo_or_active_install(tmp_path, monkeypatch):
    repo = tmp_path / "repo" / "plugins" / "virtuoso"
    clone = tmp_path / "clone"
    active = tmp_path / "active"
    _write_sweep_fixture(repo, "new")
    _write_sweep_fixture(clone / "plugins" / "virtuoso", "new")
    _write_sweep_fixture(active, "old")
    monkeypatch.setattr(rp, "PLUGIN", str(repo))
    monkeypatch.setattr(rp, "CLONE", str(clone))

    rp.sweep(str(active), dry_run=True)

    _write_sweep_fixture(clone / "plugins" / "virtuoso", "old")
    rp.sweep(str(active), dry_run=True)


def test_dry_run_sweep_rejects_a_clone_matching_neither_lineage(tmp_path, monkeypatch):
    repo = tmp_path / "repo" / "plugins" / "virtuoso"
    clone = tmp_path / "clone"
    active = tmp_path / "active"
    _write_sweep_fixture(repo, "new")
    _write_sweep_fixture(clone / "plugins" / "virtuoso", "unrelated")
    _write_sweep_fixture(active, "old")
    monkeypatch.setattr(rp, "PLUGIN", str(repo))
    monkeypatch.setattr(rp, "CLONE", str(clone))

    try:
        rp.sweep(str(active), dry_run=True)
        raise AssertionError("an unrelated marketplace clone must fail the sweep")
    except rp.Gate as exc:
        assert "clone" in str(exc)


def test_the_sweep_reports_no_retired_bridge(tmp_path, monkeypatch, capsys):
    """1.4 retired the plugin-root bridge, and nothing reads it. The sweep went on
    reporting it, as a stale version or as "absent (will be written by the next hook
    run)", and both were false."""
    repo = tmp_path / "repo" / "plugins" / "virtuoso"
    clone = tmp_path / "clone"
    cache = tmp_path / "cache"
    for root in (repo, clone / "plugins" / "virtuoso", cache):
        _write_sweep_fixture(root, "same")
    monkeypatch.setattr(rp, "PLUGIN", str(repo))
    monkeypatch.setattr(rp, "CLONE", str(clone))

    rp.sweep(str(cache))

    out = capsys.readouterr().out
    assert "[sweep] cache-target" in out
    assert [line for line in out.splitlines() if "bridge" in line] == []


def test_update_registry_survives_replace_failure(tmp_path, monkeypatch):
    """Fault injection for the atomicity contract: if os.replace fails, the original
    registry bytes must be intact and the error must surface as a Gate (so the pipeline's
    progress-aware report runs), never a bare OSError."""
    reg = _write_registry(tmp_path, {"installPath": str(tmp_path), "version": "1.3.5"})
    original = open(reg, "rb").read()
    monkeypatch.setattr(rp, "REGISTRY", reg)
    monkeypatch.setattr(rp, "LAST_UPDATE_CHECK", str(tmp_path / ".last-update-check"))

    def boom(_src, _dst):
        raise OSError("simulated sharing violation")
    monkeypatch.setattr(rp.os, "replace", boom)
    try:
        rp.update_registry("1.3.6", str(tmp_path / "cache" / "1.3.6"))
        raise AssertionError("a failing os.replace must raise Gate")
    except rp.Gate as exc:
        assert "registry update failed" in str(exc)
    assert open(reg, "rb").read() == original, "original registry bytes must survive"


def test_the_preflight_suite_runs_under_the_suite_timeout(monkeypatch):
    """F-006: the full suite outgrew run()'s 600s default, so the preflight's pytest step
    carries its own SUITE_TIMEOUT. Every other command keeps the default."""
    timeouts = {}

    def fake_run(cmd, cwd=None, check=True, timeout=600):
        text = " ".join(cmd)
        timeouts[text] = timeout
        out = ("All checks passed" if "validate.py" in text else
               "in sync" if "bump_version.py" in text else
               "1 passed" if "pytest" in text else "")
        return SimpleNamespace(returncode=0, stdout=out, stderr="")
    monkeypatch.setattr(rp, "run", fake_run)
    monkeypatch.setattr(rp, "say", lambda _msg: None)
    monkeypatch.setattr(rp, "current_version", lambda: "0.0.0")
    monkeypatch.setattr(rp, "public_tree_files", lambda _ref: [])
    monkeypatch.setattr(rp, "_check_notes", lambda _notes: None)

    rp.gate_preflight(None)

    suite = [t for cmd, t in timeouts.items() if "-m pytest" in cmd]
    assert suite == [rp.SUITE_TIMEOUT], timeouts
    assert rp.SUITE_TIMEOUT >= 1800
    assert all(t == 600 for cmd, t in timeouts.items() if "-m pytest" not in cmd), timeouts
