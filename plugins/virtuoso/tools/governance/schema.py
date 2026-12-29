"""Versioned governance registry schema (redesign items 13-21).

Two artifacts, one authority
----------------------------
The **machine manifest** (``Virtuoso/workspace-layout.json``) holds the
structured configuration and is the only authority. The **human registry**
(``Virtuoso.Governance.Readme.md``) is a *synchronized view* of it with
protected user-extension sections. Divergence between the two produces a
diagnostic, never an automatic overwrite (item 13).

Every registry declares its own ``schemaVersion`` and the plugin range it is
compatible with (item 14), so an older plugin refuses a newer registry loudly
instead of reinterpreting it.

Authority is *declared*, never inferred from a role's name (item 6). A role
called ``sprintCatalog`` is authoritative only when the project says so.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --- versions ---------------------------------------------------------------

SCHEMA_VERSION = 2
#: Schema versions this plugin can read. Anything outside the range is refused
#: with ``SchemaVersionError`` rather than silently reinterpreted.
SUPPORTED_SCHEMA_VERSIONS = (1, 2)
#: Plugin versions a v2 registry written by this build declares compatibility with.
PLUGIN_COMPATIBILITY = ">=1.4.0 <2.0.0"

MANIFEST_RELPATH = "Virtuoso/workspace-layout.json"
README_RELPATH = "Virtuoso.Governance.Readme.md"
MARKER_RELPATH = "Virtuoso/.virtuoso"
#: Where pre-1.4 preflight vendored copies of plugin scripts into a project.
VENDORED_SCRIPTS_RELPATH = "Virtuoso/scripts"

#: Tools retired in 1.4, mapped to what replaces them. A vendored copy left in a
#: project still runs, reads the v1 ``paths`` map a v2 registry no longer carries,
#: and answers with a conventional fallback instead of failing — so its mere
#: presence is reported (see ``registry.retired_vendored_tools``).
RETIRED_VENDORED_TOOLS = {
    "prepare_closeout_files.py":  # validate-ok: names the retired tool to detect it
        "virtuoso_registry.py closeout --item <ID> --date <YYYY-MM-DD>",
    "recalc.py": None,  # validate-ok: names the retired tool to detect it
    "build_sprint_queue.py":  # validate-ok: names the retired tool to detect it
        "build_register_report.py",
}

# --- controlled vocabularies -------------------------------------------------

#: Authority classifications (item 16). ``unknown`` exists for conservative
#: migration only (item 21): it is neither writable nor authoritative.
AUTHORITIES = (
    "live",       # live operational authority
    "terminal",   # append-only terminal record
    "mirror",     # compatibility mirror, generated from a live role
    "report",     # generated report / presentation output
    "evidence",   # historical evidence (close-outs, audits)
    "archive",    # immutable archive
    "reference",  # informational reference
    "unknown",    # unclassified legacy role — not writable, not authoritative
)

MUTABILITIES = (
    "read-write",
    "append-only",
    "generated",   # written only by its registered generator
    "read-only",
    "immutable",   # hash-verified; never written by any ceremony
)

PROVIDERS = (
    "markdown",
    "csv",
    "xlsx",
    "jsonl",
    "json",
    "directory",
    "snapshot",
    "connector",
    "issue-tracker",
    "database",
    "external",
    "none",
)

#: Providers whose registration is an external identifier rather than a path.
EXTERNAL_PROVIDERS = frozenset({"connector", "issue-tracker", "database", "external"})
#: Providers whose registration is a directory.
DIRECTORY_PROVIDERS = frozenset({"directory"})

CLASSIFICATIONS = ("active", "historical", "unknown")
ORIGINS = ("authored", "generated", "unknown")
VALIDATIONS = ("exists", "markdown", "csv-headers", "xlsx", "external", "hash", "none")

#: Authority levels no ceremony may write to, whatever ``allowedWriters`` says.
NON_WRITABLE_AUTHORITIES = frozenset({"archive", "unknown"})
#: Mutability values no ceremony may write to directly.
NON_WRITABLE_MUTABILITIES = frozenset({"read-only", "immutable"})

#: Skill names earlier releases used (1.14's, and the 1.15 kickoff's), each mapped
#: straight to the current name. Every actor check reads them as the current names,
#: so a project's workspace-layout.json keeps working unedited. Removed in the next major.
#: Kept on one line: the shipped-files check allows the old kickoff name only on this line.
ACTOR_ALIASES = {"next-pointer": "next-dispatch", "dispatch-kickoff": "next-dispatch", "pointer-closeout": "dispatch-closeout"}


def canonical_actor(name: str) -> str:
    return ACTOR_ALIASES.get(name, name)


def actor_allowed(actor: str, names) -> bool:
    """Whether ``names`` (a writer list) admits ``actor``, either side by an old name."""
    return "*" in names or canonical_actor(actor) in {
        canonical_actor(n) for n in names if isinstance(n, str)}   # hand-edited JSON may hold anything

#: Prefix reserved for project-defined roles and metadata. A key under this
#: prefix is round-tripped verbatim and never relabeled or discarded by an
#: upgrade (item 18).
EXTENSION_PREFIX = "x-"


def is_extension_key(key: str) -> bool:
    return isinstance(key, str) and key.startswith(EXTENSION_PREFIX)


# --- role specification ------------------------------------------------------


@dataclass
class RoleSpec:
    """One registered role. Carries the full item-15 metadata set.

    Exactly one of ``path`` / ``external`` is set. ``presence`` is *computed* at
    read time (never stored) and is one of ``present`` / ``absent`` /
    ``external`` / ``unverifiable``.
    """

    name: str
    path: str = ""
    external: str = ""
    provider: str = "none"
    authority: str = "unknown"
    mutability: str = "read-only"
    owner: str = ""                       # owning ceremony
    allowed_writers: list[str] = field(default_factory=list)
    validation: str = "exists"
    classification: str = "unknown"
    origin: str = "unknown"
    generated_from: str = ""              # source role, for derived artifacts (item 57)
    generated_by: str = ""                # registered generator command (item 60)
    label: str = ""                       # human label for the readme view
    description: str = ""
    extra: dict = field(default_factory=dict)   # x-* metadata, round-tripped verbatim

    # computed, never persisted
    presence: str = "unverifiable"
    absolute: str = ""
    #: Whether the manifest entry this was built from carried an ``allowedWriters``
    #: key at all. An empty list and an absent key are the same answer to
    #: :meth:`writable_by`, so without this the serializer cannot tell them apart
    #: and drops an empty one — silently removing a key a project wrote on purpose.
    #: The registry already round-trips unrecognized keys verbatim (item 18); a
    #: recognized one deserves at least as much.
    declares_allowed_writers: bool = False

    # -- derived properties --------------------------------------------------

    @property
    def is_external(self) -> bool:
        return bool(self.external)

    @property
    def is_directory(self) -> bool:
        return self.provider in DIRECTORY_PROVIDERS

    @property
    def target(self) -> str:
        return self.external or self.path

    @property
    def expect(self) -> str:
        if self.is_external:
            return "external"
        if self.is_directory:
            return "directory"
        return "file"

    def writable_by(self, actor: str) -> bool:
        """Whether ``actor`` may write this role. Authority and mutability veto
        first: an archive, an unclassified legacy role, and anything read-only or
        immutable are unwritable no matter who asks."""
        if self.authority in NON_WRITABLE_AUTHORITIES:
            return False
        if self.mutability in NON_WRITABLE_MUTABILITIES:
            return False
        if not self.allowed_writers:
            return False
        return actor_allowed(actor, self.allowed_writers)

    # -- serialization -------------------------------------------------------

    def to_manifest(self) -> dict:
        data: dict = {}
        if self.external:
            data["external"] = self.external
        else:
            data["path"] = self.path
        data["provider"] = self.provider
        data["authority"] = self.authority
        data["mutability"] = self.mutability
        if self.owner:
            data["owner"] = self.owner
        if self.allowed_writers or self.declares_allowed_writers:
            data["allowedWriters"] = list(self.allowed_writers)
        data["validation"] = self.validation
        data["classification"] = self.classification
        data["origin"] = self.origin
        if self.generated_from:
            data["generatedFrom"] = self.generated_from
        if self.generated_by:
            data["generatedBy"] = self.generated_by
        if self.label:
            data["label"] = self.label
        if self.description:
            data["description"] = self.description
        for key, value in self.extra.items():
            data[key] = value
        return data

    @classmethod
    def from_manifest(cls, name: str, data) -> "RoleSpec":
        """Build a RoleSpec from a manifest entry.

        A bare string entry is a v1-shaped ``role: path`` pair; it is accepted
        here so callers can parse without a separate branch, but it lands with
        ``authority='unknown'`` — conservative migration (item 21), never a
        guess at authority from the role's name (item 6).
        """
        if isinstance(data, str):
            return cls(name=name, path=data)
        if not isinstance(data, dict):
            return cls(name=name)
        extra = {k: v for k, v in data.items() if is_extension_key(k)}
        return cls(
            name=name,
            path=str(data.get("path") or ""),
            external=str(data.get("external") or ""),
            provider=str(data.get("provider") or "none"),
            authority=str(data.get("authority") or "unknown"),
            mutability=str(data.get("mutability") or "read-only"),
            owner=str(data.get("owner") or ""),
            allowed_writers=[str(w) for w in data.get("allowedWriters", []) if isinstance(w, str)],
            declares_allowed_writers="allowedWriters" in data,
            validation=str(data.get("validation") or "exists"),
            classification=str(data.get("classification") or "unknown"),
            origin=str(data.get("origin") or "unknown"),
            generated_from=str(data.get("generatedFrom") or ""),
            generated_by=str(data.get("generatedBy") or ""),
            label=str(data.get("label") or ""),
            description=str(data.get("description") or ""),
            extra=extra,
        )


# --- the plugin's own role vocabulary ---------------------------------------
#
# These are *defaults applied at `create` time only*. They are written into the
# manifest explicitly, so authority is always something the project declares and
# can change — never something a ceremony infers at read time.

DEFAULT_ROLES: dict[str, dict] = {
    "roadmap": {
        "provider": "markdown",
        "authority": "live",
        "mutability": "read-write",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review", "next-dispatch", "mid-dispatch-decision",
                           "dispatch-closeout", "3rd-party-audit"],
        "validation": "markdown",
        "classification": "active",
        "origin": "authored",
        "label": "Roadmap / specification store",
    },
    "workRegister": {
        "provider": "csv",
        "authority": "live",
        "mutability": "read-write",
        "owner": "roadmap-review",
        # epic writes exactly one thing here: its run's epic row and the members it nests.
        "allowedWriters": ["roadmap-review", "next-dispatch", "dispatch-closeout", "epic"],
        "validation": "csv-headers",
        "classification": "active",
        "origin": "authored",
        "label": "Live work register",
    },
    "terminalLedger": {
        "provider": "markdown",
        "authority": "terminal",
        "mutability": "append-only",
        "owner": "dispatch-closeout",
        "allowedWriters": ["dispatch-closeout"],
        "validation": "markdown",
        "classification": "active",
        "origin": "authored",
        "label": "Terminal completion ledger (append-only)",
    },
    "lessons": {
        "provider": "markdown",
        "authority": "reference",
        "mutability": "append-only",
        "owner": "dispatch-closeout",
        "allowedWriters": ["dispatch-closeout", "roadmap-review", "mid-dispatch-decision",
                           "3rd-party-audit", "governance-sweep"],
        "validation": "markdown",
        "classification": "active",
        "origin": "authored",
        "label": "Lessons / retrospective",
    },
    "findings": {
        # What the sweep, an adversarial review and the agents find that is not a
        # lesson yet: one append-only document, one entry per finding, each carrying
        # a disposition that changes only by an appended record. The roadmap review
        # reads the open ones; nothing a reviewer finds lives only in a chat.
        "provider": "markdown",
        "authority": "reference",
        "mutability": "append-only",
        "owner": "governance-sweep",
        "allowedWriters": ["governance-sweep", "adversarial-review", "virtuoso",
                           "dispatch-closeout", "roadmap-review", "3rd-party-audit",
                           "preserve-session"],
        "validation": "markdown",
        "classification": "active",
        "origin": "authored",
        "label": "Findings (append-only)",
    },
    "closeOuts": {
        "provider": "directory",
        "authority": "evidence",
        "mutability": "append-only",
        "owner": "dispatch-closeout",
        # virtuoso writes the burst's close-out block and staging memos here, and
        # mid-dispatch-decision folds amendments into those staging memos.
        "allowedWriters": ["dispatch-closeout", "virtuoso", "mid-dispatch-decision"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Close-outs (directory)",
    },
    "issues": {
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "owner": "mid-dispatch-decision",
        "allowedWriters": ["mid-dispatch-decision", "next-dispatch", "dispatch-closeout",
                           "roadmap-review", "virtuoso", "preserve-session"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Issues (directory)",
    },
    "roadmapReviews": {
        "provider": "directory",
        "authority": "report",
        "mutability": "read-write",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review", "roadmap-status"],
        "validation": "exists",
        "classification": "active",
        "origin": "generated",
        "label": "Roadmap reviews (directory)",
    },
    "outsideAudits": {
        "provider": "directory",
        "authority": "evidence",
        "mutability": "append-only",
        "owner": "3rd-party-audit",
        "allowedWriters": ["3rd-party-audit"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Outside audits (directory)",
    },
    "reference": {
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "owner": "",
        "allowedWriters": [],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Reference (directory)",
    },
    "overlays": {
        # Project-owned additions to shipped skills and agents, addressed by
        # mirroring the shipped file's own relative path. Registered read-only
        # with no writers, so the guard that already refuses writes to a
        # read-only role refuses these too — the plugin reads a project's
        # overlays and never edits them. Deliberately absent from
        # CREATE_ROLE_ORDER: a project that has not asked for overlays must not
        # be handed an empty directory it never wanted.
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-only",
        "allowedWriters": [],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Project overlays (read-only; mirrors shipped skill/agent paths)",
    },
    "epics": {
        # One directory holding every epic packet (`<yyyy-mm-dd>-<slug>/`). Opt-in,
        # like overlays: a project registers it when it runs its first epic, so
        # `create` lays down no directory nobody asked for — and the epic skill
        # resolves it here, never at a conventional path.
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "owner": "epic",
        "allowedWriters": ["epic"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Epic packets (directory)",
    },
    "holdingBay": {
        # Ad hoc plans between `storyboard`/`write-plan` and the next roadmap review:
        # one `<yyyy-mm-dd>-<slug>.md` file per piece of work, its trail moved only
        # through `virtuoso_registry holding --record`. Neither ad hoc ceremony
        # touches the roadmap or the register; `virtuoso`, the only skill that
        # executes, records the run; `roadmap-review` absorbs or withdraws every
        # open entry. Opt-in, like epics: registered on first ad hoc use.
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "owner": "write-plan",
        "allowedWriters": ["storyboard", "write-plan", "virtuoso", "dispatch-closeout",
                           "roadmap-review", "preserve-session"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Holding bay — ad hoc plans awaiting roadmap review (directory)",
    },
    "sessionRecords": {
        # One dated record per cleared session: every item it kept, where each went,
        # and what it dropped. `preserve-session` writes one, verified, before it says
        # a session is safe to clear; a later session finds its context from here.
        # Opt-in: registered on first use.
        "provider": "directory",
        "authority": "reference",
        "mutability": "append-only",
        "owner": "preserve-session",
        "allowedWriters": ["preserve-session", "governance-sweep"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Session records — what each cleared session kept, and where (directory)",
    },
    "changeLedger": {
        # When each change took effect, one JSON line per change, never rewritten (an undo
        # is its own line): the split point `results` puts the runs after a change against
        # the runs before it. A ceremony that records a change by hand is a writer; a line
        # written automatically rides on the operation that caused it (policy-set, a lesson
        # status), which was authorized on its own role, in the same transaction. Its
        # authority is evidence, like the close-outs: `live` belongs to the one work register.
        "provider": "jsonl",
        "authority": "evidence",
        "mutability": "append-only",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review", "dispatch-closeout", "project-profile"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Change ledger — when each change took effect (append-only)",
    },
    "guardLog": {
        # The receipts the cost guards kept for a dispatch (holds, and held steps sent
        # again), copied in by dispatch-closeout from ~/.virtuoso/guard/receipts.jsonl:
        # hooks never write a project file. Opt-in; without it, project guard figures are
        # not computable, naming it.
        "provider": "jsonl",
        "authority": "evidence",
        "mutability": "append-only",
        "owner": "dispatch-closeout",
        "allowedWriters": ["dispatch-closeout"],
        "validation": "exists",
        "classification": "active",
        "origin": "generated",
        "label": "Guard receipts, copied at close-out (append-only)",
    },
    "questionLog": {
        # What the catfish asked, what was decided and what came of it: one JSON line per
        # event, checked and stamped by `questions`, never rewritten. The catfish is its only
        # writer and never decides. Opt-in; without it the log is a file outside the project.
        "provider": "jsonl",
        "authority": "evidence",
        "mutability": "append-only",
        "owner": "catfish",
        "allowedWriters": ["catfish"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Question log — the catfish's questions, answers and results (append-only)",
    },
    "board": {
        # The interactive roadmap board: one self-contained page (Dashboard, Roadmap,
        # Completed) regenerated from the register, the ledger and the roadmap by every
        # ceremony that changes them. A build output, never a source. Opt-in: the first
        # roadmap review registers it (`generate_board --create`).
        "provider": "none",
        "authority": "report",
        "mutability": "generated",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review", "dispatch-closeout", "next-dispatch"],
        "validation": "exists",
        "classification": "active",
        "origin": "generated",
        "generatedFrom": "workRegister",
        "generatedBy": "generate_board",
        "label": "Roadmap board (generated page)",
    },
    "boardComments": {
        # Row comments people leave on the board, saved or exported from the page: the
        # durable copy the generator embeds and roadmap-review B.3 reads. Written by
        # people and impossible to rebuild, so it is committed.
        "provider": "json",
        "authority": "reference",
        "mutability": "read-write",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review"],
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Roadmap board comments",
    },
    "governance": {
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Governance documents (directory)",
    },
    "operational": {
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Operational documents (directory)",
    },
    "temp": {
        "provider": "directory",
        "authority": "reference",
        "mutability": "read-write",
        "validation": "exists",
        "classification": "active",
        "origin": "authored",
        "label": "Temp (directory)",
    },
    "workflowReference": {
        "provider": "markdown",
        "authority": "reference",
        "mutability": "read-write",
        "validation": "markdown",
        "classification": "active",
        "origin": "authored",
        "label": "Workflow reference",
    },
    "sprintQueue": {
        "provider": "xlsx",
        "authority": "report",
        "mutability": "generated",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review"],
        "validation": "xlsx",
        "classification": "active",
        "origin": "generated",
        "generatedFrom": "workRegister",
        "generatedBy": "build_register_report",
        "label": "Sprint queue workbook (generated report)",
    },
    "sprintCatalog": {
        # Legacy compatibility export. NOT authoritative by default (item 6/25):
        # a project that wants the CSV to be the live register registers it as
        # `workRegister` instead.
        "provider": "csv",
        "authority": "mirror",
        "mutability": "generated",
        "owner": "roadmap-review",
        "allowedWriters": ["roadmap-review"],
        "validation": "csv-headers",
        "classification": "active",
        "origin": "generated",
        "generatedFrom": "workRegister",
        "label": "Sprint catalog (compatibility export)",
    },
}

#: Roles created by ``create`` on a brand-new workspace, in readme order.
#:
#: ``overlays``, ``epics``, ``holdingBay``, ``sessionRecords``, ``questionLog``, ``board``
#: and ``boardComments`` are deliberately not here. Each is opt-in: a
#: project registers it when it first has something to put there, and until then `create`
#: lays down no empty directory for it. Leaving a role out of this tuple is how the plugin says
#: "supported, not assumed".
CREATE_ROLE_ORDER = (
    "roadmap",
    "workRegister",
    "terminalLedger",
    "lessons",
    "findings",
    "changeLedger",
    "closeOuts",
    "issues",
    "roadmapReviews",
    "outsideAudits",
    "reference",
    "governance",
    "operational",
    "temp",
    "workflowReference",
)

#: v1 manifest keys that were *structural* rather than document roles.
V1_STRUCTURAL_KEYS = frozenset(
    {"governance", "operational", "temp", "outsideAudits", "reference", "scripts",
     "governanceReadme", "roadmapReviews", "closeOuts", "issues"}
)


def default_role(name: str) -> dict:
    """The declared default metadata for a known role, or a conservative
    unknown-role skeleton. Never guesses authority from the name (item 6)."""
    base = DEFAULT_ROLES.get(name)
    if base is None:
        return {
            "provider": "none",
            "authority": "unknown",
            "mutability": "read-only",
            "validation": "exists",
            "classification": "unknown",
            "origin": "unknown",
        }
    return dict(base)
