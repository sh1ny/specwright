# Install and update

> **Prerequisites:** core: the OpenSpec CLI at the pinned version (`npm i -g @fission-ai/openspec@1.16.0`, which needs Node.js 22.12 or later), an OpenSpec root for the project (`openspec init` for a repo-local root, or a registered store: see [Stores](stores.md)), `git`, `curl` (`curl.exe` on Windows) and a SHA-256 tool (`Get-FileHash` in PowerShell on Windows, `sha256sum` or `shasum` elsewhere). The install needs no bash and no Python: the agent fetches the first `sw` with `curl` and checks it with the hash tool, and every later step is `sw update`. A `main` install also needs `mise`, which builds `sw` from the clone. The installed skills run `sw` directly: they need no `bash` and no Python, and review operations invoke no Node. The PR skills also need `gh` 2.48 or later; without it the install still completes and reports `PR workflow not ready`.

> **OpenSpec version:** the install compares `openspec --version` with the version Specwright is pinned to (`OPENSPEC_VERSION`, 1.16.0) and stops on any other version, newer patch releases included, before it writes a file. To install with another version anyway, say so in your own words, naming the version you have: `continue with OpenSpec <version>` (for example `continue with OpenSpec 1.15.0`). The override covers that one run, the agent never offers it, and the report marks it `(pinned 1.16.0, override)`.

