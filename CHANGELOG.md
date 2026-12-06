# Changelog

All notable changes to memshelf-mcp will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project will adhere to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
once code ships.

## [Unreleased]

### Changed

- **The shelf-repo templates pin memshelf-mcp to `v0.4.1`.** Both
  workflow templates (`shelf-derived.yml`, `shelf-pr-guard.yml`) moved from
  `@v0.4.0` to the 0.4.1 release tag in one commit, as
  `adapters/shelf-repo/README.md` asks; the dogfood shelf's own pins moved
  in its PR the same day.

### Security

- **The release job publishes with `pypa/gh-action-pypi-publish` v1.14.3**
  (`7245906`, the commit its tag points at; was `dc37677`, v1.14.2). The
  release carries the fix for GHSA-5xjx-3w67-w9x9. GHCR serves an image for
  the commit and none for the tag object, as the pin comment requires
  (checked 2026-12-06). Same line as Dependabot's #212, which cannot pass
  `pii self-verify`: Dependabot runs get no repository secrets.

## [0.4.1] — 2026-12-06

### Added

- **`recall-log.tsv` rows carry the recall's time (#193).** A fourth column,
  `ts`, holds the UTC time to the second (`2026-10-07T14:20:00Z`), so the
  realized savings can be split by period; a commit time could not stand in
  for it, because rows are committed in batches. A new log gets the
  four-column header. A log that already exists keeps its three-column header
  and gets the longer rows appended under it. `stats` sums both widths exactly
  as before. `resolve` recognises both headers: merging a three-column side
  with a four-column one keeps every row of both and writes one header (the
  newest either side carries). A header it did not recognise would be counted
  as a data row and written out as a second header line.

### Changed

