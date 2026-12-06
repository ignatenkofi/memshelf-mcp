"""``memshelf`` CLI — the portability surface for hosts without MCP.

Anything that can run a shell command can drive the shelf: ``init``,
``shelve``, ``recall``, ``index``, ``search``, ``stats``, ``advise``,
``rebuild``, ``rollup``, ``purge``, ``resolve``, ``doctor``, ``lint-digest``,
and the archive-reuse views (#18): ``tags``, ``graph``, ``retro``, ``fork``,
``mirror``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from pydantic import ValidationError

from memshelf_mcp import __version__
from memshelf_mcp.core import reuse, semantic
from memshelf_mcp.core.advisor import DEFAULT_BUDGET_TOKENS, STALE_AFTER_TURNS
from memshelf_mcp.core.archive import ArchiveError
from memshelf_mcp.core.doctor import DERIVED_STALE_AFTER_HOURS
from memshelf_mcp.core.episode import APPROX_TOKENS_SOURCES, EpisodeError
from memshelf_mcp.core.gitsync import DirtyShelfError, PushRejectedError, SyncDivergedError
from memshelf_mcp.core.importer import TranscriptError
from memshelf_mcp.core.init import InitError
from memshelf_mcp.core.recall import EpisodeNotFound, search
from memshelf_mcp.core.shelve import (
    AmendTargetMissing,
    DigestContractError,
    EpisodeExists,
    EpisodePathBlocked,
    SlugContractError,
)
from memshelf_mcp.core.stats import CONTEXT_WINDOW_ENV, DEFAULT_CONTEXT_WINDOW
from memshelf_mcp.tools import (
    SHELF_PATH_ENV,
    AdviseInput,
    DoctorInput,
    ImportInput,
    IndexInput,
    InitInput,
    LintDigestInput,
    OccupantInput,
    PruneSplitsInput,
    PurgeInput,
    RebuildInput,
    RecallInput,
    ResolveInput,
    RollupInput,
    SearchInput,
    ShelveInput,
    StatsInput,
    SyncInput,
    default_shelf_path,
    run_advise,
    run_doctor,
    run_import,
    run_index,
    run_init,
    run_lint_digest,
    run_prune_splits,
    run_purge,
    run_rebuild,
    run_recall,
    run_resolve,
    run_rollup,
    run_search,
    run_shelve,
    run_stats,
    run_sync,
)

_SHELF_HELP = (
    "Path to the shelf. Optional: falls back to $MEMSHELF_SHELF_PATH when omitted; "
    "an explicit path always wins over it."
)


def _resolve_shelf(value: str | None) -> str | None:
    """Fill an omitted ``--shelf`` from ``$MEMSHELF_SHELF_PATH``, and say when it did.

    One resolver for every subcommand, reading the variable through
    ``tools.default_shelf_path()`` — the same function the MCP inputs use. The
    variable was honoured by the tools and ignored here, which reads as a bug to
    whoever sets it and then tries the CLI (#86), and the CLI is the surface most
    likely to be scripted around.

    The note on stderr is what makes honouring it safe: an implicit shelf in a
    script is a footgun exactly when it is silent. stderr rather than stdout,
    because these commands print JSON that gets piped.
    """
    if value:
        return value
    resolved = default_shelf_path()
    if not resolved:
        return None
    print(f"memshelf: shelf from ${SHELF_PATH_ENV}: {resolved}", file=sys.stderr)
    return resolved


def _parse_sections(items: list[str]) -> dict[str, str]:
    sections: dict[str, str] = {}
    for item in items:
        name, sep, body = item.partition("=")
        if not sep:
            raise SystemExit(f"--section must be NAME=BODY, got {item!r}")
        sections[name.strip()] = body
    return sections


def _cmd_shelve(args: argparse.Namespace) -> int:
    params = ShelveInput(
        shelf_path=args.shelf,
        slug=args.slug,
        kind=args.kind,
        digest=args.digest,
        sections=_parse_sections(args.section),
        display_title=args.display_title,
        description=args.description,
        tags=args.tag,
        span=args.span,
        session=args.session,
        approx_tokens=args.approx_tokens,
        approx_tokens_source=args.approx_tokens_source,
        mode=args.mode,
        notes=args.notes,
        retain_until=args.retain_until,
        date=args.date,
        autocommit=not args.no_commit,
        amend=args.amend,
        sync=not args.no_sync,
        push=args.push,
        publish=args.publish,
        await_render_s=args.await_render,
    )
    try:
        result = run_shelve(params)
    except (
        DigestContractError,
        SlugContractError,
        EpisodeError,
        AmendTargetMissing,
        EpisodeExists,
        EpisodePathBlocked,
        DirtyShelfError,
        SyncDivergedError,
        PushRejectedError,
    ) as exc:
        # Expected, actionable failures: print the fix to stderr, exit non-zero.
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    try:
        result = run_sync(SyncInput(shelf_path=args.shelf))
    except (DirtyShelfError, SyncDivergedError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _cmd_lint_digest(args: argparse.Namespace) -> int:
    if args.digest_file:
        digest = Path(args.digest_file).expanduser().read_text(encoding="utf-8")
    elif args.digest is not None:
        digest = args.digest
    else:
        digest = sys.stdin.read()
    result = run_lint_digest(LintDigestInput(digest=digest, strict=args.strict))
    print(result["report"])
    return 0 if result["passed"] else 1


def _cmd_recall(args: argparse.Namespace) -> int:
    params = RecallInput(
        shelf_path=args.shelf,
        episode_id=args.id,
        section=args.section,
        max_bytes=args.max_bytes,
        log=args.log,
    )
    try:
        result = run_recall(params)
    except (EpisodeNotFound, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(result["content"])
    if "summary" in result:
        # stdout stays pipeable content; the savings note goes to stderr.
        print(result["summary"], file=sys.stderr)
    return 0


def _cmd_index(args: argparse.Namespace) -> int:
    try:
        result = run_index(IndexInput(shelf_path=args.shelf))
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(result["index"])
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    result = run_search(
        SearchInput(shelf_path=args.shelf, query=args.query, max_results=args.max_results)
    )
    for hit in result["hits"]:
        print(f"{hit['address']}\t{hit['score']}\t{hit['snippet']}")
    return 0


def _cmd_stats(args: argparse.Namespace) -> int:
    if args.chart:
        from memshelf_mcp.core.chart import write_chart

        rel = write_chart(args.shelf)
        if rel is None:
            print("no ledger rows yet — nothing to chart", file=sys.stderr)
            return 1
        print(rel)
        return 0
    result = run_stats(StatsInput(shelf_path=args.shelf, context_window=args.context_window))
    if args.banner:
        print(result["banner"])
        return 0
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _parse_occupant(item: str) -> OccupantInput:
    """Parse ``LABEL=TOKENS[,closed][,idle=N][,kind=K][,episode=ID]``.

    One repeatable flag rather than five parallel ones: the whole occupant has
    to survive as a single quoted shell argument, since a caller assembles
    these by hand while its context is already full.
    """
    label, sep, rest = item.partition("=")
    if not sep or not rest.strip():
        raise SystemExit(f"--occupant must be LABEL=TOKENS[,attr...], got {item!r}")
    parts = [p.strip() for p in rest.split(",")]
    try:
        fields: dict = {"label": label.strip(), "approx_tokens": int(parts[0])}
    except ValueError:
        raise SystemExit(f"--occupant {item!r}: {parts[0]!r} is not a token count") from None
    for attr in parts[1:]:
        if not attr:
            continue
        key, eq, value = attr.partition("=")
        if not eq:
            fields["state"] = key  # bare word: live | closed | unknown
        elif key == "idle":
            try:
                fields["idle_turns"] = int(value)
            except ValueError:
                raise SystemExit(f"--occupant {item!r}: idle={value!r} is not a number") from None
        elif key == "kind":
            fields["kind"] = value
        elif key == "episode":
            fields["episode_id"] = value
        else:
            raise SystemExit(f"--occupant {item!r}: unknown attribute {key!r}")
    try:
        return OccupantInput(**fields)
    except ValidationError as exc:
        raise SystemExit(f"--occupant {item!r}: {exc.errors()[0]['msg']}") from None


def _load_occupants_json(path: str) -> list[OccupantInput]:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"--occupants-json: {exc}") from None
    if not isinstance(data, list):
        raise SystemExit("--occupants-json must hold a JSON list of occupant objects")
    try:
        return [OccupantInput(**item) for item in data]
    except (ValidationError, TypeError) as exc:
        raise SystemExit(f"--occupants-json: {exc}") from None


def _cmd_advise(args: argparse.Namespace) -> int:
    occupants = [_parse_occupant(item) for item in args.occupant]
    if args.occupants_json:
        occupants += _load_occupants_json(args.occupants_json)
    result = run_advise(
        AdviseInput(
            shelf_path=args.shelf,
            occupants=occupants,
            budget_tokens=args.budget,
            stale_after_turns=args.stale_after,
            include_memory_overhead=not args.exclude_self,
        )
    )
    if args.summary:
        print(result["summary"])
        return 0
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    try:
        result = run_init(
            InitInput(
                shelf_path=args.shelf, name=args.name, storage=args.storage, remote=args.remote
            )
        )
    except InitError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _cmd_freshness(args: argparse.Namespace) -> int:
    from memshelf_mcp.core.freshness import main as freshness_main

    return freshness_main([args.repo] if args.repo else [])


def _cmd_doctor(args: argparse.Namespace) -> int:
    result = run_doctor(
        DoctorInput(
            shelf_path=args.shelf,
            check_remote=args.check_remote,
            derived_stale_after_hours=args.derived_stale_hours,
        )
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["errors"] == 0 else 1  # non-zero on errors, for CI / hooks


def _cmd_resolve(args: argparse.Namespace) -> int:
    result = run_resolve(ResolveInput(shelf_path=args.shelf, commit=args.commit))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["in_merge"] and not result["committed"] and not result["unresolved"]:
        print("merge resolved and staged — `git commit` completes it", file=sys.stderr)
    return 0 if result["status"] == "ok" else 1


def _cmd_rebuild(args: argparse.Namespace) -> int:
    result = run_rebuild(RebuildInput(shelf_path=args.shelf, check=args.check, adopt=args.adopt))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.check and result["drifted"]:
        print(
            "derived files diverge from the episodes: "
            + ", ".join(result["drifted"])
            + "\nrun `memshelf rebuild --shelf ...` on main (the bot does this)",
            file=sys.stderr,
        )
    return 0 if result["ok"] else 1


def _cmd_rollup(args: argparse.Namespace) -> int:
    try:
        result = run_rollup(
            RollupInput(
                shelf_path=args.shelf,
                slug=args.slug,
                digest=args.digest,
                until=args.until,
                episode_ids=args.episode,
                display_title=args.display_title,
                sections=_parse_sections(args.section),
                date=args.date,
            )
        )
    except (ArchiveError, EpisodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def _cmd_purge(args: argparse.Namespace) -> int:
    result = run_purge(PurgeInput(shelf_path=args.shelf, apply=args.apply, today=args.today))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["expired"] and not result["applied"]:
        print("dry run — re-run with --apply to delete", file=sys.stderr)
    return 0 if result["ok"] else 1


def _cmd_prune_splits(args: argparse.Namespace) -> int:
    result = run_prune_splits(PruneSplitsInput(shelf_path=args.shelf, apply=args.apply))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["local"] and not result["applied"]:
        print("dry run — re-run with --apply to delete", file=sys.stderr)
    if result["tracked"]:
        print(
            "left alone (git tracks them, so every checkout has them): "
            + ", ".join(result["tracked"]),
            file=sys.stderr,
        )
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    params = ImportInput(
        method=args.method,
        path=args.path,
        format=args.format,
        markers=args.marker,
        limit=args.limit,
        select=args.select,
        out=args.out,
    )
    try:
        result = run_import(params)
    except (TranscriptError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _emit(text: str, out: str | None) -> int:
    """Print, or write to ``--out`` and say where (on stderr, stdout stays pipeable)."""
    if out:
        path = Path(out).expanduser()
        path.write_text(text, encoding="utf-8")
        print(f"memshelf: wrote {path}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def _cmd_tags(args: argparse.Namespace) -> int:
    report = reuse.tags(args.shelf)
    if args.json:
        print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
        return 0
    for tag, ids in report.tags.items():
        print(f"{tag}\t{len(ids)}\t{' '.join(ids)}")
    if report.untagged:
        print(f"(untagged)\t{len(report.untagged)}\t{' '.join(report.untagged)}")
    return 0


def _cmd_graph(args: argparse.Namespace) -> int:
    g = reuse.graph(args.shelf, section=args.section)
    text = (
        g.to_json() + "\n" if args.format == "json" else g.to_mermaid(connected_only=not args.all)
    )
    return _emit(text, args.out)


def _cmd_retro(args: argparse.Namespace) -> int:
    try:
        text = reuse.retro(args.shelf, args.quarter or reuse.quarter_of())
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return _emit(text, args.out)


def _cmd_fork(args: argparse.Namespace) -> int:
    try:
        text = reuse.fork(
            args.shelf, args.episode, sections=args.section or None, with_index=not args.no_index
        )
    except (EpisodeNotFound, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return _emit(text, args.out)


def _cmd_mirror(args: argparse.Namespace) -> int:
    try:
        text = reuse.mirror(args.shelf, episode_ids=args.episode, include_all=args.all)
    except (EpisodeNotFound, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return _emit(text, args.out)


def _cmd_semantic(args: argparse.Namespace) -> int:
    try:
        if args.action == "build":
            report = semantic.build(args.shelf, force=args.force).as_dict()
        elif args.action == "drop":
            report = {
                "dropped": semantic.drop(args.shelf),
                "path": str(semantic.index_path(args.shelf)),
            }
        else:
            report = semantic.status(args.shelf)
    except semantic.SemanticError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def _read_bench_queries(path: str) -> list[tuple[str, str]]:
    """``query<TAB>expected`` per line; ``#`` comments and blanks skipped."""
    pairs: list[tuple[str, str]] = []
    for raw in Path(path).expanduser().read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        query, sep, expected = line.partition("\t")
        if not sep or not expected.strip():
            raise SystemExit(f"search-bench: expected 'query<TAB>expected-id' but got {line!r}")
        pairs.append((query.strip(), expected.strip()))
    return pairs


def _cmd_search_bench(args: argparse.Namespace) -> int:
    """hit@1 / hit@k / MRR for grep alone vs the hybrid, on a hand-written query set.

    The query set stays outside the repo on purpose: it names episodes of a
    private shelf. The numbers are what travel (ROADMAP M3 exit criterion).
    """
    pairs = _read_bench_queries(args.queries)
    if not pairs:
        print("search-bench: no queries", file=sys.stderr)
        return 2
    modes = [("grep", False), ("hybrid", True)]
    results: dict[str, dict] = {}
    for label, flag in modes:
        ranks: list[int | None] = []
        misses: list[str] = []
        for query, expected in pairs:
            try:
                found = search(args.shelf, query, max_results=args.k, semantic=flag)
            except semantic.SemanticError as exc:
                print(f"search-bench: {label}: {exc}", file=sys.stderr)
                return 1
            rank = next((i for i, h in enumerate(found, start=1) if expected in h.address), None)
            ranks.append(rank)
            if rank is None:
                misses.append(query)
        n = len(pairs)
        results[label] = {
            "hit@1": sum(1 for r in ranks if r == 1) / n,
            f"hit@{args.k}": sum(1 for r in ranks if r is not None) / n,
            "mrr": sum(1 / r for r in ranks if r) / n,
            "misses": misses,
        }
    print(f"queries: {len(pairs)}  k: {args.k}")
    print(f"{'mode':8}{'hit@1':>8}{f'hit@{args.k}':>8}{'mrr':>8}{'misses':>8}")
    for label, r in results.items():
        print(
            f"{label:8}{r['hit@1']:>8.2f}{r[f'hit@{args.k}']:>8.2f}{r['mrr']:>8.2f}"
            f"{len(r['misses']):>8}"
        )
    if args.verbose:
        for label, r in results.items():
            for query in r["misses"]:
                print(f"miss[{label}]\t{query}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="memshelf", description="Working-memory shelf CLI.")
    parser.add_argument("--version", action="version", version=f"memshelf {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sh = sub.add_parser("shelve", help="Shelve one episode to the shelf.")
    sh.add_argument("--shelf", help=_SHELF_HELP)
    sh.add_argument("--slug", required=True, help="Latin date-prefixed id, e.g. 2026-07-22-topic.")
    sh.add_argument("--kind", required=True, choices=["topic", "research", "session"])
    sh.add_argument("--digest", required=True, help="The <=120-word digest.")
    sh.add_argument(
        "--section",
        action="append",
        default=[],
        metavar="NAME=BODY",
        help="An H2 section; repeatable, e.g. --section 'Decisions=...'.",
    )
    sh.add_argument("--display-title", help="Free-form INDEX title (defaults to slug).")
    sh.add_argument("--description")
    sh.add_argument("--tag", action="append", default=[], help="A tag; repeatable.")
    sh.add_argument(
        "--span",
        help="When the work happened, YYYY-MM-DD or A..B (defaults to --date; on "
        "--amend without --date, to the existing episode's own span; #170).",
    )
    sh.add_argument("--session")
    sh.add_argument(
        "--approx-tokens",
        type=int,
        default=None,
        help="Rough in-window size in tokens (an estimate is fine). Omit when "
        "nothing was measured — the episode records approx_tokens_source: "
        "unmeasured instead of a silent 0 (#113).",
    )
    sh.add_argument(
        "--approx-tokens-source",
        choices=list(APPROX_TOKENS_SOURCES),
        default=None,
        help="Where the number came from (#79); default for any passed number is "
        "'estimate'. 'unmeasured' (no number, or 0) is what an episode shelved "
        "without a number carries, so --amend can pass it back (#205).",
    )
    sh.add_argument("--mode", choices=["live", "import"], default="live")
    sh.add_argument("--notes", default="")
    sh.add_argument(
        "--retain-until",
        help="ISO date after which `memshelf purge` drops this episode (opt-in).",
    )
    sh.add_argument(
        "--date",
        help="YYYY-MM-DD; always wins. Omitted: --amend keeps the existing episode's "
        "own date, a new dated slug takes it from its YYYY-MM-DD- prefix, and only "
        "an undated slug falls back to today (#170).",
    )
    sh.add_argument("--no-commit", action="store_true", help="Skip the auto-commit.")
    sh.add_argument(
        "--no-sync",
        action="store_true",
        help="Skip the fetch + fast-forward preflight (#108). Default: sync before "
        "writing; a dirty tracked tree or a diverged branch refuses the shelve.",
    )
    sh.add_argument(
        "--push",
        action="store_true",
        help="Push after the commit; on a rejection, rebase and retry exactly once "
        "(#108). The report then names the post-push sha. Refused on a branch whose "
        "upstream has another name (claude/x tracking origin/main): there, "
        "git push -u origin HEAD or --publish.",
    )
    sh.add_argument(
        "--publish",
        action="store_true",
        help="Publish the shelve commit to origin as a NEW branch shelve/<slug> and "
        "print a one-click compare link (#118) — for shelves whose main requires a "
        "PR. Exclusive with --push; the checkout never switches branches.",
    )
    sh.add_argument(
        "--await-render",
        type=float,
        default=None,
        metavar="SECONDS",
        help="After --push: wait up to SECONDS for the shelf bot's render and "
        "fast-forward onto it (#157). Default: 60 when the shelf has the "
        "shelf-derived bot and the push left derived files out of date; 0 = never.",
    )
    sh.add_argument(
        "--amend",
        action="store_true",
        help="Rewrite an episode already on the shelf under the same slug: redaction "
        "and the digest contract re-run, and only the episode file is written and "
        "committed — derived files are rendered by `memshelf rebuild` or the shelf "
        "bot. Fails if the slug is not there. A --description passed back unchanged "
        "(whitespace aside) is kept as stored, and the sections keep the episode's "
        "order (#205).",
    )
    sh.set_defaults(func=_cmd_shelve)

    sy = sub.add_parser(
        "sync",
        help="Fetch and fast-forward the shelf clone to its remote (#157).",
    )
    sy.add_argument("--shelf", help=_SHELF_HELP)
    sy.set_defaults(func=_cmd_sync)

    ld = sub.add_parser(
        "lint-digest",
        help="Check a digest against the contract without writing anything.",
    )
    ld.add_argument("--digest", help="The digest text. Omit both to read stdin.")
    ld.add_argument("--digest-file", help="Read the digest from this file.")
    ld.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero on warnings too (default: only errors fail).",
    )
    ld.set_defaults(func=_cmd_lint_digest)

    rc = sub.add_parser("recall", help="Recall an episode, or one section of it.")
    rc.add_argument("--shelf", help=_SHELF_HELP)
    rc.add_argument("--id", required=True, help="Episode id / slug.")
    rc.add_argument("--section", help="Fetch only this H2 section (e.g. Decisions).")
    rc.add_argument("--max-bytes", type=int, default=100_000)
    rc.add_argument(
        "--log",
        action="store_true",
        default=True,
        help="Log this recall to recall-log.tsv (feeds realized-economy stats). "
        "On by default (#112).",
    )
    rc.add_argument(
        "--no-log",
        dest="log",
        action="store_false",
        help="Read without appending to recall-log.tsv.",
    )
    rc.set_defaults(func=_cmd_recall)

    ix = sub.add_parser("index", help="Print the shelf INDEX.")
    ix.add_argument("--shelf", help=_SHELF_HELP)
    ix.set_defaults(func=_cmd_index)

    se = sub.add_parser("search", help="Grep the shelf for episodes.")
    se.add_argument("--shelf", help=_SHELF_HELP)
    se.add_argument("--query", required=True, help="Space-separated tokens (all must match).")
    se.add_argument("--max-results", type=int, default=10)
    se.set_defaults(func=_cmd_search)

    st = sub.add_parser("stats", help="Token accounting for the shelf.")
    st.add_argument("--shelf", help=_SHELF_HELP)
    st.add_argument("--banner", action="store_true", help="Print the one-line summary only.")
    st.add_argument(
        "--chart", action="store_true", help="(Re)draw stats.svg at the shelf root and exit."
    )
    st.add_argument(
        "--context-window",
        type=int,
        default=None,
        help="Context window in tokens: the per-episode cap on claimed mass (#110). "
        f"Defaults to ${CONTEXT_WINDOW_ENV}, then to {DEFAULT_CONTEXT_WINDOW:,} — the "
        "standard window of the clients this shelf is written for.",
    )
    st.set_defaults(func=_cmd_stats)

    ad = sub.add_parser(
        "advise",
        help="Where the context window went, and what could be put down (proposals only).",
    )
    ad.add_argument("--shelf", help=_SHELF_HELP)
    ad.add_argument(
        "--occupant",
        action="append",
        default=[],
        metavar="SPEC",
        help="LABEL=TOKENS[,live|closed][,idle=N][,kind=K][,episode=ID]; repeatable. "
        "Example: --occupant 'auth refactor=30000,closed'. Without occupants you get "
        "the shelf side only.",
    )
    ad.add_argument(
        "--occupants-json",
        metavar="PATH",
        help="JSON list of occupant objects ('-' reads stdin); the full form of --occupant.",
    )
    ad.add_argument(
        "--budget",
        type=int,
        default=DEFAULT_BUDGET_TOKENS,
        help=f"Your context window in tokens (default {DEFAULT_BUDGET_TOKENS}).",
    )
    ad.add_argument(
        "--stale-after",
        type=int,
        default=STALE_AFTER_TURNS,
        help="Turns of silence after which an occupant of unstated state counts as stale.",
    )
    ad.add_argument(
        "--exclude-self",
        action="store_true",
        help="Don't count memshelf's own standing cost (INDEX + digests) as an occupant.",
    )
    ad.add_argument("--summary", action="store_true", help="Print the one-line summary only.")
    ad.set_defaults(func=_cmd_advise)

    it = sub.add_parser("init", help="Bootstrap a memory shelf (idempotent).")
    it.add_argument("--shelf", help=_SHELF_HELP)
    it.add_argument("--name", default="Memory shelf")
    it.add_argument("--storage", choices=["plain", "git-local", "git-remote"], default="git-local")
    it.add_argument("--remote", help="Remote URL (git-remote mode only; private repos).")
    it.set_defaults(func=_cmd_init)

    rv = sub.add_parser(
        "resolve",
        help="Resolve multi-writer merge conflicts: union appends, rebuild derived, doctor.",
    )
    rv.add_argument("--shelf", help=_SHELF_HELP)
    rv.add_argument(
        "--commit",
        action="store_true",
        help="Commit the resolution (inside a merge: completes the merge).",
    )
    rv.set_defaults(func=_cmd_resolve)

    dc = sub.add_parser("doctor", help="Check shelf integrity (exit 1 on errors).")
    dc.add_argument("--shelf", help=_SHELF_HELP)
    dc.add_argument(
        "--check-remote",
        action="store_true",
        help="Probe git remotes; fail on a publicly visible one (needs network).",
    )
    dc.add_argument(
        "--derived-stale-hours",
        type=float,
        default=DERIVED_STALE_AFTER_HOURS,
        help="Hours the derived layer may go unrewritten with uncounted episodes "
        "before `derived-stale` fires (default %(default)s; #89). A shelf whose "
        "renderer normally answers in minutes should pick a much shorter one.",
    )
    dc.set_defaults(func=_cmd_doctor)

    fr = sub.add_parser(
        "freshness",
        help="Probe installed consumers (pipx, Desktop extension) against the working "
        "tree: which code actually answers calls, and is anything merged but "
        "unreleased (#125). The deliberate-ask side of the doctor freshness findings.",
    )
    fr.add_argument(
        "repo",
        nargs="?",
        default=None,
        help="memshelf-mcp checkout to compare against (default: cwd).",
    )
    fr.set_defaults(func=_cmd_freshness)

    rb = sub.add_parser(
        "rebuild",
        help="Regenerate derived files (ledger/INDEX/.meta/stats) from the episodes.",
    )
    rb.add_argument("--shelf", help=_SHELF_HELP)
    rb.add_argument(
        "--check",
        action="store_true",
        help="Verify only: write nothing, exit 1 if any derived file has drifted. "
        "This is what a shelf's PR guard runs.",
    )
    rb.add_argument(
        "--adopt",
        action="store_true",
        help="One-shot migration for a pre-#58 shelf: copy date/notes/display title "
        "out of ledger.tsv and .meta.json into the episodes before regenerating.",
    )
    rb.set_defaults(func=_cmd_rebuild)

    ru = sub.add_parser(
        "rollup",
        help="Collapse a period into one digest-of-digests; originals move to archive/.",
    )
    ru.add_argument("--shelf", help=_SHELF_HELP)
    ru.add_argument("--slug", required=True, help="Latin slug/id of the rollup episode.")
    ru.add_argument(
        "--digest",
        required=True,
        help="Your synthesis of the period — the tool does not write it for you.",
    )
    ru.add_argument("--until", help="Archive every episode dated on or before this ISO date.")
    ru.add_argument(
        "--episode",
        action="append",
        default=[],
        help="Explicit episode id to archive (repeatable); alternative to --until.",
    )
    ru.add_argument("--display-title", help="Free-form INDEX title for the rollup.")
    ru.add_argument(
        "--section", action="append", default=[], metavar="NAME=BODY", help="Extra H2 section."
    )
    ru.add_argument("--date", help="Rollup date (default: today).")
    ru.set_defaults(func=_cmd_rollup)

    pu = sub.add_parser("purge", help="Delete episodes whose retain_until has passed.")
    pu.add_argument("--shelf", help=_SHELF_HELP)
    pu.add_argument("--apply", action="store_true", help="Actually delete (default: dry run).")
    pu.add_argument("--today", help="Treat this ISO date as today.")
    pu.set_defaults(func=_cmd_purge)

    ps = sub.add_parser(
        "prune-splits",
        help="Remove H2 split directories git does not track (migration for #109).",
    )
    ps.add_argument("--shelf", help=_SHELF_HELP)
    ps.add_argument("--apply", action="store_true", help="Actually delete (default: dry run).")
    ps.set_defaults(func=_cmd_prune_splits)

    im = sub.add_parser("import", help="Prepare an exported transcript for shelving.")
    im.add_argument("method", choices=["discover", "extract"])
    im.add_argument("--path", required=True, help="Path to the transcript file.")
    im.add_argument(
        "--format", choices=["auto", "claude-json", "claude-code-jsonl"], default="auto"
    )
    im.add_argument(
        "--marker",
        action="append",
        default=[],
        help="A content substring the target must contain; repeatable (all must match).",
    )
    im.add_argument("--limit", type=int, default=50, help="discover: max conversations returned.")
    im.add_argument("--select", help="extract: conversation id / title / index.")
    im.add_argument("--out", help="extract: output file for the cleaned transcript.")
    im.set_defaults(func=_cmd_import)

    tg = sub.add_parser("tags", help="Episodes grouped by frontmatter tag (#18).")
    tg.add_argument("--shelf", help=_SHELF_HELP)
    tg.add_argument("--json", action="store_true", help="JSON instead of tag<TAB>count<TAB>ids.")
    tg.set_defaults(func=_cmd_tags)

    gr = sub.add_parser("graph", help="Cross-episode mentions as JSON or Mermaid (#18).")
    gr.add_argument("--shelf", help=_SHELF_HELP)
    gr.add_argument("--format", choices=("json", "mermaid"), default="json")
    gr.add_argument("--section", help="Only count mentions inside this H2, e.g. Decisions.")
    gr.add_argument("--all", action="store_true", help="mermaid: draw isolated episodes too.")
    gr.add_argument("--out", help="Write here instead of stdout.")
    gr.set_defaults(func=_cmd_graph)

    rt = sub.add_parser("retro", help="One quarter of the shelf as a Markdown retrospective.")
    rt.add_argument("--shelf", help=_SHELF_HELP)
    rt.add_argument("--quarter", help="Like 2026Q3. Default: the current quarter.")
    rt.add_argument("--out", help="Write here instead of stdout.")
    rt.set_defaults(func=_cmd_retro)

    fk = sub.add_parser(
        "fork",
        help="Bootstrap a fresh session from INDEX + selected episodes (#18).",
        description=(
            "Prints one Markdown document: the shelf INDEX and each requested episode "
            "(or only the named sections of it), every block inside the recall data "
            "envelope. Paste it as the first message of a new session to continue the thread."
        ),
    )
    fk.add_argument("--shelf", help=_SHELF_HELP)
    fk.add_argument("--episode", action="append", required=True, metavar="ID", help="Repeatable.")
    fk.add_argument(
        "--section", action="append", metavar="NAME", help="Only these H2 sections. Repeatable."
    )
    fk.add_argument(
        "--no-index",
        action="store_true",
        help="Leave the INDEX out (on a 110-episode shelf it is ~94%% of the bytes).",
    )
    fk.add_argument("--out", help="Write here instead of stdout.")
    fk.set_defaults(func=_cmd_fork)

    mr = sub.add_parser("mirror", help="INDEX (± episodes) as one self-contained HTML page.")
    mr.add_argument("--shelf", help=_SHELF_HELP)
    mr.add_argument("--episode", action="append", metavar="ID", help="Include this episode.")
    mr.add_argument("--all", action="store_true", help="Include every live episode.")
    mr.add_argument("--out", help="Write here instead of stdout.")
    mr.set_defaults(func=_cmd_mirror)

    sm = sub.add_parser(
        "semantic",
        help="Embedding sidecar for search (#17): build, status, drop.",
        description=(
            "The sidecar lives under the state directory, never in the shelf, and is "
            "rebuilt from the episodes. Needs `pip install 'memshelf-mcp[semantic]'` "
            "on Python 3.11+. "
            f"${semantic.SEMANTIC_ENV}=off switches it off without dropping it."
        ),
    )
    sm.add_argument("action", choices=("build", "status", "drop"))
    sm.add_argument("--shelf", help=_SHELF_HELP)
    sm.add_argument("--force", action="store_true", help="build: re-embed every file.")
    sm.set_defaults(func=_cmd_semantic)

    sb = sub.add_parser(
        "search-bench",
        help="Compare grep vs hybrid search on a query<TAB>expected-id file (#17).",
    )
    sb.add_argument("--shelf", help=_SHELF_HELP)
    sb.add_argument("--queries", required=True, help="File: one `query<TAB>episode-id` per line.")
    sb.add_argument("--k", type=int, default=5, help="Cut-off for hit@k (default 5).")
    sb.add_argument("--verbose", action="store_true", help="List the missed queries per mode.")
    sb.set_defaults(func=_cmd_search_bench)

    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        try:
            code = _run(argv)
        except SystemExit:
            # argparse (`--help`, `--version`, usage errors) and the commands'
            # own `raise SystemExit(msg)` leave this way with output possibly
            # still buffered; flush it where the handler below can see it.
            sys.stdout.flush()
            raise
        # Flushed here, inside the try: on a pipe stdout is block-buffered, so
        # output shorter than the buffer would otherwise leave the process only
        # in the interpreter's shutdown flush — where a reader that has gone
        # surfaces as «Exception ignored in: <_io.TextIOWrapper …>
        # BrokenPipeError» with exit code 120, out of any handler's reach.
        sys.stdout.flush()
    except BrokenPipeError:
        # The consumer closed the pipe early (`memshelf search … | head -1`):
        # not our failure to report. Python flushes the standard streams once
        # more at shutdown; point fd 1 at devnull so that flush cannot fail a
        # second time, and exit 1 the way a SIGPIPE'd process does — the
        # Python docs' recipe («Note on SIGPIPE», signal module). Every other
        # exception passes through untouched.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 1
    return code


def _run(argv: list[str] | None) -> int:
    args = build_parser().parse_args(argv)
    # Resolved here rather than as an argparse default: the variable is read per
    # call on the MCP side too, because a host may set it after the process
    # starts — and an argparse default would freeze it at import.
    if hasattr(args, "shelf"):
        args.shelf = _resolve_shelf(args.shelf)
        if args.shelf is None:
            print(
                f"memshelf {args.command}: no shelf to work on — pass --shelf, or set "
                f"${SHELF_PATH_ENV} to the shelf directory.",
                file=sys.stderr,
            )
            return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
