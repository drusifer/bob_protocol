# Fixed workflow benchmarks

> **Retired / Superseded (2026-12-20):** The Promptfoo/Node/TypeSafe/`bwrap` benchmark runner (`bobp persona-eval`, `install-evals-local`, `verify-evals-local`, `benchmark-eval`) documented below has been retired and removed in Sprint `INSPECT_EVAL`. It is replaced by the Python-only **`bobp/eval/`** package powered by **`inspect-ai`** (`bobp[evals]`, invoked via `uv run bobp eval` or `uv run bobp make eval`). See [`docs/sprints/ARCH_INSPECT_EVAL.md`](sprints/ARCH_INSPECT_EVAL.md), [`docs/DECISIONS.md`](DECISIONS.md) (`ADR-IEVAL-1`..`6`), and [`docs/SDLC.md`](SDLC.md) §§2–3. The content below is preserved strictly as historical audit evidence from 2026-12-19.

---

Benchmark mode extends `bobp persona-eval` and its existing Promptfoo executor.
It measures a fixed fifteen-stage API workflow across ten personas on a small
interval-merging task. It does not measure native Codex/Claude agent autonomy or
general software-engineering ability. The twelve legacy persona/Jev suites and
their prerequisites are unchanged.

**Acceptance checkpoint (2026-12-19):** actual pinned Promptfoo provider/assertion
execution and supported Windows/offline behavior have independent evidence in
[Trin's EVAL-8 report](../agents/trin/EVAL-8-review.md). That evidence is not full
acceptance: the historical [SEC-025 recheck](../agents/trin/EVAL-8-sec025-review.md)
found unavailable checker identity and incomplete inventory failure paths. Trin's
round-2 recheck passed, and [Switch's final review](../agents/switch/reviews/2026-12-19-eval-phase2.md)
closed the code finding. [Morpheus's EVAL-10 review](../agents/morpheus/EVAL-10-review.md)
approved the supported Windows/offline code architecture and accepted EVAL-ADR-6.
Genuine Linux correctness/containment remains blocked as described below;
repository SAST coverage gaps remain outstanding. [Windows source-copy conformance](../agents/tank/eval-conformance-p2-result.md)
passed clean/install/full tests/build/package: 666 passed, 37 skipped, 464 subtests,
and a separate package regression passed. All sixteen actual Promptfoo cases retain
provider/assertion/report evidence; expected child status 100 is not live benchmark
success. Historical failed copies remain preserved. This reused the verified local
npm runtime and is not clean-machine provisioning proof. No paid benchmark, model superiority, full sprint
completion or launch is claimed.

## Credential-free demonstration

Use the local pinned runtime provisioned by the targets in [SDLC.md](SDLC.md).
Node must be at least 22.22.0 and Promptfoo must match the packaged pin and lock.
For a new project-local runtime, with Node/npm already available at the stated
absolute paths, the Windows provisioning commands are:

```powershell
uv run bobp make install-evals-local "EVAL_NODE=C:/Program Files/nodejs/node.exe" "EVAL_NPM_CLI=C:/Program Files/nodejs/node_modules/npm/bin/npm-cli.js"
uv run bobp make verify-evals-local "EVAL_NODE=C:/Program Files/nodejs/node.exe"
```

These install the packaged npm lock under ignored `build/eval-runtime`; they do
not authorize global installation. Provisioning can require network access;
the subsequent offline workflow uses fixture transport. Legacy `--setup`
instructions and TypeSafe grading apply to persona/Jev suites, not a requirement
to supply credentials for this benchmark demo.
On Windows set these variables in the current PowerShell session:

```powershell
$env:BOBP_NODE = 'C:/Program Files/nodejs/node.exe'
$env:BOBP_PROMPTFOO = "$PWD/build/eval-runtime/node_modules/.bin/promptfoo.cmd"
uv run bobp make benchmark-eval ARGS="--benchmark demo"
```

`demo` snapshots the packaged persona data and prints a new experiment directory.
Pass that directory as `PATH` below (quote paths containing spaces). Preparation
requires no credentials or installed Promptfoo. Every run uses the actual pinned
Promptfoo Python provider and assertion, with identical scheduling and parsing
for offline fixtures and the Anthropic transport.

```text
uv run bobp make benchmark-eval ARGS="--benchmark run --experiment PATH --adapter offline"
uv run bobp make benchmark-eval ARGS="--benchmark run --experiment PATH --adapter offline --scenario missing-usage"
uv run bobp make benchmark-eval ARGS="--benchmark report --experiment PATH"
```

Offline runs need no provider/TypeSafe credentials or network calls. Every row is
marked synthetic and excluded from live rankings. On Windows, independent
candidate execution is unsupported: source scanning and workflow measurement
still run, but correctness stays unavailable and the run exits **1**, even for
the `good` fixture. It never executes candidate Python on the Windows host.
On Linux, actual candidate execution also requires a working bubblewrap adapter;
executable presence alone is insufficient.

Scenarios: `good`, `wrong`, `crash`, `timeout`, `repair`, `exhausted`,
`missing-usage`, `missing-scan`, `incomplete`, `duplicate`, `conflict`,
`fingerprint-mismatch`, `bad-json`, `truncated`, `api-error`, `deadline`.
`duplicate` repeats an identical usage record without charging twice; `conflict`
makes usage unknown. Incorrect/crashing/timing-out sources only execute within
supported Linux isolation. `repair` demonstrates a rejected review followed by
another implementation and all affected gates. `deadline` injects a transport
timeout; it is a synthetic failure fixture, not a wall-clock performance claim.

## Explicit matrices

`--benchmark prepare --manifest manifest.json` accepts schema version 1:

```json
{
  "schema_version": 1,
  "snapshots": [{"id": "revision-a", "revision": "FULL_LOCAL_GIT_COMMIT"}],
  "models": [{
    "id": "configuration-a", "provider": "anthropic", "model": "EXPLICIT_MODEL_ID",
    "settings": {"max_tokens": 4096, "temperature": 0},
    "overrides": {"neo": {"model": "EXPLICIT_MODEL_ID"}}
  }],
  "repeats": 2
}
```

Select real local Git revisions and model IDs; none are chosen implicitly.
Alternatively each snapshot has `id`, absolute `directory`, and `sha256`, the
content identity of the exact allowlisted persona/protocol files. Historical
source is read as data, never checked out, installed or imported. Unsupported
layouts and unknown fields fail before execution. Optional limits are
`timeout_seconds`, `max_calls`, `max_repairs`, `response_bytes`, `context_bytes`.
Defaults/maxima are 300 seconds, 64 calls, 2 repairs, 262144 response bytes and
1048576 context bytes; limits may be lowered. Definitions are never truncated.

Live execution additionally requires `--adapter anthropic --allow-paid`,
`ANTHROPIC_API_KEY`, explicit approved model settings and usable Linux isolation
before any request. Only the fixed Anthropic Messages HTTPS endpoint is used,
without tools, redirects or retries. It sends selected persona/protocol text,
the fixed task, accumulated artifacts and current source/checks. No paid call
is part of the offline demonstration.

## Evidence and interpretation

Experiments and attempts are exclusive directories under the project's `build/`.
Running again creates another attempt; failures are retained. Reports replay
the preserved attempt evidence and write content-addressed JSON and Markdown.
Identical report replay does not overwrite or modify original evidence.

Preparation freezes source, task, scanner, cases, limits, workflow and packaged
provider/assertion identities. The installed Node/Promptfoo executable and
bridge identities are frozen at the first run and verified before dispatch.
Prepare/report do not execute Promptfoo. Changed executable or evaluator assets
require a newly prepared experiment. Fingerprints detect content changes; they
do not authenticate externally edited evidence.
[EVAL-ADR-6](sprints/ARCH_EVAL_ENHANCEMENTS.md#eval-adr-6-freeze-installed-runtimes-at-first-run)
accepts this two-stage freeze and supersedes the earlier preparation-time
executable wording. A prepared experiment is not yet execution-ready: runtimes
must be captured before execution, revalidated at live boundaries and included
in comparison cohorts. This is not literal preparation-time freezing of installed
executables, nor acceptance of the still-unverified Linux execution path.

Per-call records are authoritative for additive Anthropic usage: uncached input
+ cache-read input + cache-creation input + output. Missing categories remain
unknown, never zero. Identical event IDs deduplicate; conflicting records,
missing calls or unknown semantics make tokens null. Promptfoo aggregate usage
is not added to these totals. Requested and provider-reported model identities
are separate; the latter does not prove model weights.

Elapsed time spans Bob's first call through final completion, including checks,
reviews and repairs; incomplete or invalid clocks yield null. `checks_seconds`
separately records check work already included in elapsed time. Narrow AST SAST
findings are genuine syntax-based checks for dynamic execution, shell calls,
unsafe deserialization and bare exceptions. A clean score is not a security
guarantee; aliases/dataflow and repository-wide security are outside coverage.
The scanner is `python-ast-v1`: quality starts at 100, subtracts 20 per high
finding and 5 per medium finding, and is floored at zero. Syntax errors, missing
source or failed scans yield null quality. Preserve scanner/rule/source identities
and findings with this derived axis; it does not replace gitleaks or dependency
audits, and does not establish general Python/Jinja SAST coverage.

Eligibility requires independent correctness, closed source-linked workflow,
available SAST, complete usage/time and matching fingerprints. Reports retain
ineligible attempts and show nullable axes, sample counts and min/median/max.
A single sample explicitly lacks variability evidence. Live rankings use only
eligible, comparable nonsynthetic rows, independently for each axis; there is
no combined score.
Reports retain raw per-attempt quality, tokens and elapsed seconds even when the
attempt is ineligible. Each cell's axis statistics count available values, so
sample counts can differ across axes and from successful-attempt counts. Read
the eligibility reasons and synthetic flag alongside the numbers; fixture token
counts are not measured provider billing or model performance.

Exit codes: **0** preparation or eligible evaluated results; **1** evaluated
failure/ineligibility; **2** invalid input or missing prerequisites. A zero
Promptfoo exit alone never proves benchmark success.

Correctness provenance records the system candidate Python and bubblewrap
separately from collector Python, including resolved paths, executable digests,
versions, sandbox arguments and content inventories of mounted runtime trees.
Each tree is bounded to 100,000 entries, 8 GiB total and 256 MiB per file;
exceeding these limits makes execution unavailable. Inventories include link
targets and regular-file contents, without traversing directory symlinks.
Runtime drift blocks dispatch/provider requests and candidate execution, and
executed checks must match the frozen identity during report replay. Windows
records explicit unsupported status with null execution identities. Prepare
and report do not probe runtimes. This is change detection, not authentication
or protection against concurrent privileged runtime replacement. Hashing cost
is included in workflow elapsed time; Linux performance remains to be measured.

## Outstanding Linux verification

The existing local route was probed with `uv run bobp make probe-eval-linux`.
The corrected WSL Ubuntu/Docker launch reached the pinned cached Alpine image,
then failed with `unshare: unshare(0x10000000): Operation not permitted` (Make
exit 2). [Tank's report](../agents/tank/eval-linux-probe.md) links the separate
launcher and namespace-denial logs under `build/eval-linux/`. No candidate ran.
The kernel-versus-container-policy cause is undetermined; this blocks that route,
not every Linux host. Installing packages alone cannot fix the observed EPERM.
Do not repeat an unchanged probe, disable sandbox policy or use a privileged
fallback to obtain a passing result.

A future authorized run needs a genuine Linux environment with working
unprivileged user/network/PID namespaces and the adapter's trusted
`/usr/bin/bwrap` and `/usr/bin/python3`. System Python must report a standard
library under `/usr/lib/python*`; `/lib` and `/lib64`, when present, are mounted
read-only. Pin and record the actual checker Python/bubblewrap versions,
executable digests, sandbox arguments and complete mounted-tree inventory.
Collector Python is a separate identity. Both successful namespace preflight
and complete available provenance are required; equality of unavailable records
is insufficient. SEC-025's code correction is independently closed; genuine
Linux checker-identity and containment evidence is still required for acceptance.
Candidate execution must retain no credentials, no network, bounded resources,
read-only inputs and process-group cleanup. The repo collector additionally
needs the locked uv/Python development environment, GNU make and the packaged
Promptfoo runtime for integration checks. No Linux provisioning success is
recorded, and `probe-eval-linux` is only a prerequisite diagnostic.

After prerequisites change and the conductor assigns the Make slot, these
existing commands select the retained checker and identity regressions from
the repository root (not run by EVAL-12):

```sh
uv run bobp make test-q ARGS="-k 'benchmark_real_linux_candidate or benchmark_linux_driver_spoof or benchmark_linux_stdout_forgery' -rs"
uv run bobp make test-q ARGS="-k 'benchmark_runtime_identity or sec025_review or sec025_live' -rs"
```

The first selection covers known-good, known-bad, import crash, timeout and
driver-observation negatives. A skipped case is still outstanding. The second
includes simulated identity failures; passing it alone does not prove actual
Linux provenance or containment. For actual Promptfoo integration, provision
the same local lock with verified absolute Linux Node/npm-cli.js paths via
`install-evals-local`, verify with `verify-evals-local`, set `BOBP_NODE` and
`BOBP_PROMPTFOO` to the absolute Node and local `.bin/promptfoo` paths, then use
the demo/run/report commands above with `--adapter offline` only.

Outstanding acceptance also requires Trin/Switch's real sandbox checks from
[UAT-9](sprints/UAT_PLAN_EVAL_ENHANCEMENTS.md): host sentinel and protected
expectation access denied, network denied, oversized output bounded, and no
surviving descendants after normal/error/timeout outcomes. No completed dedicated
containment run or universal command for those checks exists in the retained
evidence; the existing pytest selections must not be presented as covering them.
Preserve the exact environment, commands, non-skipped results and checker
identity with that future evidence before changing the blocked disposition.