- **The `SessionStart` hook fits Claude Code's 10,000-character cap on hook
  output** (#208). It cut `INDEX.md` at 20,000 characters, and the host
  replaces a longer hook output with a file path and a 2,000-character preview
  that the model is not asked to open: on a 56,301-character INDEX of 216
  entries, the preview held 7 of them. The cut was also a prefix of an INDEX
  that docshelf sorts by title, so even under the cap it kept an arbitrary
  subset. Now an INDEX that fits goes in verbatim, and a larger one goes in as
  a short form: the newest entries by the date in their id, listed under their
  kinds newest first, with titles while titles take a quarter of the budget and
  by id alone after that, and a last line naming how many older entries are
  left out and their date range.
  On the same INDEX that is 155 of the 216 entries, back to 2026-08-20.
  Lengths are counted in UTF-16 code units, as the host counts them;
  `MEMSHELF_INDEX_BUDGET` lowers the budget (9,800 by default, 10,000 at
  most).

- **docshelf-mcp floor raised to 0.5.0** (`>=0.5.0,<1`). The suite ran
  green against the published 0.5.0; the lock drops `pymupdf4llm` and its
  tree, which 0.5.0 moved into its `pdf` extra.
- **The release tools are pinned, and the registry path runs on every PR
  (#194).** `release.yml` piped whatever `releases/latest` served into `tar`
  and published with `pypa/gh-action-pypi-publish@release/v1`, a moving
  branch, in jobs that hold an OIDC token. mcp-publisher now comes from a
  composite action (`.github/actions/install-mcp-publisher`): release 1.8.1,
  downloaded to a file and checked with `sha256sum -c` against the hash in
  upstream's `registry_1.8.1_checksums.txt` before `tar` reads it. The PyPI
  action is pinned to `dc37677` (`# v1.14.2`), the commit its tag points
  at. These are the versions the v0.4.0 release ran with. A new ci job,
  `registry-manifest`, runs the same install and `mcp-publisher validate` on
  every PR and push. It also fails on a deprecated `$schema`, which the
  registry only warns about (`validate` exits 0). `validate` asks the live
  registry, so the job also turns red with nothing changed here when the
  registry is down or moves its current schema. `server.json` moves to the
  2025-12-11 schema.
- **CI tests Python 3.14, and the classifiers say so (#199).** The test
  matrix keeps testing the two ends of the declared range, now 3.10 and
  3.14 (was 3.10 and 3.13), and `pyproject.toml` gains the
  `Programming Language :: Python :: 3.14` classifier.
- **The security scan also runs weekly on main, and a failed weekly run
  opens an issue (#196).** `security.yml` ran only on PRs and pushes, so an
  advisory against a package already in `uv.lock` stayed silent until the
  next one (pyjwt, 2026-09-29/30, first red on a PR on 2026-10-01). It now
  also runs on Mondays (`cron: "17 6 * * 1"`) and on `workflow_dispatch`. A
  `health` job runs after scheduled runs only. Its
  `devsecops-pipeline-public/actions/health-issue@v1` step, under
  `if: always()`, opens or comments on one issue when the scan fails, and the
  next green scheduled run closes it. The workflow token is now
  `contents: read`, and only `health` adds `issues: write`. The pipeline's
  `assert-schedule-liveness.py` lint passes on the file.
- **The shelf-repo templates retry the memshelf install, and a test holds
  their pin (#195).** `shelf-derived.yml` and `shelf-pr-guard.yml` installed
  memshelf with one bare `pip install`, so a single network or GitHub failure
  failed the bot or the guard before its first real step. Both now use the
  3-attempt bash loop a production shelf already runs: a growing pause, a
  `::warning::` per failed attempt, then `::error::` and exit 1.
  `tests/test_shelf_repo_templates.py` checks that each template has exactly
  one install line, that both pin the same `vX.Y.Z` tag, and that the tag is
  not newer than `__version__`. It also runs each install step under
  `bash -e` against a stub pip.

### Fixed

- **The freshness probe reads the consumer, not its caller's environment
  (#215).** `probe_consumer` started the consumer's interpreter with the
  caller's `PYTHONPATH` and working directory. `refresh.sh --check` sets
  `PYTHONPATH` to the checkout for its own use, and `python -c` puts the
  working directory first on `sys.path`. Either way a Desktop extension that
  served old code imported the checkout instead, and the probe compared the
  checkout with itself: «свежо», rc 0. On 2026-12-06 that verdict came while
  the extension was still serving code two releases back. `memshelf freshness`
  had the same gap when run with `PYTHONPATH` set or from `src/`. The probe
  now runs the interpreter with `-I`. The tests missed it because the fake
  extension was a shell wrapper that set `PYTHONPATH` itself and so overrode
  the inherited one. Fake consumers are now real venvs that see the package
  through a `.pth` in their own site-packages (`venv_consumer` in
  `tests/conftest.py`).
- **The desktop bundle declares the package's own dependency floors again
  (#198).** `adapters/claude-desktop/build.py` still had `docshelf-mcp>=0.4.1`,
  `mcp>=2.0.0` and `pydantic>=2.6` after `pyproject.toml` had moved to 0.5.0,
  2.1.1 and 2.13.5, so both bundles declared wider ranges than the package.
  The lists now carry `pyproject.toml`'s specifiers, and
  `tests/test_bundle_floors.py` compares them package by package (pyyaml,
  which only the bundle installs, is exempt by name). It fails when only one
  side moves, and when `pyproject.toml` gains a dependency the bundle does
  not install.
- **`--amend` no longer promises a ledger row, and the packaged `/shelve`
  skill writes the episode alone (#192).** Since #58 an amend rewrites and
  commits only the episode file, but the `--amend` help, the `amend` field of
  the `memshelf_shelve` schema and the «already on this shelf» hint still said
  «one recomputed ledger row». They now say that only the episode is written
  and that derived files come from `memshelf rebuild` or the shelf bot. Step 5
  of `adapters/claude-code/skills/shelve/SKILL.md` called docshelf
  `add_document` with its defaults. Followed as written, it left `INDEX.md`
  and the category `.meta.json` modified, and an episode past 50 KiB also
  left a section directory that step 7 never stages. The Python form also
  needed `docshelf_mcp` in the bare `python3`. That form now runs through
  `uvx --from docshelf-mcp`, passes `split=False, rebuild_index=False` and
  puts `.meta.json` back. The MCP form, which has no `rebuild_index` switch,
  passes `split=false` and restores `INDEX.md` and `.meta.json` before
  staging. Both were run on a git shelf, and `git status` showed only the
  new episode. Step 4 points to `memshelf lint-digest --strict`. The step-2
  skeleton gains `date`, `display_title`, `description`, `mode` and `notes`,
  the fields the ledger row and the INDEX line are rendered from. The skill's
  description says it prefers `memshelf shelve`. Copies of the skill kept in
  shelf repositories are separate files and do not change with this one;
  `adapters/claude-code/check-shelve-copies.sh --discover` lists them.
- **`shelve` turns docshelf's refusal of a directory named like the episode
  into an error of its own instead of a traceback (#186, part 3); with
  docshelf 0.5.0 there is no refusal yet.** With 0.5.0, the release the
  `>=0.5.0` floor installs, `shelve` exits 0 and docshelf deletes that
  directory and everything in it, as before this change. The refusal below
  takes a docshelf release with `SplitDirConflictError` and a floor raised to
  it. docshelf-mcp#115, merged after 0.5.0, makes
  `add_document` refuse to write beside `docs/<category>/<slug>/` when that
  directory is not a split docshelf wrote. It raises `SplitDirConflictError`,
  a `FileExistsError`, with `split=False` too and whatever `overwrite` says.
  `shelve` caught only `DocumentExistsError`, so with that docshelf the CLI
  ended in a traceback, and the MCP error gave docshelf's advice about its own
  kwargs. `shelve` now catches `FileExistsError` there (0.5.0 has no
  `SplitDirConflictError` to import) and raises `EpisodePathBlocked`. The
  error says that the episode was not written, that the directory has to be
  moved aside and that `--amend` does not clear it; the CLI prints it and
  exits 1.
  A kind-changing `--amend` has already moved the episode to its new
  category at that point, so the refusal moves it back first; so does any
  other failure of the write, such as a permission error, and the episode
  goes back with the bytes it had even when docshelf failed after writing
  the new text. Measured
  against docshelf `main` (`e7bd775`): before, rc 1 with a
  `SplitDirConflictError` traceback; after, rc 1 with the refusal and no
  traceback. CI installs docshelf 0.5.0, so the tests stand the guard in;
  one test drives the real guard and is skipped until the installed docshelf
  has it.
- **The description cap keeps code spans whole, and `rebuild` repairs the
  descriptions it cut inside one (#190).** INDEX prints the episode's file
  name in backticks right after the description. When the 120-character cut
  landed inside a code span, the kept text had an unpaired backtick, which
  paired with the file name's: the span swallowed the ` — ` separator, and
  the file name rendered as plain text with a stray backtick. Now the cut
  never lands inside a span. It moves before the span or, when that would
  keep less than two thirds of the cap, closes the span before the `…`. The
  value is read as CommonMark reads it: runs pair by equal length, so a
  double-backtick span may hold a single backtick; the scan goes on past a
  run nothing closes; a backtick inside an autolink or an HTML tag is no run.
  A description within the cap that leaves a single backtick unpaired gets
  it closed at its end, with a warning. A longer unpaired run is literal and
  is left alone unless a code span follows it: GitHub's renderer then loses
  the file name's span all the same (once a closer search has failed it
  trusts a cache that the later span leaves stale; checked with its
  `POST /markdown`), so that run is escaped, which renders the same, with a
  warning. Descriptions the old cap
  cut are in episode frontmatter already; `rebuild` renders them repaired
  without an edit, so on a shelf that has one, the next rebuild changes its
  `.meta.json` entry and INDEX line. `shelve`, `rebuild` and rollup
  descriptions share the one function. In the issue's repro, markdown-it and
  GitHub's renderer show the file name inside `<code>`, both after a fresh
  shelve and after a rebuild of an episode written by the old cap.
- **`shelve --push` pushes HEAD, and refuses on a branch whose upstream has
  another name.** The push was `git push <remote> <upstream-branch>`, a bare
  refspec, so git sent the *local* branch of that name rather than the commit
  just made. `git checkout -B claude/x origin/main` — how agent sessions and
  night shifts start — makes `origin/main` the upstream of `claude/x`.
  Measured from there on 2026-10-06 against a bare origin, with 0.3.0 and
  again on `main` before this fix: with local `main` equal to `origin/main`,
  git answered «Everything up-to-date» and the report said `pushed` while the
  episode never left the clone. With local `main` ahead, its stale commits
  went to `main`. With it behind, the push was rejected, the retry rebased the
  session branch, and the second push was rejected again. With no local `main`
  at all, it failed on `src refspec main does not match any`. The push is now
  `HEAD:refs/heads/<branch>`. On a branch named differently from its upstream
  it is refused before anything is pushed or rebased, as git's own
  `push.default=simple` would refuse it, because the way from a session branch
  to `main` is a PR. The `PushRejectedError` (exit 1) names the branch and the
  upstream, says the episode is committed locally and not pushed, and gives
  `git -C <shelf> push -u <remote> HEAD` (and `--publish` for the next shelve
  from such a branch); `--await-render` is never reached after a refusal. From
  such a branch, `sync.hint` and preflight's diverged messages now print the
  same `push -u <remote> HEAD` instead of `git push <remote> main`. A branch
  that tracks its own name (`main` → `origin/main`, `claude/x` →
  `origin/claude/x`) pushes and retries exactly as before. A branch with no
  upstream at all is now read by its full ref too: with a tag of the same name,
  `--abbrev-ref HEAD` gave `heads/main`, and preflight skipped the sync
  because the remote had no `heads/main`.
- **`shelve`'s `next` names the PR on a branch the bot does not render
  (#191).** After a push to a session or PR branch with its own upstream
  (`origin/claude/…`), `next` said «pushed — the shelf bot renders derived
  files on main; nothing else to do», while the episode can reach `main`
  only through a merge. `next` now resolves the render branch the way
  `doctor` does (`origin/HEAD`, else `origin/main`, else `origin/master`).
  Off that branch it says where the episode is and that the next step is a
  PR into the render branch; on a bot shelf it adds that derived files
  arrive after the merge and that `memshelf rebuild` must not be run by hand.
  Committed but not pushed on such a branch (`checkout -B claude/x
  origin/main` included), it names `git push -u <remote> HEAD`, then the PR.
  On a detached HEAD it said «push it» with no branch to push; it now names
  `git switch -c shelve/<slug>`, `git push -u <remote> HEAD` and the PR, the
  way out `doctor`'s `upstream-unknown` gives. Messages on the render branch
  itself are unchanged.
- **`doctor` matches ledger rows by the frontmatter `id`, the key `rebuild`
  writes them under (#189).** It matched them by the filename stem, so a
  renamed episode, rendered in the same commit, got `no-ledger-row`, its own
  row became `orphan-ledger-row` («remove the stale row» — the next render
  writes it back), and past the threshold `derived-stale` called a healthy
  renderer stopped. Now the episode is matched by its `id`, and only
  `id-mismatch` remains. An episode without an `id` (missing or empty) is
  skipped by `rebuild`, so it is kept out of `no-ledger-row` and out of the
  renderer verdicts; its stem still matches an old row, so that row is not
  reported as an orphan. An empty `id:` used to pass with only
  `no-ledger-row` and is now `frontmatter-missing-field`, like a missing one.
  Both details now say the ledger row is keyed by the `id`.
- **`upstream-unknown` advises a way out that keeps the episode commit
  (#186, part 2).** doctor meets this warning right after a shelve, with the
  episode already committed on the checkout. The fix said `git checkout -B
  main origin/main`, which on a detached HEAD moves off that commit (git:
  «you are leaving 1 commit behind»). The fix now depends on the checkout.
  On a session branch with no upstream it is `git push -u <remote> HEAD`,
  then a draft PR into the render branch. On the render branch itself it is
  `git branch -u <remote>/<branch>`, then `git pull --rebase <remote>
  <branch>` before the push: a `push -u` from there is rejected once the bot
  has committed to it. On a detached HEAD it is a session branch (`git switch
  -c <branch>`, `git push -u <remote> HEAD`, a draft PR), or, to land on the
  render branch itself, `git fetch . HEAD:main && git switch main && git
  branch -u origin/main` — a fast-forward, which git refuses when local
  `main` has commits HEAD lacks.
- **`rebuild --check` compares INDEX.md and stats.svg, and a derived file
  that fails to render fails the run (#186, part 1).** `--check` skipped
  both writers, so it answered `ok: true` over a tampered INDEX.md or
  stats.svg. Outside `--check`, a failed INDEX write (INDEX.md turned into a
  directory) was one more warning — `warnings[51]` on a shelf with ~50
  description-clamp warnings — and the CLI exited 0. Now `--check` compares
  INDEX.md through docshelf's `stale-index` and stats.svg with a chart drawn
  in memory. When their input (`.meta.json`, `ledger.tsv`) drifted in the
  same run, the comparison is skipped and the warnings say so. A derived
  file that cannot be written or compared — including INDEX while docshelf
  skips its comparison over uncommitted split directories — is named in the
  new `errors` field: `ok` is false and the CLI exits 1. Each message also
  stays in `warnings`. rollup, purge and resolve, which run the same rebuild,
  forwarded only its warnings and exited 0 over a failed render; they now
  carry its `errors` too, with `ok` false (`status: attention` for resolve)
  and exit 1. Not compared: each split document's `SUBINDEX.md` (docshelf's
  `stale-index` covers INDEX.md only), and INDEX on a shelf without `docs/`,
  which was counted unchanged and is now a warning saying it was not
  compared.
- **`shelve --amend` keeps a description and a section order passed back
  unchanged (#205).** An amend applied the rules for a new episode to content
  that was already written. A stored `description` past the 120-character cap
  came back cut to 119 characters, the `…` included, so a caller could not
  amend the digest and keep the description; since #190 the cap also closes a
  single backtick left open, so a shorter one could change as well. A
  description equal to the stored one once whitespace is collapsed on both
  sides (a wrapper may trim what it read, and the issue's own ends in a
  space) now bypasses the cap, and the stored value is written: its spaces,
  no-break ones included, stay, and only a line break or another control
  character still flattens it. A control character that is not whitespace
  (an escape, say) used to stay in any description as written, and a YAML
  loader refused the whole frontmatter over it; it becomes a space now.
  `rebuild` still caps the INDEX line it renders from it, as for every
  description on disk, and the amend warns what that line gets. A changed
  description is capped as before. `display_title` and `notes` are flattened
  as before, a doubled space included. The sections went to the canonical
  order (`Decisions`, `Timeline`, `Artifacts`, `Open threads`,
  `Raw excerpts`, then the rest as passed) whatever the file and the call
  said, with no warning. An amend now keeps the order the episode has: a
  heading the file repeats counts once, a `## …` line inside a fenced code
  block is not a section, and a section the episode does not have yet goes
  right after the last one the canonical order puts before it, so an episode
  in canonical order comes out as before. The amend reads the stored episode
  whatever `--date` says: the read was gated on its absence for #170, and the
  issue's repro passed `--date`. A byte in it that is not UTF-8 reads as
  U+FFFD; an amend without `--date` used to end in a traceback on it.
  `--approx-tokens-source` and the `approx_tokens_source` field of
  `memshelf_shelve` take `unmeasured`, the value the tool writes when no
  number is passed, so a caller passing every stored field back no longer
  fails with `invalid choice: 'unmeasured'`. With no number or `0` it is
  stored as is; with any other number it is refused as a contradiction, the
  mirror of a source without a number. Both contradictions are
  `EpisodeError`s now (still `ValueError`s), so the CLI prints them and
  exits 1 instead of a traceback. In the issue's repro, run with and without
  `--date`, `git diff` after the amend is empty.

### Security

- **The locked dependencies carry no known advisories (#211).** The
  scheduled SCA scan (osv-scanner over `uv.lock`) was red on main with
  certifi 2026.7.22, opentelemetry-api 1.44.0 and filelock 4.0.8. The lock
  now resolves certifi 2026.11.20, opentelemetry-api 1.46.1 and filelock
  4.3.3. filelock reaches memshelf only through the `semantic` extra
  (model2vec → huggingface-hub), and its first release without advisories,
  4.3.0, needs Python 3.11, so
  the extra now installs model2vec only on Python 3.11 and newer: on 3.10,
  past its end of life on 2026-10-01, `pip install 'memshelf-mcp[semantic]'`
  installs nothing, search stays grep-only, and `memshelf semantic build`
  says the Python is too old instead of suggesting the install. The base
  install still supports 3.10. osv.dev over all 59 locked packages: no
  advisories.

## [0.4.0] — 2026-10-06

### Added

- **Самопроверка PII репозитория: `tests/pii-baseline.json` и джоба
  `pii-self-verify` в `ci.yml`.** Инструмент, который гонит redaction по
  чужим эпизодам, обязан сам соблюдать no-real-PII: `pii-mcp verify .` по
  дереву с baseline принятых синтетических находок (git-identity, которые
  настраивают тесты, поле author, идентичность бота в адаптере shelf-repo)
  по отпечатку; всё остальное роняет джобу — по образцу шага «Self-verify»
  в ci.yml самого pii-mcp. pii-mcp — приватный репозиторий: джобе нужен
  секрет `PII_MCP_READ_TOKEN`, без него она падает с внятной ошибкой, а не
  читается зелёной; PR из форков её не запускают.
- **`stats` читает provenance (#113, R-shelf-01 аудита).** Эпизод с
  `approx_tokens_source: unmeasured` — это 0-заглушка, а не измеренная
  нулевая масса: он выходит из `compression_ratio` с обеих сторон (его
  дайджест — цена без известной массы), считается в новых полях
  `unmeasured_episodes` / `unmeasured_digest_tokens` и называется в баннере
  (`· N unmeasured`). `standing_cost` его дайджест сохраняет — он платится
  каждую сессию. Легаси-эпизод без поля — оценка, не «без замера». Реестр
  остаётся шестиколоночным: поле читается из frontmatter эпизодов в `docs/`
  и `archive/docs/`.
- README: таблица инструментов называет `freshness` и `sync`; тест
  `test_readme_table_names_every_cli_subcommand` держит её полной.

### Changed

- **Шаблоны адаптера shelf-repo ставят memshelf-mcp по тегу релиза
  (`@v0.3.0`), не tip `main`.** Класс дефекта #125: гард, который зовёт
  голову чужого `main`, меняет смысл от прогона к прогону — смена поведения
  `doctor`/`rebuild` приезжала в бота полки без PR. Потребители пинуют уже
  давно (main-memshelf — `@v0.3.0`, pii-mcp — PyPI `==0.3.0`), отставали
  сами шаблоны. Тег равен `__version__` и `server.json` (гейт
  `release.yml`), так что обе формы — один код. Порядок подъёма пина —
  README адаптера, «Как поднять пин».
- Полка проекта (`shelf/shelf.yml`, `.docshelf.json`) не объявляет
  категорию `research`, пока на ней нет ни одного такого эпизода:
  `shelf-spec validate` давал info `empty-category`, и пустой каталог его
  не снимает. Первый эпизод `--kind research` возвращает строку в обе
  конфигурации (каталог без объявления — error `category-undeclared`).
- `_human()` живёт в одном экземпляре (`core/stats.py`, с `abs()` для
  знаковых дельт advisor'а); `core/advisor.py` импортирует его.

- **Роллап несёт ключевые слова поглощённого — в digest и в саму строку
  INDEX (#172, #166; продолжение замера (b) от 2026-09-28, `docs/demo.md`).**
  Раньше `description` роллапа была фиксированной строкой-счётчиком («N
  эпизодов свёрнуты в архив») без единого слова о теме поглощённого; после
  второго поколения роллапов навигация «INDEX → точечный fetch» переставала
  находить нужный эпизод (recall по id по-прежнему работал — теряется именно
  вход через INDEX). `rollup` теперь сам считает детерминированный список
  ключевых слов поглощённых эпизодов (новый модуль `core/keywords.py`: тэги
  минус служебный `rollup`, слова `display_title`, слова из их `## Digest`,
  без повторов и минус общий стоп-лист предлогов/местоимений RU+EN) и кладёт
  его в три места: собственное поле фронтматтера эпизода-роллапа `keywords`
  (источник для следующего поколения), дописанным и подогнанным под контракт
  фрагментом в конце `digest` (≤120 слов — `digest.MAX_WORDS`), и в
  `description` через тот же `clamp_description`, что и у любого другого
  эпизода — именно `description`, а не `digest`, рендерится в строке INDEX
  (`rebuild.render_meta` → `.meta.json` → docshelf), так что фикс только
  digest не решил бы саму жалобу #172.
  **Транзитивность:** роллап, поглощающий прежний роллап (тэг `rollup`),
  читает его собственное поле `keywords` целиком, а не разбирает его типовой
  digest («N эпизодов свёрнуты…») — так второе поколение не теряет слова
  первого. Роллап без поля `keywords` (написанный до #172) не роняет вызов и
  просто не добавляет ничего от себя — честный ответ, не сбой и не
  притворная добыча ключевых слов из шаблонной прозы.
  **Переполнение** (и у самого списка, и отдельно у бюджета digest, когда
  собственная проза вызывающего оставляет мало места) решается одним
  задокументированным в коде правилом: частота — в скольких поглощённых
  единицах слово встретилось (инкорпорированный роллуп считается одной
  единицей, сколько бы эпизодов он сам когда-то поглотил) — важнее; при
  равенстве — свежесть (дата самой новой единицы, его давшей); при полном
  равенстве — алфавит, для детерминизма. `RollupReport.keywords` показывает,
  что было выведено, без повторного разбора файла. Бэкфилл уже
  опубликованных роллапов эта правка не делает (см. отчёт PR).

- **Отставание обслуживающего кода — в ответе самого инструмента (#125,
  #158; открытая нить полки 2026-09-10).** `doctor` называет
  `served-code-differs` с #125, но находку читает тот, кто запустил doctor, —
  а оба инцидента после нашли иначе: смерженный фикс не действовал, симптом
  выглядел багом инструмента (25.09 — ложный `digest-body-mismatch` от
  отставшего бандла). Теперь каждый конверт MCP — успех и ошибка, включая
  отказ валидации — открывается ключом `warning` с тем же кодом
  `served-code-differs`, двумя короткими хешами и путями, когда код,
  отвечающий на вызов, не совпадает с чекаутом `memshelf-mcp` рядом с полкой
  (или `$MEMSHELF_CHECKOUT` — та же резолюция, что у doctor). Три исхода не
  сворачиваются: совпадает — в конверт ничего не добавляется; различается —
  одно предупреждение первым ключом; судить нечем — на вызовах тихо, но
  строка `instructions` в ответе `initialize` говорит «UNKNOWN» и как сделать
  известным. `MEMSHELF_FRESHNESS_WARNING=0` — opt-out для хоста, где копия
  отличается намеренно (тоже названо в `instructions`). Цена: хеш
  обслуживаемого пакета один раз на процесс, хеш чекаута — один раз на путь
  до смены HEAD или 5 минут; после прогрева — ~0,07 мс на вызов сама проверка (замер: 42–76 мкс
  `judge`, разница end-to-end на `memshelf_index` 0,10–0,24 мс при ~1,3 мс на
  сам вызов), холодный старт 2,6–2,8 мс один раз на процесс. Семантика
  `doctor` не менялась; CLI не затронут. Отдельный ключ, а не `warnings`:
  под этим именем у инструментов уже три формы (список строк у `shelve`,
  `{code, message}` у `lint_digest`, счётчик у `doctor`).
- **`adapters/claude-desktop/refresh.sh` and `build.py --local-version`
  (#158).** Reinstalling the Desktop extension after a merge into `src` was a
  manual ritual whose outcome the version number could not show: every
  bundle read `0.3.0`. `--local-version` appends `+g<sha>[.dirty]` to the
  manifest, the staged `pyproject.toml` and the file name (PEP 440 local
  segment, semver build metadata), leaving `__version__` alone so the served
  code still hashes like its checkout. `refresh.sh` builds the uv bundle
  that way and opens it; `refresh.sh --check`, after the restart, probes the
  extension's interpreter for the directory it imports and compares its hash
  with the checkout — exit 0 current, 1 stale, 2 not found or not started
  yet (never folded into «fresh»). `MEMSHELF_EXTENSIONS_DIR` points
  `discover_consumers()` at another extensions folder for fixtures.

- **`shelve` waits for the bot's render and lands on it (#157).** After a push
  to a shelf with the `shelf-derived` bot, the clone used to end every shelve
  one bot commit behind — so the next `doctor` reported `stale-index` +
  `no-ledger-row` for an episode that was fine, every session. Now shelve
  polls the remote (every 5 s, up to 60 s — two measured renders took 28 and
  30 s) for a commit on top of the push that touches a derived file, and
  fast-forwards onto it. It waits only where a render can come: the bot
  workflow exists and the push left derived files out of date by the bot's
  own `rebuild --check`. `await_render_s` / `--await-render` sets the limit,
  `0` switches it off. A render that does not arrive, a dirty tracked tree
  or a clone that is no longer an ancestor is a `sync.render_note`, never an
  error — the episode is on the remote already. `final_sha` stays the
  episode's own commit.
- **`memshelf_sync` / `memshelf sync` (#157).** The shelve preflight on its
  own: fetch and fast-forward, nothing else written. For a clone left behind
  without shelving — a render that took longer than the wait, another
  session's shelve. Refuses on a dirty tracked tree or a diverged branch with
  the same executable fix as shelve.

- **A source of record for the claude.ai account copy of `shelve`
  (`adapters/claude-account/`, #150).** The skill exists in a fourth copy this
  repository never produced — an account skill on claude.ai, pushed to every
  signed-in host — and nothing in git could be compared with it
  (claude-bus#45). `adapters/claude-account/skills/shelve/SKILL.md` is that
  copy byte for byte: a mirror of record, not an install (no plugin manifest
  on purpose — two skills named `shelve` in one bundle collide). The account
  copy is also laid down on macOS inside Claude Desktop's `anthropic-skills`
  plugin bundle, where `check-shelve-copies.sh --discover` used to print
  `none` for a file two directories away; that location is in its search
  list now. `tests/test_shelve_account_mirror.py` pins the mirror's digest,
  keeps it judged by the step-7 checker, and where the account copy is
  materialised compares the two byte for byte — drift is a red run, not a
  silent divergence.

### Changed

- **The account copy of `shelve` reads the render outcome (#157).** Steps 4
  and 6 and the «doctor right after shelve lies» pitfall now start from
  `sync.render_pulled`; the mirror's digest is repinned. The live account
  skill has to be saved from the same text for the comparison to go green.

- **Dependency floors follow the dependabot bump (#138).** Runtime:
  `mcp>=2.1.1,<3` and `pydantic>=2.13.5,<3` (were `>=2.0.0` and `>=2.6`);
  dev tools: `pytest>=9.1.1`, `ruff>=0.16.6`. Ceilings unchanged.

### Fixed

- **`doctor` no longer reports a stopped renderer from a PR branch (#180).**
  The renderer was judged by `@{u}`, but the bot of a shelf renders one
  branch — main-memshelf's `shelf-derived.yml` is `on: push: branches:
  [main]`. On a clone tracking `origin/<pr-branch>` the episode was «on the
  upstream», so after `--derived-stale-hours` the error `derived-stale` («the
  renderer is not lagging, it is stopped») fired at a bot that never renders
  that branch; measured 2026-10-02 on main-memshelf#230, where the bot then
  rendered the merge 33 seconds after it landed. The fifth shape of the false
  verdict main-memshelf#154 counts, and the literal reading of the shelf's
  CLAUDE.md fork would have sent the session into a manual `rebuild` on the
  PR branch — the #58 conflict class after the merge.
  `doctor` now judges the renderer against the **render branch**: the
  remote's default branch as the clone knows it (`refs/remotes/origin/HEAD`),
  else `origin/main`, else `origin/master` by ref presence — an agent
  session's clone has `origin/main` and no `origin/HEAD` at all — else the
  upstream itself (the old behaviour, right exactly when the upstream is the
  render branch). Episodes on the upstream but not on the render branch are
  a third bucket next to «visible» and «unpushed»: the new warning
  `upstream-not-rendered` names both branches and says they wait for a merge,
  not for the renderer; episodes that did reach the render branch are judged
  there even from a PR-branch checkout, and a local commit on a PR branch is
  still `episode-unpushed`. Tests cover all four cases and the lookup order.
  Follow-up on the shelf side: the fork in main-memshelf's CLAUDE.md and
  step 7a of its `shelve` skill name the branch.
- **`shelve`'s `next` no longer tells a `git-local` shelf to push.** A shelf
  with git and no remote — the `init` default — was told "episode committed
  locally, not pushed — push it (see sync.hint)". It has nothing to push to,
  its `sync.hint` is always empty, and the CLAUDE.md snippet and the shelve
  skill say the opposite. `next` now names that shelf's step: rebuild, then
  commit the derived files separately. A bot workflow file alone renders
  nothing without a remote. On a shelf with a remote, `next` points at
  `sync.hint` only when the response carries one: no sync, a detached HEAD
  or an unborn branch leave it empty. Seen in #176.
- **`fork --no-index` no longer announces the INDEX it leaves out.** The
  opening line said "the shelf INDEX, then the episodes" with or without the
  INDEX block. It now names only the blocks that follow. Seen in #176.
- **`doctor` no longer clears a stopped renderer from a shallow clone.** In a
  `--depth N` clone `git log -- ledger.tsv` answers with the boundary commit,
  so the ledger looked as fresh as the clone itself (measured on this repo's
  `shelf/`: dated 25.09, really last touched 10.09) and `derived-stale` could
  never fire from an ephemeral session. Under the threshold that clock is now
  the third outcome, `unknown derived-age-unknown`, with the advice to deepen
  the history; a boundary date already past the threshold stays the error it
  is. Shelves nested inside a repository (`repo/shelf/`) are now dated by git
  as well instead of by mtime, which a fresh checkout resets.
- **`memshelf … | head -1` no longer ends in a `BrokenPipeError`.** A consumer
  that closed the pipe early was reported as the CLI's own failure, in a shape
  that depended on the environment: with stdout block-buffered (a pipe, the
  default) the output left the process only in the interpreter's shutdown
  flush, so the missing reader surfaced as «Exception ignored in:
  <_io.TextIOWrapper …> BrokenPipeError» with exit code 120; with
  `PYTHONUNBUFFERED=1` the first `print` raised inside the command and the
  full traceback followed. `main()` now flushes stdout within its own reach,
  catches `BrokenPipeError`, points fd 1 at `/dev/null` so the shutdown flush
  cannot fail a second time, and exits 1 without a word — the Python docs'
  «Note on SIGPIPE» recipe. Every command prints through `main()`, `--out`
  paths included, and argparse's `--help`/`--version` exits are flushed on
  their way out, so the one handler covers them all; every other exception
  passes through unchanged. Regression tests: `search` on a one-episode shelf
  into a pipe whose reader closed before the first byte, in both buffering
  modes, and `--help` into the same pipe — they fail on the previous code
  with exactly those two messages.
- **`docs/ROADMAP.md` showed the PII/secret pattern packs as still open.**
  They shipped in #16 (`core/policy.py`, `POLICY.patterns`); the line is now
  struck through and points at what landed, like its neighbours.

- **The bot template cited the wrong #157.** `shelf-derived.yml` named its
  push-with-recount `memshelf-mcp#157`; the issue it implements is
  main-memshelf#157, and memshelf-mcp#157 is now this change.

- **`doctor` no longer reads a shallow clone's cut as a fresh commit (#154).**
  The upper bound on how long the renderer has had an episode came from
  `git log -1 --format=%cI <upstream> -- <episode>`. In a `--depth N` clone —
  how cloud agent sessions clone — the walk ends at the boundary commit,
  which has no parents there and so reads as introducing every file it
  carries: an episode untouched since the cut answered the boundary's date,
  newer than its own by however much history the clone dropped. A fresh
  boundary put the bound under the threshold, the freshness check went
  quiet, and a renderer dead for eight days (main-memshelf, measured
  2026-09-24, 17 uncounted episodes) drew neither `derived-stale` nor
  `renderer-wait-unknown`. The commit `git log` finds is now checked against
  `.git/shallow`; a boundary commit bounds nothing, the shelf goes unbounded
  and doctor answers `renderer-wait-unknown` — what the same clone said once
  `git fetch --shallow-since` had deepened it. Regression test: a two-commit
  origin cloned with `--depth 1`.
- **`shelve` no longer refuses a single-branch clone with «diverged» when
  nothing diverged (#155).** `git clone --depth N` implies `--single-branch`,
  so origin's refspec maps `main` alone; a session branch published with
  `push -u` gets no `refs/remotes/origin/<branch>`, `git fetch origin <branch>`
  lands in `FETCH_HEAD` only, and `merge --ff-only origin/<branch>` failed with
  «not something we can merge» — reported as a divergence, with a catch-up
  hint (`pull --rebase`) that creates no tracking ref either, so the next
  shelve refused the same way. The preflight fetch (and the push retry's)
  now names the destination — `+refs/heads/<b>:refs/remotes/<remote>/<b>` —
  so the ref exists in every clone shape, and «diverged» is said only when
  `merge-base --is-ancestor` finds both sides moved; a ref the fetch could
  not produce is a skipped sync with the reason, and any other failed
  fast-forward keeps git's words without the word. Regression tests: the
  issue's steps (bare origin, `--depth 1` clone, `push -u` of a new branch)
  for the clean, behind, genuinely diverged and race-on-push cases.
- **`shelve --date` defaulted to today even on `--amend` and when the slug
  already carried a date (#170).** Omitting `--date` always fell back to
  `date.today()`: amending an episode the next morning silently moved its
  `date` (and, through it, the ledger row `rebuild` renders from the
  frontmatter) to the amend day, and a brand-new, already dated slug shelved
  after midnight got tomorrow's date instead of its own `YYYY-MM-DD-` prefix.
  `--amend` without an explicit `--date` now inherits `date` — and `span`,
  which used to collapse a multi-day import span to one day the same way —
  from the episode already on the shelf, in `archive/` as well as `docs/`
  (the #117 amend-in-archive path); a brand-new episode takes its date from
  the slug's own date prefix instead of the machine clock; an explicit
  `--date` still wins over both. `--date`/`--span` help (CLI and the MCP
  tool) now say so. Regression tests: amending the morning after on a faked
  clock, amending an archived episode the same way, a multi-day imported
  span surviving a plain amend, and a new dated slug shelved under a faked
  next-day clock — all four fail on the code before this change.

### Documentation

- **Chat projects, end to end (`docs/chat-projects.md`, part of #167).** One
  page for the surface without hooks — Claude Desktop with the extension and
  claude.ai without tools: setup once per project, then open with the index,
  recall, shelve, keep the index current. It names a trap the adapter docs
  did not: on a shelf whose clone tracks a remote, a `memshelf_rebuild` from
  the chat leaves the derived files modified, and the next `memshelf_shelve`
  refuses (#108) until they are committed in a terminal. Every `memshelf` and
  `git` command on the page ran verbatim on scratch shelves; the Desktop and
  claude.ai UI steps did not, so the M3 exit criterion stays open.
- **Every page is in the document tables; ROADMAP marks the walkthrough
  done.** `docs/index.md` now lists `tools.md`, and the README lists
  `chat-projects.md`. ROADMAP marks the chat-project scope line done (#176,
  part of #167; the exit criterion and ARCHITECTURE open question 6 stay
  open), and ARCHITECTURE points to the page. `chat-projects.md` warns that up
  to v0.3.0 the `next` field on a `git-local` shelf still says to push.

## [0.3.0] — 2026-09-10

Cut because **every installed consumer still serves the August code.** The
desktop extension, the pipx copy and `uvx memshelf-mcp` all resolve to 0.2.0,
which predates the tool-boundary fix (#121): a `memshelf_shelve` call with any
field added since — `approx_tokens_source`, the sync/publish switches — is
rejected by pydantic, and the rejection leaves the server without
`structured_content`, so the client drops the envelope and the caller sees
"did not return structured content" instead of the reason (#147). Fifty-one
commits sit between v0.2.0 and this tag; the entries below are the ones that
accumulated under Unreleased since 2026-08-04, headline items being the
semantic sidecar behind `memshelf_search` (#17), the archive tools — tags,
graph, retro, fork, mirror (#18) — the single-instance guard and handshake
timeout (#115), freshness findings in `doctor` (#125), and the project's own
`shelf/` (#146).

### Added

- **The repo carries its own memory shelf (`shelf/`).** Storage plain, tracked
  like the project shelves of issue-kit and pii-mcp; the first episode is the
  2026-09-10 sweep of #17, #18, #87, #115 and #142. Derived files are written
  by the same commit as the episode, and a `shelf-pr-guard` workflow runs
  `memshelf doctor` and `memshelf rebuild --check` from the checkout itself
  on every PR or push to `main` that touches `shelf/**`.

- **Release signs the desktop bundles when it can, and starts the macOS one
  where it can (#87).** Two things the previous `bundles` job left open. The
  macOS bundle was cross-built on linux and never started: `release.yml` now
  builds it on a `macos-latest` (arm64, asserted with `uname -m`) runner and
  runs the same `try_bundle.py` live check the linux bundle already gets, so
  the interpreter it ships is the one that answered. Both bundle jobs attach
  to the release independently; `create` is best-effort and `upload
  --clobber` idempotent, so their order does not matter.

  Signing is a composite action, `.github/actions/sign-bundles`: with
  `MCPB_SIGNING_CERT` / `MCPB_SIGNING_KEY` in the repository secrets it runs
  `mcpb sign` and then `mcpb verify`; without them it emits a notice and ships
  unsigned. `verify` is a gate, not a report, and the reason is measured
  rather than assumed: mcpb 2.1.2 answers "not signed" for any certificate the
  runner's OS trust store does not vouch for (`verifyCertificateChain` false →
  `status: "unsigned"`), a self-signed one included. So a self-signed key —
  the obvious no-cost option — would leave the install warning exactly where
  it is, and the certificate stays an owner decision the workflow does not
  fake. Evidence the macOS path works: the arm64 bundle built and started on
  this Mac passed all `try_bundle.py` checks, before and after signing.

- **`search` finds paraphrases and the other language: an embedding sidecar
  (#17, ROADMAP M3).** `pip install 'memshelf-mcp[semantic]'` and `memshelf
  semantic build --shelf …` write a model2vec index under the state directory —
  never inside the shelf — and from then on `memshelf_search` / `memshelf
  search` fuse the grep ranking with a nearest-chunk ranking by reciprocal
  rank; the response says `mode: hybrid` and each hit says `via: grep |
  semantic | both`. Without the extra, without an index, or with
  `MEMSHELF_SEMANTIC=off` the search is byte-for-byte what it was. The index
  is incremental (unchanged files keep their vectors), `semantic status`
  counts stale files, `semantic drop` removes it. `memshelf search-bench
  --queries FILE` reports hit@1 / hit@k / MRR for grep vs hybrid; on the
  dogfood shelf (30 hand-written paraphrase, cross-language and keyword
  queries) grep found 1 in the top 5, the hybrid 16 — the M3 exit criterion.
  No new MCP tool; the `memshelf_search` description is unchanged (#111).

- **The archive is raw material now: `memshelf tags`, `graph`, `retro`, `fork`,
  `mirror` (#18, ROADMAP M3).** Five read-only views over the episodes already
  on the shelf, `archive/` included. `tags` groups episodes by frontmatter tag;
  `graph` finds cross-episode references — an episode names another by writing
  its id into a section, no link syntax to learn — and reports them with the
  section they sit in, as JSON or Mermaid; `retro --quarter 2026Q3` lists a
  quarter by month and kind with the tags, the most-referenced episodes, and
  every `Open threads` section; `fork --episode ID [--section S]` prints one
  document — INDEX plus the chosen episodes, each block in the recall data
  envelope — that a fresh session can start from, which is what "continue an
  old thread without its history" took by hand before; `mirror --out page.html`
  renders INDEX (± episodes) as one static page with no scripts or remote
  assets, the deliverable of the artifact-mirror experiment (ARCHITECTURE open
  question 8, now answered). No MCP tool was added: every published tool is
  charged to every turn's prefix (#111), and each of these views is read
  outside a session or fed to a *different* one, so the CLI is the surface
  that fits. Exit criterion of #18 met: one real fork on the dogfood shelf
  produced a document the receiving session could continue from.

- **A server nobody greets now leaves on its own (#115, the other half).**
  The orphan of the issue was read as a transport puzzle: `stdin` on
  `/dev/null`, unix sockets on fd 4-7, so "stdin EOF ends the server" could
  not apply. Reading the SDK settled it the other way — mcp 2.0's
  `stdio_server()` *itself* duplicates the wire to a private fd ≥ 3 and points
  fd 0 at `/dev/null` and fd 1 at stderr while serving, so those descriptors
  are what every healthy instance shows, and the transport is classic stdio
  after all. The orphan is simpler than a lost peer: the host spawned it with
  an open pipe and never sent `initialize`. Measured on the host log of the
  reporting Mac since 2026-04-09: 85 `Starting memshelf-mcp` banners against
  57 `initialize` requests — 28 processes that were started and never used.

  Time is the only thing that tells such a process from a slow client, so the
  server now waits `$MEMSHELF_HANDSHAKE_TIMEOUT` seconds (default 60) for
  `initialize`, observed through the SDK's middleware chain, and exits with
  status 3 and one stderr line if none arrives. A greeted server never
  re-arms; stdin EOF ends it as before. `0` disables the deadline. The exit
  is `os._exit`, and that is measured rather than chosen: the transport reads
  stdin on a worker thread with a blocking `readline`, and cancelling the task
  group logged the deadline and then hung exactly like the orphan (probe in
  the PR). The registry record is withdrawn explicitly before the hard exit.
  Covered over the real transport: a silent open pipe ends the process, a
  greeted session outlives the deadline, EOF still exits with 0.

- **`check-shelve-copies.sh --discover` looks for the copies instead of asking
  you where they are (claude-bus#21).** The checker existed, but its acceptance
  — "a comparison you can run with a command" — was only half met: the command
  took paths, and the paths were the missing knowledge. The issue that opened
  the subject could not locate one of the four copies at all, reporting
  `~/.claude/plugins/marketplaces` empty while the skill was live in the
  session; it is materialised in agent containers under
  `~/.claude/skills/synced/<id>/`, which nobody thought to look at. The search
  list now lives in the script, every location it tried is printed, and a host
  that exposes no copy exits `2` with the search list rather than `0` — an
  empty search is not a clean verdict. Named paths still work, may be mixed
  with `--discover`, and a file reached twice is judged once.

- **A second server instance working the same shelf is now noticed (#115).**
  Claude Desktop was observed starting two process trees for one extension
  launch; the orphan lived 25+ minutes with `stdout` and `stderr` on
  `/dev/null`. That descriptor detail rules out the obvious design: a
  "warn at startup if someone is already here" check is printed by the
  *newcomer*, which in the observed incident was precisely the process that
  could not write anywhere — a guard mute on its own red fixture. So every
  instance registers itself in a small per-shelf record kept **outside** the
  shelf (it is a git repository; a stray file would ride into a diff), and the
  instance that is actually being called — hence the one whose descriptors
  lead to the host log — reports the neighbour on its first shelf-scoped call.
  Detection is advisory: it never refuses a call, and an unwritable state
  directory degrades to silence. Scope is stated rather than implied — a
  server that is never called and has no `$MEMSHELF_SHELF_PATH` registers
  nothing, and pid reuse can produce a false positive whose cost is one
  stderr line. `$MEMSHELF_STATE_DIR` moves the registry;
  `$MEMSHELF_INSTANCE_REGISTRY=off` disables it. The other half of the issue
  — a server exiting when it loses its client — is the handshake deadline
  below. (An earlier draft of this entry read the orphan's descriptors as
  "not classic stdio"; that was wrong, see there.)

### Changed

- **`stats` stopped reporting a mass that no window could hold (#110).**
  `approx_tokens` is filled in practice with the *volume of material a session
  moved*, not with *freed context* — a session reads, discards and reads again,
  so the two differ by an order of magnitude. Both were summed under one name
  and fed `shelved_mass`, `compression_ratio` and `realized_savings`. On the
  shelf that raised the issue 30 episodes of 157 each claimed more than any
  shipped window and carried 70% of the total; one claimed 2.4M against a
  measured p90 context of 349K.

  Variant 2 of the issue, so no episode is re-shelved: the claim is clipped to
  a context window before anything is summed, and the two quantities get
  separate names. `shelved_mass` is now Σ min(claim, window) — freed context;
  the raw sum moved to the new `work_volume`; `capped_episodes` and
  `context_window` say what the clip did and with which bound.
  `realized_savings` and the per-recall `saved_tokens` (`episode_mass`) use the
  clipped baseline for the same reason: a recall cannot save context the window
  never held. `banner` names the clip when there was one, and the `stats` tool
  adds `capped_note`.

  The bound resolves explicit argument → `$MEMSHELF_CONTEXT_WINDOW` →
  `DEFAULT_CONTEXT_WINDOW` (200K), plus `--context-window` on the CLI and
  `context_window` on the tool input. 200K is the standard window of the
  clients this shelf is written for, and it reproduces the issue's own
  arithmetic (718:1 → 377:1 there; 739.4:1 → 381.2:1 on the same shelf today,
  now 197 episodes). It errs small on purpose: understating a saving is the
  safer error for a number whose job is to claim one. A client with a larger
  window says so, and `context_window` in the output reports which value was
  used.

- **Megatoken figures printed a trailing `.00` (`_human`).** `f"{x:.2f}M"`
  followed by `.rstrip("0").rstrip(".")` strips nothing: the string ends on
  `M`. So the trim was dead code and every million-scale number read `1.00M`.
  Stripping now happens on the number, suffix appended after. The same
  formatter is duplicated in `core/advisor.py` and had the same dead trim;
  both are fixed and covered.

### Added

- **A cap on tool-description length, and the measurement behind it
  (`tests/test_prefix_cost.py`, #111).** #133 trimmed every description to one
  selection-oriented sentence and moved the long form to `docs/tools.md`;
  nothing then held that in place, and prose next to the code it describes
  grows back a clause at a time. Measured on the `tools/list` payload, the trim
  moved description text 5748 -> 2401 chars (longest tool 890 -> 254) and the
  whole payload 28340 -> 24911 bytes — about 0.9K tokens at 4 chars/token, a
  third of the 2-3K the issue set as the target. The cap is 320 chars, today's
  longest plus room to word a new tool, and below the *pre*-trim median of 367.
  Two neighbours ride along: `docs/tools.md` must cover exactly the published
  roster (the trim is only honest while the long form is complete), and the
  payload must stay dominated by derived schema rather than prose, which is the
  premise for deliberately NOT pinning a total-payload budget here. Run the
  file directly for the per-key and per-tool breakdown.

- **`upstream-unknown`: a checkout with no tracked upstream says so instead of
  answering anyway (main-memshelf#154).** Both the unpushed split and the
  renderer clock need an upstream; a detached HEAD has none, and doctor used
  to fall back to the ledger's age silently and still print a verdict about
  the renderer. Ephemeral agent sessions — where the false verdicts were
  measured — check out a commit, not a branch, so this was the common case,
  not the corner one. Warning, and only on a shelf that has a remote at all:
  a purely local shelf has no renderer to be fair to.

- **`renderer-wait-unknown`: where the arrival cannot be read, `doctor` says so
  (`unknown`, #125).** `git clone` writes no reflog for the branch it sets up
  — measured 2026-09-06: `git reflog show origin/main` in a just-cloned
  repository exits 0 and prints nothing — so in CI and in the ephemeral agent
  sessions where #154's false verdicts were collected, nothing local records
  when work reached the remote. The commit date still caps the wait from
  above, nothing bounds it from below, and «the renderer is stopped» is not a
  fact that checkout owns. Reported at the third level rather than folded into
  either «ok» or «error», with the redirect that answers it: the renderer's own
  job run (queued, failing, disabled).

### Changed

- **`derived-stale` measures how long the renderer has HAD the work, not how
  long the ledger has sat still (main-memshelf#154).** The old clock was
  `ledger.tsv`'s last commit, which answers a different question: on a shelf
  rendered by a bot on a shared CI farm, an episode pushed twenty minutes ago
  while the bot's run waits in the queue produced «the renderer is not
  lagging, it is stopped» — true about the ledger, false about the renderer.
  Measured on main-memshelf 2026-09-05 and again 2026-09-06, both times with
  the `shelf-derived` run visibly `queued`. A renderer that has held an
  episode past the threshold is still an error, which is the case #89 was
  built for; a shelf with no upstream has no renderer to be fair to and keeps
  the ledger clock.

- **…and it reads that arrival from the reflog, not from the episode's commit
  date.** The first cut of the clock above took `git log -1 --format=%cI
  <upstream> -- <episode>`, which is when the episode was *written*. On this
  shelf the two are routinely a working day apart: the owner's machine runs
  «shelve now, push when confirmed», so shelve-in-the-morning /
  push-in-the-evening is the normal day. Measured on a throwaway origin
  2026-09-06 — commit 11:33, push 20:33, `%cI` on `origin/main` still 11:33 —
  and `git pull --rebase` does not launder it, because with the remote unmoved
  there is nothing to replay. At main-memshelf's 6h threshold that is a fresh
  `derived-stale` error five minutes after a healthy push, whose documented
  response is the manual `rebuild` the #58 split exists to prevent. The clock
  now brackets the arrival: the commit date bounds the wait from above, this
  clone's reflog for the upstream ref from below, and an entry written by this
  clone's own push dates it exactly.


- **Tool descriptions in the MCP schema are one selection-oriented sentence
  each; the long form moved to `docs/tools.md` (#111).** Tool schemas ride in
  the static prefix of every session where the server is connected, whether or
  not a tool is called, so every word of a description is re-read each turn.
  Measured over the stdio harness on Linux: description text 5 748 → 2 401
  chars, `tools/list` payload 28 410 → 24 981 bytes; the rest of the payload is
  the input schemas. Names, signatures and behaviour are unchanged; nothing
  from the old text is lost — it is in the reference doc, linked from README.
  The cold-start prefix measurement the issue asks for is the owner's.

### Added

- **`adapters/claude-code/check-shelve-copies.sh` — сверка копий скилла `shelve`
  командой (claude-bus#21).** Четыре копии расходились шестнадцать дней на одном
  дефекте — `git add -A` в шаге 7 — потому что их ничто не сверяло; а приёмка
  «grep не находит `git add -A`» красила бы ровно починенные копии: они называют
  команду, чтобы запретить её. Скрипт принимает любые пути и роняет копию, где
  blanket-стейджинг (`git add -A|--all|-u|--update|.`, `commit -a`) предписан —
  в code-fence или во фразе без отрицания, — либо нет ни одной строки, стейджащей
  эпизод по пути. `tests/test_shelve_skill_step7.py` пинует упакованную копию и
  красную фикстуру со старым шагом 7 — гард умеет провалиться.
- **`shelve --publish` / MCP `publish`: эпизод покидает контейнер веткой
  (#118).** Режим для полки, чей `main` принимает людей только через PR:
  отказ такого push — политика, он приходит после конца эфемерной сессии, и
  повтор #108 умирает той же смертью. Publish пушит коммит эпизода как
  `HEAD:refs/heads/shelve/<slug>` — чекаут веток не переключает, recall
  продолжает отвечать с этого клона; отчёт несёт ветку, sha после push и
  compare-ссылку в один клик. Приёмка — на настоящем bare-origin с
  pre-receive-хуком, отвергающим `main`. Autopush-хук адаптера claude-code
  при отказе прямого push падает в спас-ветку `shelve/autopush-<utc>`;
  `MEMSHELF_AUTOPUSH_MODE=branch` не пробует обречённый push вовсе.
- **Свежесть — находки `doctor` (#125, закрывает открытый выбор пробы; #103).**
  `served-code-differs` (error) — каталог, из которого исполняется этот
  doctor, хеширован in-process и не совпал с эталонным чекаутом
  (`$MEMSHELF_CHECKOUT`, иначе `memshelf-mcp` рядом с полкой);
  `not-a-release` (warning) — обслуживающий вызов потребитель собран с
  локальным сегментом PEP 440; `freshness-unknown` — новый уровень находок
  `unknown` со своим счётчиком в отчёте: «не знаю» не сворачивается в «ok».
  Разрыв (a) «смержено, но не выпущено» в doctor не попадает (20 суток
  непрерывного шума о нормальном состоянии — по замеру) и прибит тестом;
  осознанная проба доступна как `memshelf freshness`. Цена: ~2 мс на фоне
  ~0.5 с `check_shelf`.
- **`doctor` различает «эпизод не запушен» и «бот встал»
  (main-memshelf#154, вариант 3).** Неучтённые эпизоды делятся по
  upstream-рефу: не присутствующие на `origin/<branch>` получают warning
  `episode-unpushed` с починкой (push → fetch → повторный doctor) и не
  питают `derived-stale` — рендерер судится только по тому, что мог видеть.
  Ложный вердикт 2026-08-21 воспроизведён тестом.
- **Контракт слага получил точку принуждения (#101).** Недатированный слаг
  нового эпизода отвергается до записи (`SlugContractError`) с форматом и
  готовой исправленной формой; префикс обязан быть правдоподобной датой.
  Amend легаси-эпизода под недатированным именем работает — контракт
  стережёт новые имена, не доступ к старым.
- **Выдача `shelve` описывает полку, которая есть (#98, #99).**
  `shelf_totals` называет источник (`as_of: last-rebuild`), кладёт рядом
  правду диска (`episodes_on_disk`) и признак расхождения (`derived_stale`);
  поле `next` называет одно действие, доводящее производные до эпизода
  (push на полке с ботом / rebuild отдельным коммитом без бота). Докстринг
  `memshelf_shelve` больше не обещает запись строки реестра — и это прибито
  тестом.

- **Происхождение `approx_tokens` стало данными: `approx_tokens_source`
  (#79, #113; решение владельца 2026-09-01).** Число — вход головных метрик
  полки, и ничто в данных не отличало измеренное от прикинутого — и от
  неизмеренного вовсе, которое приходило арифметически работающим нулём.
  Теперь: число не передано → `approx_tokens: 0` + `source: unmeasured`
  (отсутствие замера выразимо и не выглядит измеренным нулём); передано без
  оговорок → `estimate` (честный дефолт: именно это вызывающие и передают,
  методология M0); `measured` — явное утверждение вызывающего. Источник с
  числом-которого-нет — противоречие и отказ. Поле едет во frontmatter
  (откуда rebuild рендерит реестр); ledger сохраняет шесть колонок
  shelf-spec v0 § 4.4 — колонка появится со спекой, данные копятся уже
  сейчас. Легаси-эпизоды без поля — легаси, не один из трёх исходов.
  Баннер stats называет массу оценкой там, где её читают
  (`holds ~… est.`) — дешёвая половина вреда #79 закрыта немедленно.

### Changed

- **`docshelf-mcp` — пол 0.4.1.** Его перечисление перестало считать
  сплит-файлы документами и само репортит сплит-каталоги; расхождение
  INDEX от легаси-сплита вылечено апстримом, и тест #109-мира переписан
  под вылеченное поведение (старый ассерт `stale-index` падал на любой
  свежей установке — CI ставит зависимости свежим резолвом).
- **`recall` логирует по умолчанию (#112, п. 4).** MCP `log=true`, CLI
  `--log` включён (`--no-log` — чтение без следа): без счётчика нельзя
  узнать, взялась ли привычка чтения. Попутно обезврежена мина, жившая и
  под опциональным флагом: `recall-log.tsv` трекается полкой, и грязный лог
  блокировал следующий `shelve` через preflight — dirty-гард теперь
  исключает ровно этот файл (append-only телеметрия, рендерер её не
  трогает), контрольный тест держит гард для всего остального.
- **CI гоняет объявленные концы диапазона (3.10 и 3.13), релиз прикладывает
  `.mcpb`-бандлы к GitHub-релизу (#87, частично).** uv-бандл и
  linux-standalone собираются и linux-вариант запускается тем же живым
  чек-скриптом, что на PR; macOS-standalone кросс-собирается без запуска.
  Подпись бандлов остаётся открытой в #87 (нужен сертификат — решение
  владельца). Первый прогон job'а покажет только следующий тег: release.yml
  на PR не запускается.
- **Публичная поверхность — §0 аудита #81 закрыт.** Три ссылки, уходившие из
  `docs/` и дававшие 404 на отрендеренном сайте (`M0.md`, `demo.md` ×2), ведут
  на GitHub абсолютно; `[project.urls]` получил `Documentation`, `Changelog`,
  `Measured results` (уедут на PyPI следующим релизом); `server.json` несёт
  `websiteUrl`. Открытыми в #81 остаются yank 0.1.0 и настройки репозитория
  (§4) — сторона владельца.

### Fixed

- **Отвергнутый вызов доезжает до клиента конвертом, а не транспортной
  ошибкой (#121).** Все инструменты типизированы как `str`, и mcp 2.x
  публикует для них `outputSchema` `{"result": …}`, который клиентский SDK
  проверяет на каждом ответе — включая собранный руками конверт ошибки в
  `call_tool`. Без `structuredContent` клиент отвергал ответ до того, как
  вызывающий видел конверт («has an output schema but did not return
  structured content»), — ровно на невалидных аргументах, в том числе на
  штатном «no shelf to work on» без `shelf_path`. Теперь конверт идёт и
  текстом, и структурной копией; регресс-тест гоняет сценарий по stdio
  настоящим клиентом — in-process контрактные тесты провода не пересекали
  и оставались зелёными.
- **`shelve --amend` достаёт архивные эпизоды (#117).** Слаг за роллапом —
  эпизод, а не опечатка: правка идёт на месте в `archive/docs/` тем же
  конвейером; обычный shelve поверх архивного слага отвергается с
  архивным путём (дверь «один слаг в двух местах» закрыта); смена kind у
  архивного — явный отказ, а не молчаливый переезд через границу архива.

### Added

- **Проба свежести потребителей: `core/freshness.py` (#125).** Дважды за один
  день правка была смержена и не действовала — сначала полку обслуживал старый
  бинарь из pipx, потом расширение Claude Desktop, отставшее от main на 121
  строку, — и оба раза это нашлось случайно, при разборе постороннего симптома.
  Номер версии молчал: у расширения и у пакета он одинаковый и не двигался с
  момента сборки.

  Проба спрашивает потребителя его же интерпретатором и не про номер, а про
  каталог: что импортируется, каков хеш обслуживаемого кода (по исходникам,
  мимо `__pycache__`, так что пропавший файл виден так же, как правка внутри
  файла), какие версии дистрибутивов установлены. Разрывов три и называются они
  порознь: `(a)` смержено, но не выпущено — коммиты в `src/` после последнего
  тега; `(b)` выпущено, но не установлено — `not-a-release` на локальном
  сегменте PEP 440, которым помечается ручная сборка; `(c)` установлено, но не
  обслуживается — `served-code-differs` по хешу против эталонного дерева.

  Третий исход обязателен и не сворачивается: потребитель, которого не удалось
  опросить, — `consumer-unprobed`, репозиторий без единого тега — `UNKNOWN`, и
  `UNKNOWN` бросает `TypeError` при попытке привести его к `bool`, чтобы «не
  знаю» нельзя было молча прочитать как «всё хорошо». Пустой список
  потребителей — тоже не «все свежие»: `main()` возвращает 2.

  Модуль только читает: ни установок, ни записи, ни сети. Запускается руками —
  `python -m memshelf_mcp.core.freshness <репозиторий>`. Чем именно он должен
  срабатывать сам (находка `doctor`, движущаяся версия расширения, релизный
  ритуал) — открытый выбор в #125.

### Fixed

- **`shelve` no longer lets docshelf split an episode into section files, and
  `prune-splits` removes the ones older versions left (#109).** docshelf splits
  any document past 50 KiB with two or more H2 headings into
  `docs/<category>/<slug>/NNN-*.md`; `shelve` stages the episode path alone, so
  those files never entered the repository. The shelf's derived layer stopped
  being a function of its committed episodes: this working copy rendered
  `INDEX.md` with a section block the bot's checkout could not produce, so
  `doctor` reported `stale-index` — correctly, permanently, and through every
  successful bot run. Measured on a shelf with a 53 KB episode: the warning
  survived regeneration, the prescribed `run rebuild_index` wrote ten INDEX
  lines pointing at three paths with zero tracked files (broken links, reverted
  by the bot on its next pass), and `search` returned
  `docs/sessions/<slug>/003-decisions.md` — an address `recall --id` rejects
  and no other machine has. Reproduced from scratch on a shelf whose
  `.gitignore` has no rule for split directories: the ignore rule was never the
  cause, the single-path commit was.

  Nothing read those files. `recall --section` slices the section out of the
  episode (`core/recall.py::_slice_section`), and an A/B on copies of a real
  183-episode shelf, with and without the directory, returned byte-identical
  output from `recall`, `recall --section`, `index` and `stats`; only `doctor`
  and `search` differed, and both differed for the worse. So `shelve` now passes
  `split=False` and one episode stays one file.

  For shelves that already carry such directories: `memshelf prune-splits`
  (CLI only, dry run by default, `--apply` to delete). It removes only a
  directory that sits beside an episode of the same stem, on a git shelf, with
  nothing inside it tracked — a shelf that committed its sections is coherent
  and is reported instead of touched. `doctor` reports the untracked ones as
  `local-split-dir` and names the command.

  The `fix: "run rebuild_index"` hint that publishes those broken links lives
  in docshelf and is filed there.

### Changed

- **The INDEX budget is a function of shelf size, not a constant — and
  `index-bloat` no longer prescribes a rollup.** `INDEX_BUDGET_TOKENS = 2500`
  is replaced by `index_budget(entries) = INDEX_BASE_TOKENS +
  INDEX_TOKENS_PER_ENTRY × entries` (200 + 80×N).

  The old constant could not be met. INDEX lists episodes, so its size is
  O(episodes) by construction, and a fixed ceiling stops being reachable once a
  shelf passes it — at ~30 episodes here. The only mechanism that lowers the
  number afterwards is `rollup`, and `doctor`'s advice said exactly that ("roll
  up old episodes"), so a shelf past thirty episodes was permanently in
  violation with archiving live memory as its only compliant move. Measured on
  the author's 113-episode shelf: INDEX 9365 tokens against a budget of 2500,
  with a structural floor of ~3800 even with every description deleted and the
  link de-duplicated. What was actually wrong was per-line: descriptions were
  43% of the file.

  The constant also mis-converted its own source. ROADMAP M2's "~10 KB at
  chars/4 = 2500 tokens" holds only where one character is one byte; this
  shelf's Cyrillic runs ~1.42 bytes per character, so the two clauses named two
  different budgets (10 KB ≈ 1800 tokens, 2500 tokens ≈ 14 KB).

  On a linear budget, over budget can only mean *fat entries*, so the finding
  now reports the per-entry price against its allowance, and its fix is to trim
  and `rebuild`. A rollup removes entries and their allowance together and
  cannot move that price — asserted in
  `test_a_rollup_does_not_buy_headroom_it_did_not_earn`.

- **`rollup` is proposed for size, on its own trigger.** The advisor fires it
  at `INDEX_CONTEXT_SHARE` (3%) of the caller's stated window rather than off
  `index-bloat` — a share, so it scales with the host instead of repeating the
  fixed-constant mistake. When a shelf has both problems the advisor says so
  and says the rollup will not fix the other one. `advise` now also reports
  `index_budget_tokens` and `index_entry_tokens`.

  One term of the per-entry allowance is not ours to shrink: docshelf renders
  each entry's filename twice, as the link label and inside the path, which is
  ~1500 tokens of pure duplication on a 112-entry shelf. Filed as
  docshelf-mcp#96; when it lands, `INDEX_TOKENS_PER_ENTRY` drops from 80 to
  ~67.

### Fixed

- **The description cap applied to the branch nobody used.** `shelve` computed
  `description if description is not None else _first_sentence(digest)`, and
  only `_first_sentence` truncated (at 200 chars) — so an explicitly passed
  description, which is what callers pass, was written through unmeasured. The
  author's shelf carried 15 descriptions past 200 characters, the longest 420.
  There is now one cap, `MAX_DESCRIPTION_CHARS = 120`, applied by
  `clamp_description` on both the write path and the render path
  (`rebuild.render_meta`). Capping on render as well is what lets a shelf of
  already-oversized descriptions come back under budget from one `rebuild`,
  without rewriting an episode: the episode stays the source and keeps its
  text, the derived line is what is paid for. Truncation is word-aware, marked
  with an ellipsis, and reported as a `shelve` warning.

### Documentation

- **Said in the docs what only the code comments knew: `no-ledger-row` and
  `stale-index` right after a `shelve` are normal on *every* branch, `main`
  included** (#80). The shelf's own guidance excused them "on a branch", a
  reader on `main` read that literally, rebuilt and committed the derived files
  by hand — and got the merge conflict #58 exists to prevent. README and
  ARCHITECTURE now state the intermediate state, its branch-independence, and
  the one action that must not be taken; `doctor`'s own `fix` line says the same
  where a reader actually meets the finding.

### Added

- **The `derived-stale` threshold is now the shelf's to pick:
  `memshelf doctor --derived-stale-hours N` and `derived_stale_after_hours` on
  the `memshelf_doctor` tool** (#89, main-memshelf#137). The check shipped with
  its day-long default reachable only from Python — `check_shelf` had the seam,
  the CLI and the MCP tool did not — so every shelf was stuck with 24 hours no
  matter how fast its renderer normally answers. A day is exactly the delay
  that hid the 2026-08-13 renderer outage on the dogfood shelf; that shelf now
  records 6 hours, and other shelves can pick their own number without editing
  the library. Default unchanged.

- **`doctor` tells a lagging renderer from a stopped one: `derived-stale`**
  (#89). `no-ledger-row` meant two things — *the renderer has not run yet*
  (normal one second after a shelve, resolves itself) and *the renderer cannot
  run* (nothing resolves it, and every shelve adds to the pile). A warning that
  means both means neither, and it is self-concealing: the shelf's rules
  correctly say the fresh case must not be hand-fixed, so the documented
  response to the only visible symptom of a dead renderer was to ignore it.
  Nine episodes accumulated that way on the dogfood shelf before anyone looked.

  Episodes uncounted **while `ledger.tsv` itself has not been rewritten for
  `DERIVED_STALE_AFTER_HOURS`** (a day) is now one shelf-level error naming the
  episodes. The clock is the commit that last touched `ledger.tsv` — not the
  episode dates, which say nothing on an unmerged branch, and not the file
  mtime, which a fresh clone rewrites. The per-episode warnings are unchanged;
  they are right about the fresh case.

  `check_shelf` grows `now=` and `stale_after_hours=` because a guard about
  elapsed time has to be drivable to fail at all. Run against the live shelf it
  was written for: `error derived-stale — 10 episode(s) have no ledger row and
  the derived layer has not been rewritten for 32h`.

- **memshelf installs into Claude Desktop as an `.mcpb` extension** —
  `adapters/claude-desktop/`. Two bundles, because Claude Desktop ships a Node
  runtime and not a Python one, and macOS's own `python3` is 3.9, below this
  project's floor: an ~85 KB bundle on `server.type: "uv"` (manifest 0.4, the
  host provides Python) and an ~23 MB one on `server.type: "python"` (manifest
  0.3) carrying a pruned python-build-standalone interpreter plus every
  dependency. Neither needs anything installed on the machine.

  `build.py` generates the manifests rather than storing them: the version comes
  from `__init__.py` and the tool roster is parsed out of `server.py`, so a tool
  added or renamed cannot go missing from a bundle. docshelf is vendored without
  its dependency tree — it declares `pymupdf4llm`, ~200 MB of PDF ingestion that
  a memory shelf never reaches, and memshelf imports one docshelf module that
  needs none of it.

  `try_bundle.py` checks a built bundle by *starting* it: it unpacks the zip,
  expands the manifest's own `${__dirname}`/`${user_config.*}` templates, spawns
  exactly the command `mcp_config` declares and speaks MCP to it. That is what
  catches an over-pruned interpreter, wheels built for the wrong ABI, or a
  `mcp_config` path pointing at a file that is not in the zip — none of which
  `mcp validate` can see. The `linux-x86_64` build target exists so that path
  can be run on a build machine and in CI.

- **A default shelf: `$MEMSHELF_SHELF_PATH`.** Every shelf-scoped tool input now
  accepts an omitted `shelf_path` and falls back to that variable, so a packaged
  host — which can only configure an extension through the environment — can
  carry one global shelf. Precedence is the point: an explicit `shelf_path`
  always wins, which is how a project pins a shelf of its own while the setting
  covers everything else. Neither present stays an error, now one that names the
  variable to set instead of writing to `""`.

  **The CLI honours it too** (#86). It landed MCP-side first, and an asymmetry
  where the variable works for the tools and is ignored by the CLI reads as a
  bug to whoever sets it — the CLI being the documented portability surface, and
  so the one most likely to be scripted around. `--shelf` is optional on every
  subcommand, resolved through the same `default_shelf_path()`, and an implicit
  shelf announces itself on stderr (`memshelf: shelf from $MEMSHELF_SHELF_PATH:
  …`). The announcement is what makes it safe: the footgun in a script is
  silence, not the fallback. Neither present exits 2 naming both ways to fix it.

## [0.2.0] — 2026-08-04

Cut because **the published 0.1.0 has a dead MCP server entry point.** That
sdist declares `mcp>=1.2.0` with no ceiling and its `server.py` imports
`mcp.server.fastmcp`, which 2.0.0 removed — so a fresh `pip install
memshelf-mcp` resolves mcp 2.x and the `memshelf-mcp` console script dies at
import with `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`. The
`memshelf` CLI kept working, because `cli.py` never imports the server; that is
why a smoke test of the installed package looked fine. The code fix (the SDK
2.x port and the major ceilings below) has been on main since; only the release
was missing.

### Fixed

- **`serverInfo.version` was empty in every handshake** (#83). `MCPServer` takes
  a `version` keyword and nothing passed it, so hosts displayed memshelf without
  a version — and the defect was invisible from inside the process, where the
  SDK's default empty string keeps every test green. The assertion now lives in
  the stdio test that drives a real client, and compares against `__version__`:
  with the same code shipping five ways (PyPI, uvx, plugin, two bundles), "which
  build is this" is the question `serverInfo` exists to answer.

- **`shelve --amend` could not change an episode's `kind`, and blamed the slug
  for it** (#90). The target was resolved from the *new* kind's category and
  looked for only there, so a kind change always read as `AmendTargetMissing:
  no episode … on this shelf`. That is the one correction amend is genuinely
  needed for — `kind` decides which sections `doctor` demands — and the
  workaround that did work (shelve without `--amend`, then delete the old file
  by hand) left the same episode in two categories, and two ledger rows for one
  slug, whenever its second half was skipped.

  A slug is the ledger key for the whole shelf, so the lookup now spans
  categories: a kind change moves the file, stages both ends in the commit, and
  reports `moved_from`. The same lookup makes the non-amend case honest —
  shelving a slug that already exists under a different kind is now refused with
  the path it was found at, instead of quietly writing a second copy.

- **`resolve` counted ledger rows by spelling, not by meaning** (#78). The
  union compared whole strings, so one row written with and without its
  trailing empty `notes` column counted as two — the pair that survived a live
  `resolve` on the dogfood shelf and had to be deleted by hand. Counting now
  runs on the cells with trailing empties dropped, and the **widest** spelling
  is the one written: `ledger.tsv` has six columns (shelf-spec v0 § 4.4) and
  `doctor` calls a five-cell row malformed, so preferring the narrow spelling
  would trade a duplicate-row finding for a malformed-row finding.

  Only trailing empties are normalised — a middle empty cell shifts every
  column after it and stays a real difference. Both that and the #62 invariant
  (identical rows are events, never collapsed) have their own tests.

  The issue's open question — would `doctor` have caught the pair? — is now
  answered by two tests rather than by reasoning: **yes, but not by the rule
  one would expect.** The pair is five cells against six, so the column-count
  check fires and skips that row before the `episode_id` uniqueness check
  (#63) can see it. Repair the column count by hand and the duplicate check
  takes over. Either way the shelf is blocked; the message an operator reads
  differs.

- **The "return errors, never raise" contract did not cover bad input** (#85).
  Validation runs before a wrapper is entered, so a malformed call left as plain
  text (`Error executing tool …: 1 validation error …`) and a caller written
  against the documented envelope met a `JSONDecodeError` — which is how this
  was found, in the desktop bundle check. The class is not exotic: it is every
  bad call a model makes, plus the ordinary "no shelf configured yet" a fresh
  install hits first. Validation failures now leave through the same
  `{"status": "error", …}` envelope, naming `ValidationError` as the type.

  The contract test could not have caught it — `_placeholder` builds only valid
  inputs — so it grew two invalid-input cases that drive `call_tool` rather than
  the wrapper functions. Both fail against the previous code.

- **A flat argument object is accepted as well as the nested one** (#84).
  Callers who wrote arguments the way nearly every other MCP server publishes
  them got an error about a field called `params` that appears nowhere in the
  tool's documented interface. The **published** schema is unchanged — whether
  it should flatten is a wire-contract decision, and #84 stays open for it; this
  only makes guessing wrong survivable.

- **The parent `INDEX.md` failure was still silent — the earlier fix was half
  of one.** `rollup` and `purge` called `rebuild(root)` without binding its
  return value, so the `RebuildReport.warnings` it already collects (including
  `INDEX.md not rebuilt: …`) went on the floor *one line above* the archive
  warnings that were being carefully forwarded. The parent INDEX is the file
  that rides in **every** session, so losing its failure notice mattered more
  than losing the archive one. Both call sites now extend from both rebuilds;
  the regression test demands two distinct INDEX warnings and fails if either
  is dropped. Found by an adversarial read of this branch's own diff.

- **Every rollup ever produced linked to a path that does not exist.** The
  rollup episode lands at `docs/topics/<slug>.md`; the archive sub-shelf sits
  at the shelf root. The body was written with a bare `archive/INDEX.md`, which
  a Markdown reader resolves against the episode's own directory — i.e.
  `docs/topics/archive/INDEX.md`. Dead, in every rollup, since the feature
  shipped.

  Not a cosmetic typo: this pointer *is* the rollup's promise. Collapsing N
  INDEX lines into one is only acceptable because the originals stay
  reachable, and that claim is made by this single link. Now `../../archive/
  INDEX.md`, with the label still showing the shelf-root path because that is
  what a reader would type. The regression test resolves the href from the
  episode's own directory rather than matching the expected prefix — a test
  that only looked for `../../` would pass on a link wrong in some new way.

  Found by a portfolio-wide sweep for relative Markdown links that point at
  nothing (3723 links checked across 28 repositories).


- **`rebuild_archive_index` swallowed its failure, and `resolve` reported the
  resulting stale file as regenerated.** The archive INDEX rebuild was wrapped
  in a bare `except Exception: pass` justified as "a shelf without docshelf
  keeps its files" — but `docshelf-mcp` is a hard dependency here, and eight
  other modules import the same symbol unguarded, so the case it defended
  against cannot occur. What the handler actually caught was every real
  failure, silently.

  The damage showed up one caller away. `resolve` decided what to report with
  `if (root / "archive" / "INDEX.md").is_file()` — which answers "a file is
  there", not "we wrote it". A failed rebuild plus a stale INDEX from an
  earlier run therefore produced `regenerated: ["archive/INDEX.md"]`: the
  caller's one field for *what actually happened* said the opposite of the
  truth, on the conflict-resolution path where the shelf's own working rules
  tell the agent to trust the tool.

  `rebuild()` already funnelled the identical failure into `report.warnings`;
  the archive path was the odd one out. It now returns warnings instead of
  `None`, `RollupReport` and `PurgeReport` carry a `warnings` field through to
  `as_dict()`, and `resolve` claims the file only when the rebuild reported
  nothing wrong. Two regression tests cover both halves; both fail against the
  previous code.

### Changed

- **Ported the server to MCP SDK 2.x.** `FastMCP` (`mcp.server.fastmcp`) became
  `MCPServer` (`mcp.server.mcpserver`) in 2.0.0; the `@mcp.tool` decorator kept
  its `name`/`annotations` keywords, so the port is two lines. The pin moves to
  `mcp>=2.0.0,<3` — a **floor**, not a raised ceiling: a 1.x install now fails
  at import.

  Done in step with `docshelf-mcp`, which ported the same night: memshelf
  depends on it, and a hard floor on one side against a hard ceiling on the
  other is an unsatisfiable pair (`pip install` of both from git returned
  `ResolutionImpossible` before this change).

### Added

- **`tests/test_stdio_protocol.py` — a real client over the real transport.**
  Three tests: handshake plus tool roster, a tool call whose answer must carry
  this shelf's episode, and a silent server that must time out instead of
  hanging.

  They exist because the in-process suite cannot see the server. Measured, not
  assumed: replacing `@mcp.tool` with a no-op decorator — all 14 registrations
  gone, so a client sees an empty server — leaves **253 in-process tests green**
  and fails only these. `test_server.py`'s `assert callable(getattr(server,
  tool))` passes too, because a no-op decorator returns the function unchanged:
  the assertion that reads like "the tools are registered" checks only that the
  functions exist.

- **`python -m memshelf_mcp`** entry point, mirroring docshelf. The console
  script is not always on PATH — bare checkout, unactivated venv, a client
  config that spawns the interpreter — and this is the path the protocol tests
  drive, so what they exercise is what a desktop client uses.

### Fixed

- **`rebuild` on a misspelled path created a second shelf and called it ok.**
  The writers create their parents, so a typo in `--shelf` did not fail: it
  made a fresh tree with an empty ledger and INDEX, answered `ok=True`, and
  left the real shelf untouched — the operator reads "ok" and believes the
  derived files were regenerated. `rebuild` now refuses a path that is not an
  existing directory. Existence only, deliberately: shelves in the wild differ
  (some carry `.docshelf.json`, some only `shelf.yml`), and a marker check
  would reject working shelves to catch a typo.

- **`purge` answered a misspelled path with "nothing expired".** Same shape,
  worse consequence: a retention sweep that never looked reported
  `count: 0, applied: False`, which is indistinguishable from a healthy shelf
  with nothing to drop. Same guard, same reason.

- **The rebuild report claimed a chart it had not drawn.** `write_chart`
  returns `None` when the ledger has no rows, but `"stats.svg"` was appended
  to `written` unconditionally — a small lie in the one field a caller reads
  to find out what happened.

- **The digest contract was checked after the write, and nothing could fix it**
  (#71). `shelve` printed `digest_warnings: ["thin"]` only once the episode was
  written, the ledger row accounted for and the auto-commit made — and then
  offered no way to correct it: re-shelving the same slug raised
  `DocumentExistsError`, and docshelf's `overwrite=True` was never plumbed
  through. All three remaining exits were bad: a new slug duplicates the episode
  and its ledger row, a hand-edit bypasses the redaction pass and the shelf's own
  «write with the tool, not by hand» rule, and leaving a weak digest devalues the
  episode — the digest is the only thing read at recall before fetching the body.

  Same family as #62–#66: the contract is checked after the action, and the
  failed check rolls nothing back.

  - `shelve --amend` / `amend=True` rewrites an episode already on the shelf
    under the same slug. The whole pipeline runs again — redaction, the digest
    contract, composition — so an amended episode is exactly as guarded as a
    fresh one. Since #58 the ledger row is rendered by `rebuild` from the
    frontmatter, so rewriting the one episode recomputes the one row rather than
    adding a second.
  - Amending a slug that is **not** on the shelf is an error, not a create. The
    overwhelmingly likely cause is a mistyped slug, and a silent create leaves
    the author believing they fixed an episode that still carries the old text.
  - A plain `shelve` onto an occupied slug still refuses — amend is opt-in,
    never the default — but the message now names `--amend` instead of pointing
    at a Python kwarg the CLI user cannot pass.

- **The validator was unreachable without writing** (#71). `memshelf lint-digest`
  runs the same Layer-3 check with no side effects, so a digest can be checked
  while it is still being written rather than by way of a throwaway shelve. Reads
  `--digest`, `--digest-file` or stdin; exits non-zero on errors, and `--strict`
  makes warnings count too. The default stays permissive deliberately: a pure
  reference digest legitimately carries no decision cue, and `thin` must not turn
  into a blocking dialog. Also exposed as the `memshelf_lint_digest` MCP tool.

- **`address` could name a file that was never written.** docshelf writes the
  episode to `slugify(slug, max_len=80)`, while `shelve` assembled its returned
  address from the raw slug. For a slug that is not already slug-shaped the two
  part ways: `2026-08-03-Проверка Слага` lands at
  `docs/topics/2026-08-03-проверка-слага.md`, and the caller is handed a path
  that does not exist. The auto-commit stages that non-path, so `git add` finds
  nothing and the episode stays **untracked** while `shelve` returns without
  raising — in an ephemeral session, the episode lost with the container.
  There is now one derivation of the path, feeding the amend guard, the returned
  address and git staging alike.

### Fixed (one family, all five found by running the tool, not by its tests)

Five defects reported over 2026-08-01 share a shape: the tool finishes, reports
success, and leaves an artifact it would itself call broken.

- **`resolve` regenerates derived paths instead of merging them** (#64).
  After #58 `ledger.tsv`, `INDEX.md`, `stats.svg` and `docs/*/.meta.json` are a
  pure function of `docs/` ⊕ `archive/docs/`; a union of two versions is not
  the sum of two truths. The live 2026-08-01 collision revived 16 `.meta`
  entries whose episodes had moved into `archive/` and doubled 30 ledger rows
  whose `digest_tokens` had been restated — and `resolve` answered
  `status: ok`. It now calls `rebuild` plus `rebuild_archive_index` (the
  archive keeps its own INDEX, which `rebuild` does not touch). Regression test
  builds the conflict on a shelf with a non-empty `archive/` — the class the
  old tests could not reach.
- **`_union_tsv` is a three-way multiset union** (#62). It survives only for
  `recall-log.tsv`, the one file nothing regenerates; its rows carry no
  timestamp, so two sessions recalling the same section write byte-identical
  rows and a set union silently undercounted the savings the log measures.
- **`doctor` validates the register itself** (#63, #65, #66): `episode_id`
  uniqueness plus the column format of shelf-spec § 4.4 (header, column count,
  date, mode, numeric columns), emitted under the spec's own
  `ledger-malformed`. 30 duplicate rows and a `span` interval in the date
  column had both passed with 0 errors, which is how they reached `main` — the
  shelf rule is "doctor clean ⇒ safe to push".
- **The ledger's date column is the shelve date, never `span`** (#65, #66).
  `date or span` printed intervals into a spec-constrained field; the fallback
  is now the slug's date prefix, and failing that the column is left empty so
  `doctor` says so out loud. `--adopt` dates every episode that lacks one
  rather than only those with a row in the old ledger — the episode that
  arrived past the migration was the mine.
- **`shelve` restores the `.meta.json` sidecar** (#69). `add_document` wrote
  the category sidecar behind the contract's back, leaving a derived path
  dirty: committing it trips the shelf's own PR guard and puts a latin slug
  where the display title belongs, and not committing it trips generic
  "nothing uncommitted" hooks. A clean tree after a shelve now holds exactly
  one new file.

### Fixed (the digest-grounding guard was measuring the wrong thing)

- **`digest-body-mismatch` compares stems, not whole tokens.** Russian
  inflects by suffix, so exact matching read «партии»/«партия» and
  «студентом»/«студента» as unrelated words: on a Russian shelf the guard
  undercounted grounding systematically, which is a property of the language,
  not of the digest. The live shelf carried four such warnings; on one of them
  eleven digest words had same-root counterparts in the body that exact
  matching threw away. After the change the same shelf reports one warning
  across 63 measured episodes, with a median grounding of 68%. A positive
  control keeps the guard armed: an unrelated digest over the same body still
  scores 8% and still fires.
- **Pure digits stopped counting as shared vocabulary.** The docstring always
  said they were excluded; the filter was missing, so every episode on a dated
  shelf shared `2026` with every other.

### Added (#14 — the context advisor)
- **`memshelf advise` / `memshelf_advise`** — "where did my window go?"
  (MANIFEST hero scenario 2). Reports the breakdown — static overhead,
  memshelf's own standing cost, live topics, reclaimable — and ranks
  `shelve` / `drop` / `rollup` **proposals**. It writes nothing.
- The window breakdown is a caller **input** (ARCHITECTURE open question 7,
  now closed): a library cannot see the window it is asked about, and a
  parser for one host's `/context` output would rot with that host's next
  release. Same split as `shelve` and `rollup` — the model supplies the
  judgement, the tool supplies what a self-assessment cannot:
  - its own overhead, measured (INDEX + digests), instead of leaving itself
    out of the picture;
  - **verification of every "already shelved" claim** against the actual
    episodes — a claimed `episode_id` that isn't on the shelf is refused
    loudly and becomes a shelve candidate, because acting on it would drop
    content nobody stored;
  - arithmetic net of what shelving costs forever (~200 tokens of digest and
    INDEX line per episode), and no proposal at all below 2000 tokens, where
    the trade stops being worth making;
  - a deterministic ranking — the M2 exit criterion ("proposals accepted,
    not overridden") is unmeasurable against a heuristic that reshuffles.
- When `INDEX.md` is itself over `doctor`'s budget, the advisor answers its
  own `index-bloat` warning with a concrete `memshelf rollup --until <date>`,
  computed by walking the oldest episodes and adding up **what each one's
  INDEX line actually costs** — entries differ by more than a factor of two,
  and an average both picks the wrong set and misreports the gain. Doctor and
  the advisor read the same budget constant, so they cannot disagree about
  the threshold.
- That rollup proposal refuses to be silently destructive on a shelf written
  before #58: if display titles still live only in `.meta.json`, a rollup
  would regenerate the derived files and strip the title off every remaining
  entry, so the report says to run `memshelf rebuild --adopt` first. Found by
  executing the advisor's own proposal on a copy of the working shelf — the
  INDEX shrank far more than predicted, and for the wrong reason.
- Called with **no** occupants it is the first-run view of the shelf and says
  the window side is missing — silence about the window is not a clean window.
- Standing cost is read from the episodes, not `ledger.tsv`: since #58 the
  ledger is bot-rendered, so on a branch it can lag or be missing, and an
  advisor reporting zero overhead there would be flattering rather than
  merely silent.

### Fixed (found by validating against shelf-spec, not by the test suite)
- **Free-text frontmatter is now written as quoted YAML.** A display title
  containing `: ` — the shelf has several — parses fine with memshelf's own
  forgiving `key: value` splitter and is a *syntax error* for a real YAML
  loader. shelf-spec's validator (which the shelves run in CI) then reports
  the episode as having **no frontmatter at all**, not as having a bad line:
  running `--adopt` on the working shelf turned a `valid (0 findings)` shelf
  into one with several `episode-frontmatter-missing` errors. `display_title`,
  `description` and `notes` are always double-quoted now, on both the write
  and the adopt path, and the reader unquotes them.
- A rollup episode used `mode: rollup`; shelf-spec v0 § 5.2 (and § 4.4 for the
  ledger column) allows exactly `live | import`. What makes a rollup a rollup
  is its tag, not a third mode value — otherwise the episode meant to tidy the
  shelf up would be the one failing its validator.
- A rollup lists the display titles of the episodes it hid, not just their
  slugs: the list is read by a human deciding whether to open the archive, and
  a column of latin slugs answers nothing. (It also stopped the write-only
  memory guard from flagging the rollup's own digest.)

### Added (#15 — retention and rollups)
- **`memshelf rollup`** / `memshelf_rollup`: collapse a period's episodes into
  one digest-of-digests and move the originals into `archive/`, a sub-shelf at
  the shelf root. Because docshelf only indexes `docs/`, N INDEX lines become
  one — which is the answer to `doctor`'s `index-bloat` warning, and to
  ROADMAP M2's exit criterion (100+ episodes, INDEX under ~10 KB).
- A rollup shrinks navigation and **nothing else**: `recall --id` and `search`
  still reach archived episodes (the archive is searched as a second shelf),
  `ledger.tsv` keeps every row, and `stats` is unchanged — an archived episode
  still holds the mass it saved. The rollup episode names every id it hid, so
  an INDEX line that hides 40 episodes cannot make them unfindable.
- `doctor` learned about `archive/`. Without that it would have reported every
  rolled-up episode as an `orphan-ledger-row` — a rollup would have looked
  like corruption.
- **Retention**: `retain_until` in the frontmatter (`shelve --retain-until`,
  opt-in per episode) plus `memshelf purge` / `memshelf_purge`, dry-run by
  default, sweeping the archive as well as `docs/` — retention that stopped at
  the archive boundary would mean "kept forever, out of sight". The report
  states plainly that purge removes the working-tree file only and that real
  erasure is a deliberate filter-repo pass.

### Changed
- **The episode is now the only thing `shelve` writes (#58).** `ledger.tsv`,
  `INDEX.md`, `stats.svg` and each category's `.meta.json` became derived
  files, rendered from `docs/` by the new `memshelf rebuild` / `memshelf_rebuild`.
  Two sessions closing two topics used to append to the same ledger, rewrite
  the same INDEX and redraw the same chart — a conflict git cannot merge and a
  human had to unpick (the 2026-07-30 collision cost four conflicted files on
  top of the real one). Now each side carries one new episode file, and the
  merge is clean by construction; the test suite asserts exactly that, in the
  place that used to assert the conflict. Owner's decision of 2026-07-31,
  variant (a) — the pattern already proven in project-atlas ADR 0007.
- Episode frontmatter gained `date`, `notes`, `display_title` and
  `description`. A column that lives only in the derived file cannot be
  regenerated, so everything the ledger and `.meta.json` need moved into the
  episode. `date` is the shelve date, deliberately distinct from `span` (what
  the conversation covered).
- `shelve` stages only the episode when it auto-commits, so a shelve commit
  can no longer carry a regenerated INDEX into a PR.

### Added
- `memshelf rebuild --shelf … [--check] [--adopt]` and the MCP tool
  `memshelf_rebuild`. `--check` writes nothing and exits 1 if any derived file
  has drifted from the episodes — that is the shelf's PR guard, running the
  same code path the bot runs, so the guard cannot pass on logic the bot does
  not execute. `--adopt` is the one-shot migration for a pre-#58 shelf: it
  moves date/notes/display title out of `ledger.tsv` and `.meta.json` into the
  episodes.
- `adapters/shelf-repo/` — ready-to-copy workflows for a shared shelf: a bot
  that regenerates derived files on `main`, and a PR guard that refuses diffs
  touching derived paths.
- Adoption reports `restated_digest_tokens`: rows whose recorded
  `digest_tokens` disagrees with the digest actually in the file. On the
  working shelf that was 30 of 60 rows (standing cost 15112 → 15427 tokens,
  compression 344.5:1 → 337.5:1) — an M0/M1-transition residue, surfaced
  rather than silently rewritten, because the shelf has published those
  numbers.

### Fixed
- **`shelve` can no longer produce an episode the spec validator rejects, and
  `doctor` now catches the ones already on disk** (#56). shelf-spec v0 § 5.2
  makes `span` REQUIRED, but the tool's `--span` was optional and passed the
  omission straight through — the episode landed without the field, `doctor`
  reported healthy, and the shelf's own advisory CI (`shelf_validate`) went
  red: exactly the "manual fix" the M1 exit criterion forbids. Two changes:
  `shelve` now defaults `span` to the episode date (`date`/today) — a live
  episode is almost always single-day, and an explicit multi-day span still
  wins; and `doctor` gained the SPEC 5.2 frontmatter checks
  (`no-frontmatter`, `frontmatter-missing-field`, `bad-approx-tokens`), so a
  spec-invalid episode fails the shelf at doctor time, not in CI. As part of
  the same guarantee `id-mismatch` was raised from warning to error —
  `shelf_validate` treats it as an error, and a doctor that stays green on it
  would hand out the same false "safe to push".

## [0.1.0] — 2026-07-25

### Fixed
- **A shelf no longer initialises silently non-durable on a host without a git
  identity.** `init_shelf` ran a plain `git commit`, which refuses outright when
  `user.name`/`user.email` are unset — a fresh machine, a container, an
  ephemeral CI runner. The non-zero exit was discarded, so `git-local` returned
  `committed=False` and a shelf that looked initialised but held no commit at
  all: durability is the one thing that storage mode promises. Commit now falls
  back to a `memshelf <memshelf@localhost>` identity passed via `-c` (never
  written to the user's config, never shadowing a real identity) and raises if
  it still fails. `shelve`'s auto-commit shares the same path, so an episode
  can no longer fail to persist for this reason either.
- **Ledger `notes` can no longer corrupt `ledger.tsv`** (#31). shelf-spec v0
  § 4.4 forbids tabs in `notes`, but nothing enforced it: the field is
  caller-supplied free text joined straight into the TSV row, so a tab shifted
  the column count for every reader and a newline forged an entire extra row —
  silently, in the file that is the evidence base for the saved-tokens claim.
  `shelve` now flattens tabs/newlines to spaces and reports a warning instead
  of raising (a cosmetic field must not fail an otherwise-good shelve).

### Documentation
- shelf-spec v0 § 4.4 is now named as the **normative on-disk contract** for
  `ledger.tsv` in `docs/ARCHITECTURE.md` (memshelf's columns being its
  `profile: memory` instantiation), and the no-tab constraint is stated in
  both places rows are appended by hand — `docs/M0.md` and the adapter's
  `SKILL.md`. `memshelf_doctor`'s divergence from the spec's four finding
  names is recorded as deliberate rather than left implicit. (#31)

### Added
- **`memshelf_import`** (`core/importer.py`, MCP `memshelf_import` + CLI
  `memshelf import discover|extract`) — the transcript backfill tool (#12,
  M0 annoyances #6/#8/#10). Takes a file **path** (an 87 MB export never rides
  in context or MCP transfer); `discover` finds the target conversation by
  **content markers, not title**; `extract` cleans one conversation —
  **stripping tool_use/tool_result blocks** — to a working file outside any
  shelf and returns its path + the noise ratio. Formats: claude.ai
  `conversations.json` and Claude Code session JSONL (streamed). Pure stdlib;
  the raw transcript is input-only, never shelved. 14 tests.
- **Pre-commit PII/secret guard** (`adapters/claude-code/hooks/pre-commit`,
  #32). Closes the gap where a hand edit / stray write reaches git unchecked:
  layer 1 built-in shapes (email/phone/token/env-secret) over staged content,
  extended by the shelf's `POLICY.patterns` and `MEMSHELF_PII_PACK_DIR`;
  layer 2 pluggable name-PII scanner (`pii-mcp`) that **fails loud (exit 2) if
  absent** rather than passing silently — with a conscious
  `MEMSHELF_PII_BUILTIN_ONLY` downgrade and a `MEMSHELF_PII_SKIP` one-off.
  Redaction markers pass. bash-3.2 + BSD-grep safe, shellcheck-clean; exit
  0/1/2. README install line + env table. 8 hook tests.
- **Machine-readable POLICY pattern packs** (`core/policy.py`, #16). A flat
  `POLICY.patterns` file (`<kind> <regex>`, `#` comments) makes a shelf's
  PII/secret rules machine-readable and is consumed by **both** the shelve
  redaction pass and `doctor` (and shares its format with the pre-commit
  guard — one pack, three consumers). `shelve()` auto-layers it onto the
  builtin shapes (malformed pack → warning, never blocks); `doctor` flags
  `policy-pattern-at-rest` (error) and `policy-pattern-invalid` (warning);
  `init` scaffolds an all-comments template and references it from `shelf.yml`.
  9 tests.
- **`memshelf_doctor` — remaining #13 slices**: (1) the **remote-visibility
  gate** (`core/remote.py`) — opt-in (`--check-remote` / `check_remote`),
  provider-agnostic probe of a shelf's git remotes via the unauthenticated git
  smart-HTTP endpoint (public → `public-remote` error; unverifiable →
  `remote-unverified` warning, never a hard block), all network I/O behind one
  injectable seam so doctor stays offline by default (MANIFEST principle 8);
  (2) **digest/body mismatch sampling** — flags an episode whose digest shares
  almost no content vocabulary with its body (write-only-memory guard),
  mechanical + bilingual, warning-level, abstaining on episodes too small to
  judge. 15 tests.
- **Ambient savings visibility** (#49): (1) the plugin's SessionStart hook
  prepends a one-line banner from `memshelf stats --banner` to the injected
  INDEX — every session opens with the number (best-effort: no CLI on PATH →
  no banner); (2) per-action deltas — `memshelf_shelve` returns
  `shelf_totals` + a `summary` line, and a logged `memshelf_recall` returns
  `saved_tokens` + `summary` (CLI prints it to stderr, keeping stdout
  pipeable); (3) **the shelf's living chart** — `core/chart.py` renders
  `stats.svg` at the shelf root (cumulative "without memshelf" vs "on the
  shelf" by ledger date, log scale, pure-stdlib SVG) and `shelve()` redraws it
  into the same commit as each episode; `memshelf stats --chart` redraws on
  demand. A chart failure never fails a shelve (degrades to a warning).
- **Release & distribution wiring** (first public release, `0.1.0`): version
  bump; `server.json` (official MCP Registry manifest,
  `io.github.ignatenkofi/memshelf-mcp`, PyPI package, stdio);
  `.github/workflows/release.yml` — tag `v*` → gate (version-sync check, ruff,
  pytest) → PyPI via Trusted Publishing (OIDC, no stored secrets) → MCP
  Registry via `mcp-publisher login github-oidc`; `glama.json` +
  `smithery.yaml` directory manifests; README quick-start (Claude Code /
  Claude Desktop / CLI) + the `mcp-name` PyPI-validation marker.
- **`memshelf init`** (`core/init.py`, MCP `memshelf_init` + CLI) — the shelf
  bootstrap (#9): docshelf layout with fixed `topics`/`research`/`sessions`,
  the recall-rule INDEX preamble instead of docshelf's raw-URL default (M0
  annoyance #5), a `POLICY.md` template, the `ledger.tsv` header, and a
  shelf-spec v0 `shelf.yml` (`profile: memory` — the #31 init item). Storage
  modes: `git-local` default (git init + one initial commit, **no remote**),
  `plain`, `git-remote` (wires `origin`; private-visibility enforcement stays
  doctor territory). Idempotent — never overwrites existing files. 7 tests
  incl. the full init→shelve→doctor loop. DECISIONS: server topology recorded
  as "separate MCP process" (closes open question 3 / #28).
- **`docs/assets/case-b-week-report.html`** — the Case B numbers as a one-page
  infographic (English; self-contained, both themes, ledger-styled): the
  236.9:1 closing entry, the week-in-tokens chart, the cost-of-one-question
  comparison, claimed-vs-realized tiles, the doctor's first findings, and the
  M1-in-a-day table. Linked from `docs/demo.md` (#19 follow-up).
- **`docs/demo.md`** — the measured write-up after M0 Case B (mirrors
  docshelf's demo): Case A numbers (recall 5/5; INDEX 1,370 tok; query 1,765 —
  77.9% vs shelf dump, ~97% vs source), live `memshelf stats` on the 34-episode
  dogfood shelf (standing cost 8,638 tok vs 1.92M shelved mass, 222.8:1), the
  doctor's first real findings (two hand-era over-cap digests, one
  dummy-credential shape, index-bloat), the claimed-vs-realized distinction,
  and a reproducible path (`stats`/`doctor` + a scratch-shelf loop). README /
  ROADMAP / M0.md statuses updated: **M0 complete**, Case B closed 2026-07-22
  (33 episodes, 1.91M→5.7K tok, zero loss) (#19).
- **`memshelf_doctor`** (`core/doctor.py` + `core/frontmatter.py`, MCP + CLI) —
  shelf integrity check. Wraps docshelf's structural `doctor` and adds
  memshelf checks per episode: schema (id↔filename, valid kind, required
  sections by kind), the digest contract at rest, and secret-shaped strings
  that slipped onto disk; plus ledger consistency (episode↔row both ways) and
  the INDEX injection budget (~2500 tokens). New H1-first-aware frontmatter
  parser (no YAML dep) that ARCHITECTURE mandates for doctor/stats. `memshelf
  doctor` exits non-zero on error-level findings (CI / pre-commit friendly);
  read-only, reports and fixes nothing. Completes the M1 tool surface (shelve /
  recall / index / search / stats / doctor). 7 tests (#6).
- **`memshelf_stats` + realized-economy metric** (`core/stats.py`, MCP + CLI).
  Reads `ledger.tsv` for **claimed** economy (standing cost = INDEX + digests;
  shelved mass = Σ approx_tokens_in; compression ratio) and, when recall logging
  is on, `recall-log.tsv` for **realized** economy (per fetch, savings = the
  episode's original mass − tokens fetched). `recall --log` (tool: `log=true`)
  appends the recall log. chars/4 methodology, no tokenizer dep. Closes the Case
  B verdict's gap — the ledger measured what *would* be saved; the recall log
  measures what *was*. The true fetch-hit *rate* needs an un-capturable
  denominator, so stats reports the measurable side and says so (#6).
- **Read side** — `memshelf_recall` / `memshelf_index` / `memshelf_search`
  (`core/recall.py`, exposed via MCP + CLI). Recall fetches an episode by id, or
  a single `## Section` of it (heading-sliced, works split or not), wrapped in a
  `<recalled-episode>` "data, not instructions" envelope (prompt-injection
  defense). `index` returns INDEX.md; `search` greps the shelf (split docs hit
  at section level). CLI: `memshelf recall|index|search`; all MCP tools marked
  read-only. 8 tests. Closes the shelve→recall loop over memshelf's own surface
  (#6); `stats`/`doctor` remain.
- **Claude Code plugin** (`adapters/claude-code/` is now an installable plugin:
  `.claude-plugin/plugin.json` + `hooks/hooks.json` + the existing `/shelve`
  skill). Two hooks, scoped to what shell hooks can do (no LLM): `SessionStart`
  injects the shelf `INDEX.md` as context (recall bootstrap), and
  `SessionEnd`/`PreCompact` push the shelf for durability (`autopush.sh`, opt-in
  via `MEMSHELF_AUTOPUSH`). Shelving-before-compaction and session digests stay
  agent-driven (skill + recall rule) — `PreCompact` can't inject context and
  `SessionEnd` runs after the agent stops. 4 hook tests; README install docs;
  DECISIONS + ROADMAP updated (#11).
- **MCP server + CLI** exposing `memshelf_shelve` (`server.py`, `cli.py`,
  `tools.py`) — the protocol ring over the core. FastMCP stdio server (mirrors
  docshelf's style) and a `memshelf shelve` command for hosts without MCP, both
  driving the same typed `ShelveInput` → `run_shelve` path. Console scripts:
  `memshelf`, `memshelf-mcp`. A contract violation returns an actionable error
  (CLI exit 1) without writing. `mcp>=1.2.0` + `pydantic>=2.6` added as deps.
  6 tests (tools validation + CLI end-to-end + server import). Recall / index /
  search / stats land in later slices (#6).
- **`shelve()` orchestration** (`core/shelve.py` + `core/episode.py`) — one
  call turns an in-context topic into a durable episode: redact → validate the
  digest contract → compose the H1-first episode → write through docshelf →
  append the ledger row → auto-commit (commit only, never push). `display_title`
  keeps a latin slug filename while giving INDEX a free-form (e.g. Cyrillic)
  title via a `.meta.json` override. Closes M0 annoyances #1 (slug↔title) and
  #2 (ledger by hand); reuses the #3 validator. 12 tests (7 pure + 5 integration
  against a temp docshelf shelf + git). `docshelf-mcp>=0.2` is now a runtime
  dependency; the Layer-2/3 modules stay import-light (#6).
- **First M1 code** — host-agnostic enforcement core (`src/memshelf_mcp/core/`):
  Layer-2 redaction (`redact.py` — masks credential shapes to
  `«redacted:<kind>»` with a per-kind report, pluggable per-shelf patterns)
  and the Layer-3 digest-contract validator (`digest.py` — ≤120 words,
  first-person-referent reject EN+RU, secret scan, actionable errors). Package
  scaffold mirrors docshelf (hatchling/ruff/pytest, `src` layout); pure stdlib,
  18 tests. Closes the first toil from the M0 annoyance log (#3, digests
  "validated by agent honor") (#6).
- Design package seeded from docshelf-mcp RFC-0001: manifest, architecture
  (episode format, digest contract, storage modes, portability model),
  prior-art landscape, roadmap M0–M3, decision log, worked examples.
- M0 prompt-only kit (`adapters/claude-code/`): `/shelve` skill with live
  and import modes; recall-rule CLAUDE.md snippet; install guide (three
  paths, self-instrumenting shelf recommended).
- M0 protocol and results (`docs/M0.md`): Case A closed — 17 episodes
  imported on a live private shelf, recall test 5/5, INDEX 1,370 tokens,
  query 1,765 tokens (~97% cheaper than conversational source), annoyance
  log ×10 = the M1 backlog (issues #6–#20).
- Community files, ASCII logo, MIT license.

### Fixed
- digest referent-lint: the Russian possessive check now enumerates exact
  forms (`наш/наша/наших/…`) instead of the open prefix `наш\w*`, which also
  rejected the unrelated verb «нашёл» — a false positive hit on the first
  dogfooded CLI shelve (#45).
- `redact`/`scan`: the `env-secret` rule no longer re-matches already-redacted
  values (`KEY=«redacted:env-secret»`) — without the lookahead, doctor flagged
  every correctly-redacted episode as `secret-at-rest` forever and `redact()`
  was not idempotent. Found by running doctor against the live shelf for the
  demo (#19).
- `/shelve` skill and recall snippet now push `git-remote` shelves in
  ephemeral cloud sessions right after the commit; `docs/M0.md` states the
  push is not optional in M0 (was: commit-only, so committed episodes could
  die with the container) (#22).
- `/shelve` Python fallback computes `category` from `kind` (`<kind-mapped>`)
  instead of hardcoding `topics`, so `research`/`session` episodes no longer
  misfile into `topics/` (#23).
- README status softened from "M0 validated" to "M0 in progress: Case A
  closed, Case B running", matching `docs/M0.md` and `docs/ROADMAP.md` (#24).
- Documented the real on-disk episode shape (H1 title first, frontmatter
  second, per docshelf `add_document`) and the frontmatter parser rule in
  ARCHITECTURE Layer 2, the worked example, and the skill (#30).
- `docs/DECISIONS.md` now cites the three docshelf-mcp origin PRs as full
  cross-repo refs (`ignatenkofi/docshelf-mcp#42`/`#43`/`#44`) instead of bare
  `#42`/`#43`/`#44`, which GitHub auto-linked to this repo's own (wrong or
  nonexistent) issues (#26).
- `session:` frontmatter field is now produced by the M0 kit: added to the
  `/shelve` SKILL.md template and the worked example, aligning them with the
  ARCHITECTURE episode schema that already defined it as optional (#27).

### Notable design decisions (see `docs/DECISIONS.md`)
- Storage is local-first: `plain` / `git-local` (default, no remote) /
  `git-remote` (opt-in, private-only).
- Import mode is first-class; raw transcripts are input-only, never stored.
- Token accounting (`ledger.tsv`) is built into the core loop.
- Repository made public 2026-07-13; the dogfood shelf stays private.

[Unreleased]: https://github.com/ignatenkofi/memshelf-mcp/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/ignatenkofi/memshelf-mcp/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/ignatenkofi/memshelf-mcp/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/ignatenkofi/memshelf-mcp/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ignatenkofi/memshelf-mcp/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ignatenkofi/memshelf-mcp/releases/tag/v0.1.0
