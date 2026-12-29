"""Tests for release.py's publish step (VIR-008).

Unlike test_release_pipeline.py, these use git: throwaway repositories in a temporary
directory -- a development repository, and a bare stand-in for the public one that starts
out carrying development material, as the real public repository did before its first
publish. No network, no real machine state.
"""
import importlib.util
import os
import re
import subprocess

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("release_publish", os.path.join(_HERE, "release.py"))
rp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rp)

_IDENTITY = {"GIT_AUTHOR_NAME": "Release Test", "GIT_AUTHOR_EMAIL": "release@example.invalid",
             "GIT_COMMITTER_NAME": "Release Test", "GIT_COMMITTER_EMAIL": "release@example.invalid"}
#: Written out, not derived from rp.PUBLIC_TREE: a fixture built from the code under test
#: would agree with any change to it. One file per public entry, per VIR-008.
PUBLIC_FILES = (".claude-plugin/f.txt", ".gitattributes", ".github/f.txt", ".gitignore",
                "LICENSE", "PRIVACY.md", "README.md", "RELEASE-NOTES.md",
                "docs/MIGRATION-1.4.md", "docs/MIGRATION-1.15.md", "docs/MIGRATION-1.16.md",
                "plugins/f.txt")
PRIVATE = ("docs/plans/x.md", "Virtuoso/workspace-layout.json", "Project Documentation/a.md")


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True,
                          text=True).stdout.strip()


def _write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _new_repo(path, files, text):
    _git(path.parent, "init", "-q", str(path))
    _git(path, "symbolic-ref", "HEAD", "refs/heads/main")
    for rel in files:
        _write(path, rel, text)
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "fixture")


@pytest.fixture
def repos(tmp_path, monkeypatch):
    for key, value in _IDENTITY.items():
        monkeypatch.setenv(key, value)
    public = tmp_path / "public.git"
    _git(tmp_path, "init", "-q", "--bare", str(public))
    _git(public, "symbolic-ref", "HEAD", "refs/heads/main")
    seed = tmp_path / "seed"
    _new_repo(seed, list(PUBLIC_FILES) + ["docs/plans/x.md"], "old\n")
    _git(seed, "push", "-q", str(public), "main")
    dev = tmp_path / "dev"
    _new_repo(dev, list(PUBLIC_FILES) + list(PRIVATE), "new\n")
    _write(dev, "docs/virtuoso/private-names.txt", "# names\n\\bAcmeSecret\\b\n")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "the private names")
    _git(dev, "remote", "add", "origin", str(tmp_path / "dev-origin.git"))
    monkeypatch.setattr(rp, "REPO", str(dev))
    monkeypatch.setenv(rp.PUBLIC_REMOTE_ENV, str(public))
    return dev, public


def test_public_tree_is_the_specified_set():
    assert set(rp.PUBLIC_TREE) == {".claude-plugin", ".gitattributes", ".github", ".gitignore",
                                   "LICENSE", "PRIVACY.md", "README.md", "RELEASE-NOTES.md",
                                   "docs/MIGRATION-1.4.md", "docs/MIGRATION-1.15.md",
                                   "docs/MIGRATION-1.16.md", "plugins"}


def test_public_tree_keeps_only_release_paths(repos):
    paths = {path for _mode, _sha, path in rp.public_tree_files("HEAD")}
    assert paths == set(PUBLIC_FILES)
    assert not paths & set(PRIVATE)


@pytest.mark.parametrize("path", ["plugins/capture.jsonl", "RELEASE-NOTES.md"])
def test_a_private_name_in_any_published_file_stops_the_publish(repos, path):
    dev, public = repos
    before = _git(public, "rev-parse", "main")
    _write(dev, path, "fine\nfor AcmeSecret only\n")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "a name comes back")
    with pytest.raises(rp.Gate, match=re.escape(path + ":2")):
        rp.publish_release("9.9.9")
    assert _git(public, "rev-parse", "main") == before


@pytest.mark.parametrize("body", [
    "for AcmeSecret\n".encode("utf-16"),
    b'{"text": "one line\\nAcmeSecret"}\n',
    b'{"text": "he said \\u201cAcmeSecret\\u201d"}\n',
    b'{"text": "\\u001b[1mAcmeSecret"}\n',
    b"file:///C:%5CAcmeSecret%5Cx\n",
], ids=["utf-16", "json-escape", "json-unicode", "colour-code", "percent"])
def test_a_private_name_cannot_hide_in_its_spelling(repos, body):
    dev, _public = repos
    (dev / "plugins" / "capture.jsonl").write_bytes(body)
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "hidden")
    with pytest.raises(rp.Gate, match="plugins/capture.jsonl"):
        rp.public_tree_files("HEAD")