> **Linux binaries:** the Linux arm64 binary (`sw-linux-arm64`) and the Dart SDK used to build it both need glibc 2.34 or later. On an arm64 system with older glibc, upgrade to a newer OS release or use [Specwright v0.46.0](https://github.com/sh1ny/specwright/releases/tag/v0.46.0), the last release built with Dart 3.13.7. The Linux x64 binary (`sw-linux-x64`) needs glibc 2.18 or later.

> **Releases and interruptions:** the update installs the latest release tag (`v<version>`) unless you name a version or ask for `main`, and reports the ref it installed. It stages the new files, swaps them in with a journal (`openspec/.specwright/update.json`) and stamps `VERSION` last, so an interrupted run is resumed or rolled back by the next one. The staging directories are named `.specwright-update-*/` (next to the skills, agents and schema they replace) and are removed when the update finishes. You may add `.specwright-update-*/` to your `.gitignore` so an interrupted update never shows up in a commit.

Releases published before this page existed carry their own version of the prompt in their `README.md`.

Copy the prompt below and paste it into your coding agent. **The same prompt installs and updates.**

```text
Install/Update Specwright

Install or update Specwright from https://github.com/sh1ny/specwright into the
current project. Follow the steps in order. Ask the user where indicated - do
not assume answers. Every step is safe to repeat, so re-running this prompt
also repairs an interrupted or partial install.

Step 1 - Check prerequisites
- Run `openspec --version` and record its output (Step 3 checks it). If
  it fails, tell the user to install the pinned version
  (`npm i -g @fission-ai/openspec@1.16.0`) and STOP.
- Core: run `git --version` and `curl --version` (`curl.exe --version` on
  Windows). If either fails, tell the user to install it, naming the tool,
  and STOP before any download.
- Core: find a SHA-256 tool for checking downloads. On Windows run
  `Get-Command Get-FileHash` in PowerShell. On Linux and macOS run
  `sha256sum --version`, and if that fails `shasum --version`. If none runs,
  tell the user to install `sha256sum` or `shasum` (name both on Linux and
  macOS), write no file, and STOP before any download.
- PR workflow (`specwright-pr`): run `gh --version` and check
  it is 2.48 or later. If not, record `gh 2.48+` for Step 8 and continue:
  it does not block the install or the version stamp.
- Undo (`specwright-finish`): a Git undo that resumes the archive branch
  needs Git 2.40 or later. An older Git does not block the install or the
  version stamp; only that undo refuses, saying so.
- Run `openspec list --json` in the code checkout and read `root`.
  - `"root": null`: if the error names this project's `openspec/config.yaml`
    (it starts with `Declared in` or `Invalid store declaration in`), show
    its message and fix and STOP. Otherwise, if the version recorded
    above (the first
    `\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?` token in
    the output, as Step 3 takes it) is not 1.16.0 (the pin this prompt
    installs) or is unreadable by Step 3's rule, an unpinned OpenSpec may
    not resolve a store: name the version found (or unreadable), tell the user to run
    `npm i -g @fission-ai/openspec@1.16.0` and rerun this prompt, write
    no file, and STOP. Do not suggest `openspec init` then:
    in a store-backed project it would create a root that overrides the
    store. Only with the pinned version, tell the user to run
    `openspec init` first and STOP.
  - Otherwise `<root>` below means `root.path`. It is the code checkout
    for a repo-local project, or a store checkout (OpenSpec stores, with the
    pinned OpenSpec) elsewhere. Say which.
- The schema and `config.yaml` go in `<root>/openspec/`. `specwright.yaml`,
  `.specwright/VERSION`, skills and agents go in the code checkout. When
  `<root>` is not the code checkout, never create `openspec/specs/`,
  `openspec/changes/` or `openspec/schemas/` in the code checkout (a real
  `openspec/` root there would override the store), and leave its
  `openspec/config.yaml` (the `store:` pointer) as it is.

Step 2 - Choose targets
Ask which agents this project uses (several may apply) and confirm the paths:
- Claude Code: skills → `.claude/skills/`, agents → `.claude/agents/`
- OMP: skills → `.claude/skills/` (OMP reads it), agents → `.omp/agents/`
- Codex: skills → `.agents/skills/`, agents → `.codex/agents/`.
  Codex loads project agents only in trusted projects. Offer the user-level
  paths below as an alternative.
- Antigravity CLI 1.5.19 or later: skills → `.agents/skills/`, agents →
  `.agents/agents/`. Codex and Antigravity share `.agents/skills/`; pass it
  once if the user selects both. For OpenSpec's own skills and workflows,
  the user can run `openspec init --tools antigravity` separately after a
  successful Specwright install. Do not run it as part of choosing targets.
- Other: ask for the skills directory.
- On every backend, offer the in-repo directories above or the user-level ones:
  `~/.claude/skills/` and `~/.claude/agents/` (Claude Code; OMP skills),
  `~/.agents/skills/` and `$CODEX_HOME/agents/` (use `~/.codex/agents/` when
  `CODEX_HOME` is unset) for Codex, `~/.omp/agents/` for OMP agents, and
  `~/.gemini/config/skills/` and `~/.gemini/config/agents/` (Antigravity).
  Antigravity loads an in-repo skill before a user-level copy of the same
  name in `~/.gemini/config/skills/`. Warn once that a
  user-level install is shared by every project on the machine (one Specwright
  version; an update from one project updates all) and that Claude Code runs a
  user-level `specwright-*` skill instead of an in-repo one of the same name.
  When the user moves a project from user level to in repo, say to update the
  user-level `specwright-*` copies to 0.14.0 or newer, or remove them once no
  other project on the machine relies on them, and to restart agent sessions;
  an older user-level copy stops every `vcs.sh` call with
  `scripts_in_workspace` once in-repo copies exist (that is a copy from before
  0.14.0, a version that still had `vcs.sh`).
  This is a warning only: install where the user chooses.
- GitButler (`vcs: gitbutler`, already set in `openspec/specwright.yaml` or
  chosen now; ask when unsure): every applied branch shares the work tree, so
  a branch that changes in-repo skills changes them for every applied branch.
  Warn once that keeping them consistent is the user's job, and that a
  user-level install avoids it (not for packs: when `packs:` in
  `openspec/specwright.yaml` enables a pack, `plan` refuses a user-level
  target with `packs_user_level`).
- Packs: when `packs:` in `openspec/specwright.yaml` enables a pack, packs need
  in-repo skills directories, and `plan` refuses a user-level target with
  `packs_user_level`. Say so before the user chooses. The core install location
  stays the user's choice (ADR 0021); only packs narrow it (ADR 0023).

Step 3 - Choose the version, download and compare versions
- Choose the ref to install. This prompt needs release 0.37.0 as its minimum
  and drives `sw update` interface 3 (Step 4).
  - Default: the latest release tag. Run
    `git ls-remote --tags --refs https://github.com/sh1ny/specwright 'v*'`,
    keep the tags of the form `v<major>.<minor>.<patch>` and take the highest
    by semver (semantic version order, not text order).
  - A version the user named (say `0.37.1`) is the tag `v0.37.1`. If that tag
    does not exist, STOP before Step 4: name it and list the tags that exist,
    and write no file.
  - `main` only when the user asks for it, or when the repository has no
    release tag: then install `main` and record `main (no release tag)` for
    Step 8.
  - Minimum release, named version: if the user's tag is below 0.37.0 (the
    first release with `sw update`), STOP before Step 4: name the tag and the
    minimum release 0.37.0, say versions before 0.37.0 cannot be installed by
    this prompt and that the README prompt of that tag installs it
    (`https://github.com/sh1ny/specwright/blob/<tag>/README.md`), and write no
    file.
  - Minimum release, latest tag: if the highest tag is below 0.37.0, STOP
    before Step 4: name it and the minimum release 0.37.0, offer to install
    `main` instead, and write no file. Install `main` only if the user then
    says so.
- Create a temporary directory `<tmp>`. Clone the chosen ref to
  `<download>`, which is `<tmp>/download`:
  `git clone --depth 1 --branch <tag> https://github.com/sh1ny/specwright <download>`
  (`--branch main` for `main`; any other method that gets exactly that ref
  works). Record the ref installed (`v0.37.0`, `main`, or
  `main (no release tag)`) for Step 8.
