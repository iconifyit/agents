---
name: deploy-script
description: >
  Config-driven, action-agnostic "guarded runner" for deploy scripts. Ships a
  generic engine (`deploy-lib.sh`) + a thin entry (`deploy.sh`) that are
  byte-identical everywhere, plus a per-stack config (`deploy.config.sh`) that is
  the ONLY bespoke file. The engine wraps any action (cdk/terraform/serverless/a
  raw command) in the mandatory guardrails — robust `.env` loading, tool +
  required-var checks, AWS account verification, final confirmation, optional
  state backup. Use whenever adding or fixing a deploy script. Claude AUTHORS the
  files; a human runs them.
---

# deploy-script

A deploy script is the single, human-run entry point for shipping a stack. Its
job is not just to run the action — it is to make a wrong, unconfirmed, or
misconfigured run *hard*. Rather than copy a 150-line bash script per stack and
let them drift, this skill ships a **config-driven guarded runner**:

| File | Per stack? | Role |
| --- | --- | --- |
| `cli/deploy-lib.sh` | **identical** | the engine — all guardrails + orchestration |
| `cli/deploy.sh` | **identical** | thin bootstrap: source config, source engine, `main "$@"` |
| `cli/deploy.config.sh` | **bespoke** | the ONLY file you edit per stack — pure declaration + `run_action()` |

The engine is **action-agnostic**: the config declares what to run via
`run_action()`, so the same guardrails wrap `cdk deploy`, `terraform apply`, a
`serverless` deploy, or a raw command. CDK is just the bundled preset.

## When to use

- A stack has no deploy script and you're asked to add one.
- An existing `deploy.sh` is missing guardrails (no account confirmation, no
  required-var check, fragile `.env` loading, `npx cdk`, …) — replace it with the
  engine + a config.

Claude authors the files; the human runs them (see the **never-deploy** rule).

## How to apply it to a stack

1. **Vendor the two identical files** into the repo's `cli/`: copy
   `deploy-lib.sh` and `deploy.sh` from this skill folder verbatim. They are
   vendored (not symlinked) so the script is self-contained for CI.
2. **Write `cli/deploy.config.sh`** — start from the matching preset in this
   skill folder (`deploy.config.cdk.sh` for a CDK stack) and fill in the
   declarations + `run_action()`. This is the only thinking step.
3. **Verify:** `bash -n cli/deploy.sh cli/deploy-lib.sh cli/deploy.config.sh`
   (parse-only). Do **not** run the deploy.
4. **Hand off.** The human runs `bash cli/deploy.sh`.

## The config contract

`cli/deploy.config.sh` is sourced before the engine. It declares:

| Name | Type | Meaning |
| --- | --- | --- |
| `STACK_NAME` | string **(required)** | names the stack; shown in the summary |
| `AWS_PROFILE` | string **(required)** | the profile every action runs as. No default and no prompt — unset aborts |
| `EXPECTED_AWS_ACCOUNT` | string **(required)** | the account id `AWS_PROFILE` must resolve to; a mismatch aborts |
| `VERIFY_AWS_ACCOUNT` | `true`/`false` **(required)** | run the account-confirm prompt. Must be an exact boolean — any other value aborts. `false` skips the account comparison but **not** the `AWS_PROFILE` requirement |
| `REQUIRED_TOOLS` | array | CLIs that must be on PATH (dependency check) |
| `REQUIRED_VARS` | array | additional env var names that must be non-empty |
| `DEFAULT_ACTION` | string | what a run with no arguments does (default `deploy`). `run_action` uses it as `${1:-$DEFAULT_ACTION}`, and the final confirmation names it. Owned by the config: a different value in `.env` aborts, because the read-only decision is made from the config's value |
| `READONLY_ARGS` | array | commands that are read-only (e.g. `synth diff plan`). A run is read-only — no confirmation, no backup — only when the **first** argument (or `DEFAULT_ACTION`, when there is none) is one of them |
| `BACKUP_BUCKET` / `BACKUP_PREFIX` | string | optional pre-action S3 snapshot + restore-on-failure |
| `PREVIEW_ACTION` | string | a `READONLY_ARGS` command (e.g. `diff`) the engine runs on a mutating run, under "PREVIEW (read-only)", after the deployment summary and before the final `confirm` prompt, so the change is seen before it is approved. A non-zero exit stops the run before the prompt; empty output is shown and the prompt still asked (the engine never parses it). Owned by the config: a `.env` value aborts; a value outside `READONLY_ARGS` aborts. Unset: no preview. The CDK preset sets `diff`. Being in `READONLY_ARGS` only skips the prompts; it does not stop the action writing to AWS, so the action itself must be read-only: CDK's default `diff` creates a change set, and the preset's `diff` passes `--method=template` |
| `run_action()` | **function (required)** | the command the guardrails wrap; receives `"$@"`, and runs `$DEFAULT_ACTION` when given none |
| `build_artifacts()` | function (optional) | build steps (zip, layer install) — runs every command |
| `pre_deploy()` / `post_deploy()` | function (optional) | run around a non-read-only `run_action` |