@pytest.mark.parametrize("mark", ["", "# ", "> ", " * "])
def test_a_private_name_of_two_words_is_found_across_a_line_break(repos, mark):
    dev, _public = repos
    _write(dev, "docs/virtuoso/private-names.txt", "Acme Games\n")
    _write(dev, "README.md", "%smade for Acme\n%sGames only\n" % (mark, mark))
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "wrapped")
    with pytest.raises(rp.Gate, match="README.md"):
        rp.public_tree_files("HEAD")


def test_a_private_name_in_a_path_or_only_in_an_older_commit(repos):
    dev, _public = repos
    _write(dev, "plugins/AcmeSecret/x.txt", "fine\n")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "a path")
    with pytest.raises(rp.Gate, match="AcmeSecret/x.txt:0"):
        rp.public_tree_files("HEAD")
    _git(dev, "rm", "-q", "plugins/AcmeSecret/x.txt")
    _write(dev, "docs/virtuoso/private-names.txt", "SomethingElse\n")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "gone, and so is its pattern")
    rp.public_tree_files("HEAD")
    with pytest.raises(rp.Gate, match="AcmeSecret/x.txt:0"):       # the list is that commit's own
        rp.public_tree_files("HEAD~1")


def test_a_private_name_in_the_notes_stops_the_publish(repos):
    _dev, public = repos
    before = _git(public, "rev-parse", "main")
    with pytest.raises(rp.Gate, match="--notes"):
        rp.publish_release("9.9.9", "for AcmeSecret")
    assert _git(public, "rev-parse", "main") == before


@pytest.mark.parametrize("body, match", [
    ("\ufeffAcmeSecret\n".encode("utf-8"), "f.txt"), ("\ufeff# note\n".encode("utf-8"), "missing or empty"),
    (b"Acme(\n", "cannot be read"), ("AcmeSecret\n".encode("utf-16"), "cannot be read"),
], ids=["bom", "bom-and-a-note", "bad-pattern", "utf-16"])
def test_a_malformed_list_of_private_names_never_reads_as_passed(repos, body, match):
    dev, _public = repos
    (dev / "docs" / "virtuoso" / "private-names.txt").write_bytes(body)
    _write(dev, "plugins/f.txt", "for AcmeSecret\n")
    _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "a malformed list")
    with pytest.raises(rp.Gate, match=match):
        rp.public_tree_files("HEAD")


@pytest.mark.parametrize("text", [None, "# only a note\n"])
def test_no_list_of_private_names_stops_the_publish(repos, text):
    dev, _public = repos
    if text is None:
        _git(dev, "rm", "-q", "docs/virtuoso/private-names.txt")
    else:
        _write(dev, "docs/virtuoso/private-names.txt", text)
        _git(dev, "add", "-A")
    _git(dev, "commit", "-q", "-m", "no names")
    with pytest.raises(rp.Gate, match="missing or empty"):
        rp.publish_release("9.9.9")


def test_public_tree_refuses_a_missing_public_path(repos):
    dev, _public = repos
    _git(dev, "rm", "-q", "docs/MIGRATION-1.4.md")
    _git(dev, "commit", "-q", "-m", "drop the migration guide")
    with pytest.raises(rp.Gate, match="docs/MIGRATION-1.4.md"):
        rp.public_tree_files("HEAD")


def test_publish_commits_the_release_tree_once_and_tags_it(repos):
    _dev, public = repos
    before = _git(public, "rev-parse", "main")
    commit = rp.publish_release("9.9.9", "test")
    assert _git(public, "rev-parse", "main") == commit != before
    assert _git(public, "rev-parse", "main~1") == before
    published = set(_git(public, "ls-tree", "-r", "--name-only", "main").splitlines())
    assert published == set(PUBLIC_FILES)
    assert _git(public, "rev-parse", "refs/tags/v9.9.9") == commit


def test_publishing_again_is_a_no_op(repos):
    _dev, public = repos
    first = rp.publish_release("9.9.9")
    assert rp.publish_release("9.9.9") == first
    assert _git(public, "rev-parse", "main") == first
    assert _git(public, "rev-parse", "refs/tags/v9.9.9") == first


def test_publish_refuses_a_tag_pointing_elsewhere(repos):
    _dev, public = repos
    before = _git(public, "rev-parse", "main")
    _git(public, "tag", "v9.9.9", before)
    with pytest.raises(rp.Gate, match="never moved"):
        rp.publish_release("9.9.9")
    assert _git(public, "rev-parse", "main") == before


def test_publish_refuses_when_origin_is_the_public_repository(repos):
    dev, public = repos
    _git(dev, "remote", "set-url", "origin", str(public))
    with pytest.raises(rp.Gate, match="origin is the public repository"):
        rp.publish_release("9.9.9")