- Before placing a binary or running any `sw update` command, check that
  `<download>/agents/<kind>/` exists for every agent kind chosen in Step 2.
  A release may predate Antigravity support or Codex agents. If any kind is missing, name
  the kind and the ref. Ask the user to choose a supporting tag or `main`,
  revise the targets, or stop. Do not switch refs or drop targets on your
  own. Delete the rejected download if the ref changes and repeat Step 3
  with the new ref. If the targets change, check them against the current
  download again. Continue only when every selected kind is present. Until
  then, leave the installed files and any update journal untouched.
- Read the downloaded `VERSION` and `OPENSPEC_VERSION` (`<pin>`, the
  OpenSpec version this release is checked against) and the installed
  `openspec/.specwright/VERSION` (missing = fresh install, or an earlier
  install that did not finish). Tell the user which applies: fresh install,
  update from <old> to <new>, or reinstall of <new>.
- Check OpenSpec against the pin, before Step 4 writes anything: run
  `openspec --version` again and take `<found>`, the first token in its
  output matching `\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?`.
  Compare the whole token, pre-release suffix and build metadata included,
  with `<pin>` as strings: only an exact match passes.
  Against a pin of 1.16.0, 1.16.1, 1.16.0-beta.1 and 1.16.0+vendor.1 are
  each a mismatch.
  A token directly followed by a digit, letter, `.`, `+` or `-` (for
  example `1.16.0.0` or `1.16.0vendor`) is unreadable output, not a match on
  its first part.
  - Exact match: record `OpenSpec <found> (pinned)` for Step 8 and
    continue.
  - Mismatch: unless the override below applies, STOP before Step 4.
    Name `<found>` and `<pin>`, and tell the user to run
    `npm i -g @fission-ai/openspec@<pin>` and rerun this prompt. Say that
    the documented override exists (`continue with OpenSpec <found>`)
    without recommending it. Delete the temporary directory and write no
    file.
  - Output with no version number in it, or an unreadable token: show the raw output, then handle
    it as a mismatch that no override can apply to (STOP before Step 4,
    with `<found>` as unreadable, `<pin>` and
    `npm i -g @fission-ai/openspec@<pin>`; delete the temporary directory
    and write no file).
  - No `OPENSPEC_VERSION` in the downloaded copy, or an empty one: say
    the downloaded copy names no pinned OpenSpec version, and STOP before
    Step 4, with no override (name `<found>`, `<pin>` as unknown and
    `npm i -g @fission-ai/openspec@<pin>` with the pin from Step 1's
    install command; delete the temporary directory and write no file).
- Override: after a mismatch, continue to Step 4 only if the user has
  said in their own words, in the request or in a reply,
  `continue with OpenSpec <found>`, naming the version found. Never offer
  it as a default or recommend it, and never infer it. A plain or general
  confirmation ("yes, go ahead") is not an override: write no file, and
  ask the user to install <pin> or to state the override with the found
  version. An override naming a different version is not an override:
  STOP as on a mismatch, naming `<found>`. An override given in a reply
  after the mismatch stop comes after the temporary directory was deleted:
  clone the repository again at the same ref, and run this
  step's checks on the new copy with the override in force. The override holds
  for this run only: nothing is stored, and the next run checks again. With
  it, record `OpenSpec <found> (pinned <pin>, override)` for Step 8.
