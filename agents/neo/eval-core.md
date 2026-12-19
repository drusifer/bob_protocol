# EVAL-3 core implementation interface

`bobp.tools.persona_eval_benchmark.prepare(root, manifest, git=absolute_git_path, extra_assets=())`
returns a newly allocated existing-layout `build/persona-eval/benchmark-workspace/iteration-N`.
There is no separate runner. EVAL-7 owns CLI, shared Promptfoo dispatch and reports.

Manifest schema_version 1 requires snapshots and models; repeats defaults to 1.
Snapshot entries use `{id, revision}` or `{id, directory, sha256}`. Directory paths
are absolute; SHA-256 identifies the canonical allowlisted content map.
Models use `{id, provider: "anthropic", model, settings?, overrides?}`. Settings
support max_tokens (1..16384) and temperature (finite 0..1). Persona overrides map
known lowercase persona names to `{model, settings?}`. Explicit model strings
are frozen by configuration, not resolved against a remote model catalog.
Optional limits: timeout_seconds, max_calls, max_repairs, response_bytes,
context_bytes; defaults and maxima are in LIMITS. Unknown fields fail closed.

Git snapshots resolve full commit IDs and read only regular blobs from the
packaged root AGENTS, bob-protocol, and all ten persona/role files. Historical
Python, project context, templates beyond the explicit allowlist, install hooks
and executables never execute or enter the snapshot. Unsupported layouts fail.

`verify_experiment` checks immutable record, snapshots and current fixed evaluator
fingerprints. Pass the same trusted extra_assets tuple at preparation and use;
EVAL-7 should supply actual provider/assertion/runtime executable assets and reject
unrecorded runtime before execution. Provider code does not exist in EVAL-3, so
prepare's `runtime_assets_recorded` may legitimately be false; it is not a runtime
verification claim. Limits participate in cohort identity. Model configurations
are separate explicit dimensions and must participate in within-model report
comparison keys. Fingerprints detect changes, not external evidence authenticity.

`persona_eval_sast.scan_source` and `scan_file` return actual versioned AST findings
and nullable quality. Rules: dynamic eval/exec, subprocess shell / os.system,
pickle/marshal/unsafe YAML load, bare-except. This is syntax-only, with no general
alias or dataflow analysis, and never authorizes source execution.

`persona_eval_correctness.check_candidate(path, scratch=trusted_build_directory)`
reads and binds source, performs Linux bubblewrap preflight, and compares outputs
against packaged Trin-authored cases in the parent. Input-only descriptors preserve
tuple/generator invalid cases; expectations are never mounted in the sandbox.
Windows returns unsupported without a subprocess. Linux uses fixed system
executables, isolated namespaces, read-only runtime and candidate, cleared env,
resource/time/file-output bounds, and descendant teardown. Real Linux known-good,
wrong, crash and infinite-loop tests are present but skipped on this Windows host;
no Linux isolation or executed-correctness assurance is claimed by these results.

Evidence: initial missing-module red at build/eval-briefs/EVAL-3-red.out;
focused green at build/eval-briefs/EVAL-3-focused-pass.out (25 passed, 4 Linux-only
skips, 521 deselected). Full pre-handoff evidence is recorded in state and CHAT.

## EVAL-4 correction round 1

Verification now checks semantics independently of ordinary content hashes:
outer schema version, fixed task text, runtime asset flag, exact Cartesian run
inventory (including types), snapshot inventory/record shape, resolved revision
identity, directory identity, and bounded text-only allowlisted content.

The driver captures exact builtin types, repr and C string encoding before loading
candidate source. Typed input snapshots distinguish tuple/list and bool/int/float;
post-load output uses captured encoding and os.write instead of json.dumps/print.
Builtin or json namespace replacement marks observations invalid. Trusted helper
tests simulate repr/json replacement without importing any candidate on Windows.
Mutation + repr-spoof and JSON-spoof candidates have Linux-only regressions.
This is conventional monkeypatch hardening, not a claim that Python reflection or
arbitrary hostile native code can be made tamper-proof within one interpreter.
Real Linux sandbox observations remain unavailable on this host.

Correction evidence: EVAL-4-review-red.out preserves Trin's three reproduced
semantic failures; EVAL-3-fix1-driver-red.out is helper TDD red;
EVAL-3-fix1-focused-pass.out records 34 passed, 6 Linux skips, 521 deselected.

## SEC-024 correction

Each parent case generates a fresh unpredictable 32-byte completion nonce. The
driver fully consumes the stdin envelope before importing candidate code and
removes the envelope; only a private local retains the nonce, never argv/env or
candidate input. Its captured final serializer emits that nonce. Parent parsing
requires exactly one JSON record, exact fields/boolean types, no duplicate keys,
and the matching nonce. Plain stdout forgery followed by exit 0 and extra stdout
cannot satisfy this completion contract. This is the approved narrow mitigation;
arbitrary hostile Python reflection is still outside the assurance claim.

Host-safe parser tests reject missing/wrong nonces, duplicate fields and extra
records; Linux-only candidates test early exit/stdout forgery and extra output.
Focused evidence: EVAL-3-sec024-focused-pass.out, 39 passed/8 Linux skips. Red
reproduction saved in EVAL-3-sec024-red.out. Real Linux proof remains unavailable.