def test_preview_pushes_nothing(repos, capsys):
    _dev, public = repos
    before = _git(public, "rev-parse", "main")
    assert rp.publish_release(None, preview=True) is None
    assert _git(public, "rev-parse", "main") == before
    assert _git(public, "tag") == ""
    out = capsys.readouterr().out
    assert "D docs/plans/x.md" in out
    assert "Virtuoso/workspace-layout.json" not in out


def test_readme_links_resolve_inside_the_public_tree():
    with open(os.path.join(rp.REPO, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    links = [link.split("#", 1)[0] for link in re.findall(r"\]\(([^)\s]+)\)", readme)]
    local = [link[2:] if link.startswith("./") else link for link in links
             if link and not re.match(r"^[a-z][a-z0-9+.-]*:", link) and not link.startswith("#")]
    outside = [link for link in local
               if not any(link == entry or link.startswith(entry + "/") for entry in rp.PUBLIC_TREE)]
    assert local, "the README links to repository files"
    assert outside == [], "README links outside the public tree: %s" % outside


def test_publish_refuses_when_head_is_not_main(repos):
    dev, public = repos
    before = _git(public, "rev-parse", "main")
    _git(dev, "checkout", "-q", "-b", "feature")
    _write(dev, "plugins/f.txt", "feature\n")
    _git(dev, "commit", "-q", "-am", "feature work")
    with pytest.raises(rp.Gate, match="HEAD is not main"):
        rp.publish_release("9.9.9")
    assert _git(public, "rev-parse", "main") == before


@pytest.fixture
def release_branch(repos, tmp_path, monkeypatch):
    """The development repository on a pushed branch ``rel``, with main left behind and
    only the git part of preflight real."""
    dev, public = repos
    origin = tmp_path / "dev-origin.git"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    _git(dev, "push", "-q", "origin", "main")
    _git(dev, "checkout", "-q", "-b", "rel")
    _write(dev, "plugins/f.txt", "for the release\n")
    _git(dev, "commit", "-q", "-am", "only on the branch")
    _git(dev, "push", "-q", "origin", "rel")
    real = rp.run

    def run(cmd, cwd=None, check=True, timeout=600):
        if cmd[0] == "git":
            return real(cmd, cwd=str(dev), check=check, timeout=timeout)
        return subprocess.CompletedProcess(cmd, 0, "All checks passed\nin sync\n1 passed\n", "")
    monkeypatch.setattr(rp, "run", run)
    monkeypatch.setattr(rp, "current_version", lambda: "9.9.8")
    return dev, public, origin


def test_a_named_branch_passes_preflight_and_is_what_gets_published(release_branch):
    _dev, public, _origin = release_branch
    rp.gate_preflight("9.9.9", branch="rel")
    rp.publish_release("9.9.9", branch="rel")
    assert _git(public, "show", "main:plugins/f.txt") == "for the release"


def test_the_bump_of_a_named_branch_leaves_main_alone(release_branch, monkeypatch):
    dev, _public, origin = release_branch
    before = _git(origin, "rev-parse", "main")
    fake = rp.run

    def run(cmd, **kwargs):
        if "bump_version.py" in " ".join(cmd):
            _write(dev, "plugins/f.txt", "9.9.9\n")
            return subprocess.CompletedProcess(cmd, 0, "All declared files in sync at 9.9.9", "")
        return fake(cmd, **kwargs)
    monkeypatch.setattr(rp, "run", run)
    monkeypatch.setattr(rp, "_expected_release_files", lambda: {"plugins/f.txt"})
    # Set so, a push that names no destination would go to main.
    _git(dev, "config", "push.default", "upstream")
    _git(dev, "branch", "-q", "--set-upstream-to", "origin/main", "rel")
    rp.do_bump_and_push("9.9.9", "test", "rel")
    assert _git(origin, "rev-parse", "main") == before == _git(dev, "rev-parse", "main")
    assert _git(origin, "rev-parse", "rel") == _git(dev, "rev-parse", "HEAD")


def test_a_named_branch_with_unpushed_work_is_refused(release_branch):
    dev, _public, _origin = release_branch
    _write(dev, "plugins/f.txt", "not pushed\n")
    _git(dev, "commit", "-q", "-am", "not pushed")
    with pytest.raises(rp.Gate, match="rel != origin/rel"):
        rp.gate_preflight("9.9.9", branch="rel")


def test_a_tag_with_the_branchs_name_does_not_stand_in_for_it(release_branch):
    dev, _public, _origin = release_branch
    _git(dev, "tag", "rel")
    _write(dev, "plugins/f.txt", "not pushed\n")
    _git(dev, "commit", "-q", "-am", "not pushed")
    _git(dev, "update-ref", "refs/heads/origin/rel", "HEAD")    # nor a branch with the remote's name
    with pytest.raises(rp.Gate, match="rel != origin/rel"):
        rp.gate_preflight("9.9.9", branch="rel")


def test_a_branch_deleted_on_origin_is_refused(release_branch):
    _dev, _public, origin = release_branch
    _git(origin, "update-ref", "-d", "refs/heads/rel")
    with pytest.raises(rp.Gate, match="origin/rel"):
        rp.gate_preflight("9.9.9", branch="rel")


def test_a_private_name_stops_a_release_before_its_bump(release_branch):
    dev, _public, _origin = release_branch
    with pytest.raises(rp.Gate, match="--notes"):
        rp.gate_preflight("9.9.9", branch="rel", notes="for AcmeSecret")
    _write(dev, "plugins/f.txt", "for AcmeSecret\n")
    _git(dev, "commit", "-q", "-am", "a name")
    _git(dev, "push", "-q", "origin", "rel")
    with pytest.raises(rp.Gate, match="plugins/f.txt:1"):
        rp.gate_preflight("9.9.9", branch="rel")


def test_the_command_line_hands_the_branch_to_every_step(monkeypatch, tmp_path, capsys):
    (tmp_path / "scripts").mkdir()
    (tmp_path / rp.WRITER_REL).write_text("", encoding="utf-8")
    seen = {}

    def preflight(target, redeploy=False, branch="main", notes="", skip_suite=False):
        seen["preflight"] = (branch, notes)
        assert skip_suite is False                          # never skipped unasked

    def bump(target, notes, branch="main"):
        seen["bump"] = branch

    def publish(target, notes="", preview=False, branch="main"):
        seen["publish"] = branch
        raise rp.Gate("stop here")
    monkeypatch.setattr(rp, "gate_preflight", preflight)
    monkeypatch.setattr(rp, "_validated_registry",
                        lambda: ({}, {"installPath": str(tmp_path), "version": "9.9.8"}))
    monkeypatch.setattr(rp, "gate_regen_diff", lambda *_a: None)
    monkeypatch.setattr(rp, "do_bump_and_push", bump)
    monkeypatch.setattr(rp, "publish_release", publish)
    monkeypatch.setattr(rp.sys, "argv", ["release.py", "9.9.9", "--branch", "rel", "--notes", "n"])
    assert rp.main() == 1
    assert seen == {"preflight": ("rel", "n"), "bump": "rel", "publish": "rel"}
    out = capsys.readouterr().out
    assert "rel IS RELEASED" in out and "9.9.9 --redeploy --branch rel" in out


def test_a_named_branch_never_pushed_is_refused(release_branch):
    dev, _public, _origin = release_branch
    _git(dev, "checkout", "-q", "-b", "local-only")
    with pytest.raises(rp.Gate, match="origin/local-only"):
        rp.gate_preflight("9.9.9", branch="local-only")


def test_a_dirty_named_branch_is_refused(release_branch):
    dev, _public, _origin = release_branch
    _write(dev, "plugins/f.txt", "dirty\n")
    with pytest.raises(rp.Gate, match="not clean"):
        rp.gate_preflight("9.9.9", branch="rel")


def test_a_named_branch_that_is_not_checked_out_is_refused(release_branch):
    dev, public, _origin = release_branch
    before = _git(public, "rev-parse", "main")
    _git(dev, "checkout", "-q", "main")
    with pytest.raises(rp.Gate, match="main is checked out"):
        rp.gate_preflight("9.9.9", branch="rel")
    with pytest.raises(rp.Gate, match="HEAD is not rel"):
        rp.publish_release("9.9.9", branch="rel")
    assert _git(public, "rev-parse", "main") == before


def test_without_the_option_main_is_still_the_release(release_branch):
    dev, public, _origin = release_branch
    with pytest.raises(rp.Gate, match="HEAD is not main"):
        rp.publish_release("9.9.9")
    _git(dev, "checkout", "-q", "main")
    rp.gate_preflight("9.9.9")
    rp.publish_release("9.9.9")
    assert _git(public, "show", "main:plugins/f.txt") == "new"


def test_remote_spellings_of_one_repository_compare_equal():
    public = rp._normalized_remote("https://github.com/gorillabrown/virtuoso")
    for spelling in ("git@github.com:gorillabrown/virtuoso.git",
                     "https://github.com/gorillabrown/virtuoso.git",
                     "https://user:token@github.com/gorillabrown/virtuoso/",
                     "ssh://git@github.com/gorillabrown/virtuoso"):
        assert rp._normalized_remote(spelling) == public, spelling
    assert rp._normalized_remote("https://github.com/gorillabrown/virtuoso-dev") != public