## Engine flow (fixed, in `deploy-lib.sh`)

```text
main "$@":
  require run_action()                         # config must define it
  detect read-only mode (first arg ∈ READONLY_ARGS)
  load_env_file                                # robust parser (below)
  check_tools                                  # REQUIRED_TOOLS on PATH
  require_config                               # guardrail: AWS_PROFILE + EXPECTED_AWS_ACCOUNT
                                               #   + VERIFY_AWS_ACCOUNT + STACK_NAME + REQUIRED_VARS.
                                               #   EVERY path, before any AWS call.
  build_artifacts        (if defined)
  verify_account                               # guardrail: account match + confirm (unless VERIFY_AWS_ACCOUNT=false)
  if not read-only:
      confirm_action "$@"                      # guardrail: final go/no-go, naming the action
      backup_state       (if BACKUP_BUCKET)    # snapshot + restore-on-failure trap
      pre_deploy         (if defined)
  run_action "$@"                              # the wrapped action
  post_deploy            (if defined, not read-only)
```

## Non-negotiable guardrails (the reason the engine exists)

1. **No implicit AWS target — ever.** The engine sets no default for any variable
   that determines which account and profile an action runs against, and never
   prompts for one. `AWS_PROFILE`, `EXPECTED_AWS_ACCOUNT`, `VERIFY_AWS_ACCOUNT`
   and `STACK_NAME` are all mandatory, checked on **every** path (read-only
   included) before any AWS call, and `--profile` is passed to every `aws` and
   action invocation. A default, an omitted `--profile`, or a prompt all mean the
   same thing: falling back to the ambient credentials of whatever machine ran
   the script. On a workstation configured with several AWS accounts — or in a
   checkout belonging to a different project — that is an action against the
   wrong account. `AWS_REGION` is the sole permitted fallback: it selects where
   resources go, not which account they go to.
2. **AWS account verification** before any deploy — `aws sts get-caller-identity
   --profile "$AWS_PROFILE"`, compare the resolved account against
   `EXPECTED_AWS_ACCOUNT` and abort on a mismatch, then print Profile / Account /
   Expected / Alias / Region and prompt `Is this the correct AWS account? Type confirm to continue, anything else cancels:`, continuing only when
   the operator types `confirm`; any other answer, or end of input, aborts. The machine check comes first: a prompt alone is answered
   from memory, late in a session. (`VERIFY_AWS_ACCOUNT=false` only for genuinely
   non-AWS actions; it never relaxes the `AWS_PROFILE` requirement.)
3. **Final confirmation** — print the summary, which names the action (the
   arguments, or `DEFAULT_ACTION` when there are none), prompt `Proceed with deployment? Type confirm to deploy, anything else cancels:`, again continuing only on `confirm`.
   Declining exits non-zero, so a caller never reads a cancelled deploy as a
   successful one. Skipped only in read-only mode.
4. **Required-var validation** — collect and report ALL missing config and
   `REQUIRED_VARS` names in one message, before touching the action.
5. **Tool/dependency check** — every `REQUIRED_TOOLS` entry must be on PATH.
6. **Robust `.env` loading** — line-by-line, strip quotes, honor `export `,
   PRESERVE SPACES. **Never** `set -a; . .env` / `source .env`: a value with a
   space (e.g. `DROPBOX_MONITORED_ROOT=/Current Projects`) is parsed as a command
   and the deploy breaks.