- Get `sw`, before Step 4 stages anything. Every later step runs
  `sw update` with the binary this bullet places, called `<sw>` below
  (`<home>/.specwright/bin/<version>/sw`, `sw.exe` on Windows; `<home>` is
  `SPECWRIGHT_HOME`, else your home directory). A release tag takes the fetch
  below, and `main` takes the build after it.
  - Release tag: `<boot>` is `<tmp>/boot`, `<release>` is
    `https://github.com/sh1ny/specwright/releases/download/<tag>`, and
    `<asset>` is the host's binary: `sw-linux-x64`, `sw-linux-arm64`,
    `sw-macos-arm64`, `sw-macos-x64` or `sw-windows-x64.exe`. On any other
    host, STOP before Step 4, naming the host and these five assets. Use the
    commands of the host's shell as they stand, PowerShell on Windows and the
    POSIX ones on Linux and macOS, with a path in quotes when it holds spaces.
    In PowerShell a command whose path is in quotes runs only through the
    call operator, as `& "<path>" <arguments>`: use it for every run of
    `<boot>` files and of `<sw>`.
  - Fetch `<asset>`, `THIRD_PARTY_NOTICES.txt` and `SHA256SUMS` into `<boot>`,
    each with this command, `<file>` set to the file's name. It accepts https
    only, on the first URL and on every redirect, and stops at 120 seconds or
    64 MiB. Its first option, `-q`, skips the user's curl config file, so a
    setting there such as `insecure` cannot weaken these checks:
    - POSIX fetch: `curl -q -fL --proto =https --proto-redir =https --max-time 120 --max-filesize 64M -o <boot>/<file> <release>/<file>`
    - PowerShell fetch: `curl.exe -q -fL --proto =https --proto-redir =https --max-time 120 --max-filesize 64M -o <boot>\<file> <release>/<file>`
    A fetch that fails or passes a bound is a stop: STOP before Step 4, name
    the file and the cause, delete its partial file and `<tmp>`, run nothing
    and write no file. A release with no `THIRD_PARTY_NOTICES.txt` or no
    `SHA256SUMS` stops the same way, naming the file and the release.
  - Check both hashes, the asset's and the notice's, before anything runs.
    Run the hash command on each file and compare the first word of its
    output, in any letter case, with that file's line in `SHA256SUMS`
    (`<hash>  <name>`). On Linux and macOS use the `sha256sum` line, or the
    `shasum` line when `sha256sum` is not installed:
    - POSIX hash: `sha256sum <boot>/<file>`
    - POSIX hash fallback: `shasum -a 256 <boot>/<file>`
    - PowerShell hash: `(Get-FileHash -Algorithm SHA256 <boot>\<file>).Hash`
    A hash that differs from its line, or a file with no line, is a stop:
    STOP before Step 4, name the file and both hashes, delete the file
    without running it, delete `<tmp>` and write no file.
  - Only when both hashes match, on Linux and macOS make the asset executable
    (a fresh download is not), and on macOS clear quarantine when the check
    lists `com.apple.quarantine`. Windows has no such step:
    - POSIX chmod: `chmod 0755 <boot>/<asset>`
    - POSIX quarantine check: `xattr <boot>/<asset>`
    - POSIX quarantine: `xattr -d com.apple.quarantine <boot>/<asset>`
  - Run the checked file. Its `version` must be the tag's version without
    the `v`; if not, STOP before Step 4, name both versions, delete `<tmp>`
    and write no file:
    - POSIX run: `<boot>/<asset> version --json`
    - PowerShell run: `<boot>\<asset> version --json`
  - Check the interface: run `<boot>/<asset> update interface` (the same path
    with `update interface` in place of `version --json`). It reads and
    writes nothing and must print `"interface":3`. If the run fails (a
    release with no `update` command) or prints another number, STOP before
    Step 4: name the ref, the interface found (or that there is none) and
    interface 3 (the one this prompt drives), delete `<tmp>` and write no
    file. Nothing is recovered, placed or written first.
  - Place it: run `<boot>/<asset> update sw-install --code <code checkout>
    --root <root.path> --download <download> --ref <tag>`. It downloads the
    host's binary, `SHA256SUMS` and the notice again, checks them, places the
    notice and then the binary at `<sw>`, and never moves the copy it runs
    from. It writes nothing in the project. Record its `path` (that is
    `<sw>`) and `action` (installed, replaced or kept) for Step 8.
    `"ok": false` is a stop: STOP before Step 4, name its `error` and show
    its `message`. With `assets_not_uploaded`, say the release's binaries
    are not uploaded yet and to rerun this prompt once they are. Delete
    `<tmp>` and write no file.
  - `main`: no release carries a binary, so build it from the clone. Run
    `mise --version`; if it fails, STOP before Step 4, say a `main` install
    builds `sw` with `mise run install-sw`, name `mise`, delete `<tmp>` and
    write no file. Then run `mise run install-sw -- --expect-update-interface 3`
    in `<download>`. The task builds `sw`, checks that its `update interface`
    is 3 before placing anything, places it at `<sw>` and prints that path.
    A failed build, or an interface other than 3 (or none), is a stop: STOP
    before Step 4, name `main`, the failure or the interface found (or that
    there is none) and interface 3, delete `<tmp>` and write no file. Record
    `sw built from main` and the path for Step 8.
    If a Linux source install says the running executable was replaced,
    start again using the current `sw`. The failed run places neither the
    build nor its notice.

Step 4 - Install files (`sw update` stages, then swaps)
`sw update` below is `<sw> update`, the binary Step 3 placed for the
downloaded version (or built from `main`), never an `sw` found on `PATH` or one
of another version. Every call takes the same
options: `--code <code checkout>`, `--root <root.path>`, `--skills <dir>` for
each distinct skills directory, and `--agents claude=<dir>`,
`--agents omp=<dir>`, `--agents codex=<dir>` or `--agents agy=<dir>` only for
the selected agent targets checked in Step 3, followed by
`--download <download>` and `--ref <ref>`. For user-level Codex agents, pass the
resolved `$CODEX_HOME/agents/` or `~/.codex/agents/` directory.
Pass each pack that `packs:` enables as `--pack <name>`, and each of its
documents as `--pack-doc <pack>.<id>=<path>`, where `<path>` is the
`packs.<name>.documents.<id>` override in `openspec/specwright.yaml`, else the
manifest's default path. It prints one JSON document; `"ok": false` with an `error` is a stop. It
replaces every `specwright-*` skill directory, the agent files and
`<root>/openspec/schemas/specwright/` with the downloaded ones, so files
removed upstream do not linger. Update preserves the installed `model:` line
in Markdown agents and the top-level `model` and `model_reasoning_effort`
values in Codex agents. Set a value to override it; removing a key uses the
shipped default on the next update. The exact old full OMP pin is replaced as
described in Step 8.
- Run `sw update` `plan`. Read `from`, `to`, `kind` (fresh, patch,
  workflow, reinstall or downgrade), `role`, `orphans`, `journal`, `warnings`,
  the changes in flight with their validation result, `refusals`, the adopted
  pack skills and `packs_previous` (the packs enabled before this update,
  from a pending journal, else from `packs.json`; Step 5 and `pack-verify`
  use it, never the `packs.json` the swap wrote).
  - An earlier update that did not finish: the first `plan` of this run
    runs `recover` on its journal before anything else and
    reports a `recovered` object. Tell the user its `message`:
    `discarded unfinished update to <to>`, `resumed update to <to>` or
    `rolled back to <prev>`, followed by its `sw_note` when that is not null
    (no `sw` binary serves `<prev>`). A `journal` still listed afterwards in phase
    `swapped` with this download's `to` is a swap that finished before the
    stamp: set `swapped` to true, skip `stage` and `swap`, and, when this
    `plan` lists no `refusals`, ask the orphan question below and go on with
    Steps 5-7; a refusal is handled as below first, removing nothing. No `swap` report exists then:
    take `store_written` from `recovered.store_written` in `plan`'s document,
    in place of `swap`'s.
  - A refusal (exit 1, `"error": "refused"`, listed in `refusals`): a change
    in flight that fails validation against the new schema or has an unsafe
    path on its branch, a store that another project owns, a busy store,
    and so on. Tell the user each refusal as
    `sw update` words it and STOP. Pack refusals are `pack_unknown`,
    `pack_requires`, `pack_cycle`, `packs_on_store`, `packs_user_level`,
    `unmanaged_skill`, `pack_doc_path` and the pack-check codes: report each
    one; no installed file changes.
    - With `"unchanged": true`, report that the installed version is
      unchanged (Step 8). Nothing was changed, so only the temporary directory
      is left to delete.
    - With `"unchanged": false`, a resumed swap is pending: the new files are
      in place, but VERSION is not stamped. Do not report the installation as
      unchanged. Say that `<to>`'s files are installed but not stamped, give
      the restart notice (Step 8), and say that rerunning this prompt once the
      refusal is resolved completes the update.
  - `orphans` lists what is installed with no downloaded counterpart:
    `specwright-*` skill directories, `specwright-*.md` or
    `specwright-*.toml` agent files, and skills an enabled pack installed
    before and no longer ships (`sw update` never touches them; a disabled
    pack's skills are a `swap` removal, not orphans):
    list them all and ask before removing them, as the orphan question below
    says.
  - Keep `warnings` for Step 8 (a change in flight found only on a remote
    branch is not validated), and the changes validated against `<to>`.
  - Keep the adopted pack skills (an identical hand copy that the install now
    records) for Step 8.
- Run `sw update` `stage`: it copies every new skill directory, agent file and
  the schema into a staging directory next to its target
  (`.specwright-update-*/`) and verifies the copy. On `verification_failed`
  (it names the files and removes the staging) STOP and report that the
  installed version is unchanged. Until the swap, every installed file keeps
  its previous content.
  On `bad_agent_config`, stop and ask the user to correct the named Codex
  role before rerunning the update.
- Run `sw update` `swap`. When it reports `ok`, set `swapped` to true and keep
  its `store_written` value and its `restart` notice. When it refuses (the
  changes in flight differ from the plan, the store is busy, ...), `swapped`
  stays false: STOP and report that the installed version is unchanged. When
  it fails part-way (an error that is not a refusal), tell the user to rerun
  this prompt: `recover` resumes or rolls back the swap.
- Orphan skills, settled before Step 5: ask about each `specwright-*` skill
  directory among the current plan's `orphans` that this update does not
  install, after a new `swap` and on a rerun whose plan shows a completed swap
  (once that swap is confirmed, as above). Remove only those the user agrees to
  remove. A declined orphan stays, passes Step 7 as kept, and Step 8 lists it
  as an orphan kept. List the other `orphans` entries this update does not
  install (agent files, pack
  skills) too, ask before removing them, and remove only those the user
  agrees to, after `swap`; Step 7 does not check them.
- Legacy openspec-git-flow: if `openspec-git-branch`, `openspec-git-commit` or
  `openspec-git-merge` skill directories exist in a chosen skills directory,
  or `openspec/.git-flow/` exists, list them and ask before removing them.
- Do not write `openspec/.specwright/VERSION` yet; Step 7 does, last.

Step 5 - Merge <root>/openspec/config.yaml (never remove unrelated content)
- Run this step only when `plan` reported role `none` (a repo-local project)
  or `swap` reported `store_written: true` (this project owns the store, or
  has just claimed it). When `plan` resumed the swap and no `swap` ran, use
  `recovered.store_written` from `plan` instead. Otherwise skip it: another
  project owns the store's config.yaml, so leave `config.yaml` as it is and
  carry the owner `<id>` from `plan` to Step 7.
- If it does not exist, copy the downloaded `templates/openspec/config.yaml`.
- Otherwise:
  - `schema:` - if it is missing or `spec-driven`, set it to `specwright`. If
    it names another schema, ask the user before changing it (in a store,
    say the change applies to everyone who uses that store); if they
    decline, keep it.
  - `context:` - if there is no `context:` key, add `context: |` holding the
    lines from the downloaded `templates/openspec/config.yaml` (leave any
    commented-out example alone). Otherwise, a
    line is Specwright-managed when it starts with
    `MANDATORY: Invoke the 'specwright-`, `MANDATORY: Before archiving a change`,
    `Project-level planning (strategy` or `Specwright settings (`. Remove
    every managed line (older wordings and duplicates alike), then append
    each downloaded context line once. Remove any line naming `openspec-git-branch`, `openspec-git-commit` or
    `openspec-git-merge`. Leave every other line alone, including the
    project's own lines that mention Specwright.
- Pack lines, after the copy or the merge above (a copied template has none
  yet): remove each line starting `[pack:<name>] ` from `context:`,
  from every `rules.<artifact>` list and from every
  `operations.<op>.guidance` list, only for a `<name>` enabled now or in
  `packs_previous` (never decided from the current `packs.json`). Keep
  every other `[pack:` line and report it as not managed (enable the pack to
  have it managed). Then append each enabled pack's lines, prefixed
  `[pack:<name>] `, in pack order (dependencies first, then by name) and in
  manifest order. Write each list entry as a double-quoted YAML scalar
  (escape `"` and backslash): an unquoted entry starting `[` is a YAML flow
  sequence, and OpenSpec 1.16.0 then drops that artifact's whole rules list.
  `context:` stays a block scalar.
- After the merge (or the copy), run `sw update` `note-config`: it records the
  merged config.yaml's hash in the journal, so a later rollback knows what this
  install wrote. On `"ok": false` (or if it was interrupted), report it and
  stop: run `note-config` again once its error is resolved, and go on only
  when it reports `"ok": true`. Without that record a later rollback cannot
  tell the merged config.yaml from the user's own.
- Then run `sw update` `pack-verify`, with
  `--previous <name>` for each name in `packs_previous`. On failure (`missing`,
  `duplicate` or `not_enabled`), report each line and do not stamp `VERSION`.

Step 6 - Settings (openspec/specwright.yaml in the code checkout)
- If it does not exist, copy the downloaded
  `templates/openspec/specwright.yaml`, then ask the user for:
  finish mode (`local` merges to main locally; `pr` goes through GitHub PRs),
  the GitHub login for pushes/PRs/replies, an optional review-request comment
  and the login that posts it, whether design reviews may call a different
  model's CLI (`review.cross_model`), whether to review each finished change
  before its first PR or local merge (`review.preship`), and an optional
  pre-push validation command.
  If the project already has strategy, architecture or roadmap documents
  (e.g. STRATEGY.md, docs/architecture*, a roadmap or milestone plan), ask
  whether to point the `project:` paths at them instead of the defaults.
  Write their answers into the file.
- If it exists, keep the user's values and add only keys that are missing,
  with the downloaded defaults. Compare keys by dotted path (`pr.request_as`,
  `planning_store.login`), never by bare name: `github.login` and
  `planning_store.login` are different keys.
  - A commented-out template line `#  key:` gets its path from its
    indentation after the `#`, under the nearest parent above it (commented
    or not). A path the template has only commented out is optional and
    still supported: never list it as removed when the user's file sets it,
    and never add it when the user's file lacks it.
  - Entries under `pr.reviewers.` and `planning_store.reviewers.` are
    user data (one per reviewer login): never compared, added or listed as
    removed.
  - Every key under `packs.` and every entry under `release.version_files.`
    or `branch.prefixes.` is user data: never compared, added or listed as
    removed. Keep existing mappings in order. The template holds only
    commented examples for `packs` and `branch.prefixes`.
  - `release.version_files` itself is compared like any key. When the user's
    file lacks it and the template sets it, offer the template's whole
    mapping, in order, as one default, and list it as added when the user
    keeps it. The user may keep or decline it; a declined mapping is not
    written.
  List each added key with its default and its comment from the downloaded
  `templates/openspec/specwright.yaml`, and ask whether to keep the default.
  If the user's file has keys the downloaded file no longer has (uncommented
  or commented out), list them and ask before removing them. A key removed
  with the user's consent may take its comment with it. When the user
  declines, the key and its comment stay unchanged, and Step 8 lists it
  neither as added nor as removed.
  The merge keeps the user's values and the comments of every key it keeps: it
  never rewrites, adds or removes a comment on a key the user's file keeps, and
  asks nothing about a comment that differs from the template's. It copies the
  template's comment only with a key it adds, when the user accepts that key's
  default.