7. **Run the LOCAL `cdk` binary** (CDK preset) — `"$HERE/node_modules/.bin/cdk"`,
   never `npx cdk`/bare `cdk`: a global dotenvx-wrapped shim can shadow the CLI
   and exit 0 without synthesizing — a silent no-op deploy.
8. **Read-only actions stay fast** — a first argument in `READONLY_ARGS` (e.g.
   `synth`, `diff`) skips confirmation + backup. Only the first argument
   counts: it is the command `run_action` runs, so `deploy.sh deploy synth` is
   still confirmed.
9. **Claude never runs it** — author the files; the human deploys.

## The robust `.env` loader (in the engine — do not reinvent per stack)

```bash
# Trims leading and trailing whitespace in pure bash. NEVER use `xargs` for this:
# it interprets quotes, so an apostrophe (for example in a .env comment line)
# fails with "xargs: unterminated quote" before the comment is skipped.
trim_ws() { local v="$1"; v="${v#"${v%%[![:space:]]*}"}"; printf '%s' "${v%"${v##*[![:space:]]}"}"; }

load_env_file() {
    local ENV_FILE="${1:-$HERE/.env}"
    [ -f "$ENV_FILE" ] || { warn "Env file $ENV_FILE not found. Skipping."; return 0; }
    info "Loading env vars from $ENV_FILE"
    local key value
    while IFS='=' read -r key value || [ -n "$key" ]; do
        key="$(trim_ws "$key")"
        [[ -z "$key" || "$key" == \#* ]] && continue
        [[ "$key" == export* ]] && key="$(trim_ws "${key#export }")"
        value="${value%\"}"; value="${value#\"}"; value="${value%\'}"; value="${value#\'}"
        export "$key=$value"
    done < "$ENV_FILE"
}
```

## CDK preset (`deploy.config.cdk.sh`)

The bundled preset wires the engine for a CDK stack: `REQUIRED_TOOLS=(aws node
npm)` (cdk is invoked via the local binary, not PATH), `READONLY_ARGS=(synth diff
ls list)`, a `build_artifacts()` that `npm install`s any `LAYER_DIRS`, and a
`run_action()` that runs the **local** cdk binary. `deploy` passes
`--require-approval never`: CDK's default asks its own `(y/n)` on IAM and
security-group changes, a third prompt in another format, and the engine's two
`confirm` prompts already gate every deploy. `diff` passes `--method=template`, so it compares
templates and never creates a change set (CDK's default does).

```bash
run_action() {
    local cmd="${1:-$DEFAULT_ACTION}"
    local extra=()
    [ "$cmd" = "diff" ] && extra=(--method=template)
    [ "$cmd" = "deploy" ] && extra=(--require-approval never)
    "$HERE/node_modules/.bin/cdk" "$cmd" "$STACK_NAME" --profile "$AWS_PROFILE" ${extra[@]+"${extra[@]}"}
}
```

Invocation: `bash cli/deploy.sh` (deploy), `bash cli/deploy.sh synth` / `diff`
(read-only).

## Optional: pre-action state backup

If the stack owns mutable state a bad run could corrupt (e.g. ingest cursors in
S3), set `BACKUP_BUCKET`/`BACKUP_PREFIX`. The engine snapshots that prefix to a
temp dir and installs an `EXIT` trap that restores it on non-zero exit. Omit when
the stack only writes new objects.

## Notes & caveats

- **Vendored, not symlinked.** `deploy-lib.sh` + `deploy.sh` are copied into each
  repo so the deploy is self-contained in CI. This skill is the single source of
  truth — when the engine changes, re-vendor.
- **Lambda zip hash-skip:** for stacks that bundle a `lambda.zip`, do the
  hash-and-skip-if-unchanged in `build_artifacts()`. The zip is a gitignored
  build artifact — absent in a clean checkout — so any test needs to build first.
- **`--no-package-lock`** on layer `npm install` so a deploy leaves no untracked
  lockfile.
- Relates to the **never-deploy** rule (Claude authors, human runs) and the
  **command-narration** preference (explain state-changing steps).
- Engine reference derived from `gh-flickr/cli/deploy.sh`.