- GitButler's agent skill, only when `vcs: gitbutler` is set in
  `openspec/specwright.yaml` (just chosen, or already there). It is GitButler's
  own skill and the tool guidance on that backend; Specwright ships none. For
  each chosen skills directory (Step 2), offer
  `but skill install --path <skills dir>/gitbutler`, run in the code checkout.
  Run it only on the user's yes. If the user declines or does not answer, run
  no `but skill install` and change no skills directory. Always pass `--path`
  (without a terminal `but` picks a directory of its own), and never install it
  silently or anywhere but a skills directory the user chose in Step 2. This
  rule is about GitButler's skill only; it does not change where Specwright's
  own skills and agents go (Step 2). With `but` not on PATH, skip the offer and
  say so.

Step 7 - Verify, stamp the version, finish, clean up
- Run `openspec schema validate specwright` inside `<root>`.
- Every file of the downloaded `skills/specwright-*` directories exists,
  with the same content, in every chosen skills directory. Check each
  `specwright-*` directory there by itself. One with a downloaded counterpart
  holds no extra file: a file the download lacks fails the check, naming it.
  One with no downloaded counterpart (an orphan) passes when the user kept it
  in Step 4, and Step 8 reports it as an orphan kept. An orphan the user agreed
  in Step 4 to remove that is still there fails the check, naming it, and no
  stamp is written. The check allows no other `specwright-*` directory than the
  downloaded ones and the orphans the user kept. Other directories (OpenSpec's
  `openspec-*`, the user's own, and a `gitbutler` directory that `but skill
  install` created at the user's yes in Step 6) do not count: leave them and
  report nothing about them.
- The pack skills of every enabled pack exist in every chosen skills
  directory, and `sw update` `pack-verify` passes. Skip the `pack-verify`
  check when Step 5 was skipped (no pack is enabled on a store, and the
  config.yaml is another project's).
- For each `--agents <kind>=<dir>` target, every shipped agent definition in
  `agents/<kind>/` exists in that directory. Installed model settings may
  differ, per Step 4.
- `<root>/openspec/config.yaml` has `schema: specwright` (or the schema the user
  chose to keep - then report "installed, but not the default schema"),
  every downloaded context line exactly once, and no other managed line.
  When Step 5 was skipped this check is another project's file: do not count
  it as a failure, report it as `store config managed by owner <id>`, and the
  version is still stamped.
- `openspec/specwright.yaml` has every uncommented dotted path in the
  downloaded `templates/openspec/specwright.yaml` (commented-out paths are
  optional), unless the user chose otherwise in Step 6: a template default the
  user declined is not added, and the check passes without it. Skip every entry
  under `pr.reviewers.`, `planning_store.reviewers.`, `packs.`,
  `branch.prefixes.` and `release.version_files.`: those are user data.
  Check `release.version_files` itself like any other key.
- If every check passes, copy `VERSION` to `openspec/.specwright/VERSION` (the
  stamp), then run `sw update` `finish`: it removes the previous copies, the
  staging directories and the journal (run it again if it was interrupted).
  After the stamp, run `sw update` `pack-docs`: it creates each missing pack
  document from its template, never overwrites one, and reports each as
  `created` or `kept`. It needs no journal, so run it again if it was
  interrupted.
  If any check fails, do not write the stamp: report each failed check and how
  to fix it, and never claim success. Say the update is swapped but not
  stamped: after the fix, rerun this prompt (it goes to Step 4's orphan
  question, then to Steps 5-7),
  or roll back with `sw update` `recover --rollback` (it reports
  `rolled back to <prev>`, plus an `sw_note` when no `sw` serves `<prev>`, and
  stops when the store is busy or no longer this project's).
- Delete `<tmp>`.

Step 8 - Report briefly: the ref installed (`v0.37.0`, `main` as asked, or
`main (no release tag)`), version change (fresh, <old> → <new>, or reinstall),
directories used, skills and agents installed (new vs updated, models kept),
orphans removed or kept, config and settings created/merged/unchanged (keys
added or removed), legacy files removed, and the result of each Step 7 check
(the config.yaml check may read `store config managed by owner <id>`). In a
workflow update, list each change in flight that `plan` validated against
<new>. Report the packs installed or removed, the adopted skills, the
`[pack:` lines not managed and the documents created or kept. Give the store role (none, claim, owner or other) and, in a store, the
owner (after a claim: this project now owns the store's schema), and list each
`warnings` entry: a change in flight found only on a remote branch (name and
ref) is in flight elsewhere, not validated. When `<root>` is a store, list the
files this install left uncommitted there (by path, from
`git status --porcelain` in the store, `openspec/.specwright/STORE` included)
and say the user commits them in the store; this prompt never commits.
- When updating OMP agents to a ref whose full implementer ships `model: "@default"`,
  report that the update replaces the exact old full `model: pi/smol` line with
  `model: "@default"` and leaves the light role on its existing model. To keep
  the old choice on the full role, set `model: "pi/smol"` in that installed file.
- Restart notice, only after a swap (`swapped` is true): say that agent
  sessions started before this update still run the <old> skills and must be
  restarted before they continue a change on <new> (after a fresh install,
  sessions started before the install). New skills and agent definitions load
  only in a new agent session started after this install: start one before
  relying on them.
- Without a swap (a refused, stopped or failed update that changed no installed
  file): no restart notice. Say that the installed version is unchanged.
Report the `sw` binary as recorded in Step 3: for a tag, its path and whether
it was installed, replaced or kept; for `main`, `sw built from main` and its
path.
Then check whether the installed skills can run: the file
`<home>/.specwright/bin/<installed VERSION>/sw` (`sw.exe` on Windows) must exist, and
running it with `version --json` and a 10-second timeout must exit 0, print one
JSON object, report the installed `VERSION`, and report the interface the
installed skills require. That interface is the `interface <n>` line in the
installed `specwright-pr/SKILL.md`: the line that holds only `interface <n>`
and nothing else, with `<n>` the number. A sentence that mentions an interface
inside a paragraph is not that line. For a tag whose skills carry no such line,
it is the `SW_INTERFACE=` value in the installed `scripts/sw-path.sh`. If the
file is missing, the command does not exit 0 in time, or the version or the
interface differs (as after a `main` install whose build was removed, or
whose workflow interface is not the one the skills require), add the line
`sw_mismatch: every branch, commit and finish step stops until a matching sw
is placed`, and say to use a tagged install, or, from a Specwright checkout,
the `CONTRIBUTING.md` bootstrap. Another version's `sw` never serves the
project: its steps stop with `sw_mismatch`. Report the install as not ready
while the check fails. Otherwise add no such warning. A matching binary already
placed gets no warning. A tagged install whose `sw-install` returned installed,
replaced or kept, with the check passing, gets no warning. A ref older than
0.37.0 never reaches this step (Step 3 stops it before any write), so it gets
no warning.
Report the OpenSpec version as recorded in Step 3: `OpenSpec <found> (pinned)`,
or `OpenSpec <found> (pinned <pin>, override)` after an override. If Step 1
recorded a missing PR prerequisite, add the line
`PR workflow not ready: <missing>` (for example
`PR workflow not ready: gh 2.48+`).
```

Treat `openspec/.specwright/packs.json` like `VERSION`: commit both or ignore both.

## Where the skills live

Step 2 offers in-repo and user-level targets on every backend. Antigravity and
Codex share the in-repo `.agents/skills/` directory. Antigravity reads native
agents from `.agents/agents/`; its user-level targets are `~/.gemini/config/skills/`
and `~/.gemini/config/agents/`. Packs still require in-repo skills targets.
Specwright neither detects nor refuses a mixed install.

- **User level.** A user-level install is shared by every project on the machine: one Specwright version, and an update from one project updates all. In Claude Code a user-level `specwright-*` skill overrides an in-repo skill of the same name (personal over project), while agents resolve project over user. For Claude Code the skills' location is in effect a per-machine choice, and a mixed install runs the user-level skills.
- **Codex.** Use `.codex/agents/` for trusted projects or the `agents/` directory in `CODEX_HOME` (default `~/.codex`). Start a new session after installing. If update lists a custom Specwright-named role as an orphan, decline removal to keep it.
- **Antigravity.** A project skill takes precedence over a skill of the same name in `~/.gemini/config/skills/`. Restart Antigravity after installing or updating the agent definitions.
- **Moving to an in-repo install.** Update the user-level `specwright-*` copies to 0.14.0 or newer, or remove them once no other project on the machine relies on them, then restart your agent sessions. An older user-level copy stops every `vcs.sh` call with `scripts_in_workspace` once in-repo copies exist; that message is the symptom. Such a copy is from before 0.14.0, a version that still had `vcs.sh`.
- **OpenSpec's own files.** The `openspec-*` skills and `/opsx:*` commands are always in the repo. Run `openspec init` to install them. In Antigravity, use `openspec init --tools antigravity`; OpenSpec prints the command syntax for that target, such as `/opsx-propose`.
- **GitButler.** Every applied branch shares the work tree, so a branch that changes in-repo skills changes them for every applied branch, and keeping them consistent is your job. An in-repo install leaves its files as unassigned changes in that tree: commit them through a GitButler branch of your own. The branch gate's "commit on main" offer does not apply there.

## Manual installation

Use the [install prompt](#install-and-update). Copying skills and the schema alone does not install the matching `sw` binary. The prompt installs the binary and puts the schema and config in the right planning root for either a repo-local or store-backed project.

To remove Specwright, see [Uninstall](uninstall.md).
