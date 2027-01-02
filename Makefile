.DEFAULT_GOAL := help

# Build/test/package targets for developing bobp itself.
# Everything for installing/updating/diffing the Bob Protocol into other
# projects now lives in the `bobp` CLI (bobp install/update/pull/diff/clean) —
# see bobp/templates/Makefile for what gets installed there.
#
# Python commands run through uv and the project .venv. `.python-version` tracks
# the latest available Python 3.15 patch; `uv.lock` records latest compatible deps.
#
# `clean` resets the whole dev environment: it removes build/, dist/, *.egg-info
# AND the project .venv (the usual Python convention). Rebuild with `install`
# (test/build/security-scan-python depend on it, so they rebuild it on demand).
# `distclean` is only an alias of `clean`.

# ── Build-time tools (explicit; nothing is looked up on PATH) ──────────────────
# BUILD TIME (building, testing, linting bobp with this Makefile) must not depend
# on a developer's ambient PATH or environment. Every tool the recipes run is a
# variable here, defaulting to its standard install location for the OS. Override
# per machine on the command line (or in the environment for ?= variables; UV is
# command-line-only, see below), e.g.
#   make UV=/opt/uv/bin/uv GITLEAKS=/opt/gl/gitleaks test
# RUN TIME (the bobp CLI itself) may use PATH; that is resolved separately by
# bobp/tools/_tools.py (env BOBP_<NAME> > ~/.config/bobp/config.yaml > PATH).
#
# SHELL is pinned per OS so no recipe depends on which sh/cmd make happens to
# find. Windows: cmd.exe. Linux/macOS/CI: /bin/sh. Recipes are therefore written
# to run unchanged under BOTH (no `test`, `||`, `{ }`, `$(...)`, grep, awk, sed).
# Targets that cannot be (release, deploy-forgejo) are POSIX-only: on Windows
# they are stubs that fail with a clear message; run them on Linux/macOS or CI.
#
# ── Bare-machine bootstrap (`deps`) ────────────────────────────────────────────
# `deps` installs the build-time tools this Makefile pins when they are missing
# at their pinned path, then `install` lets uv fetch its own Python 3.15. Every
# target that runs uv depends on `deps`, so on a fresh clone `make build` (or
# `bobp make build`) installs everything and builds. Each tool is checked by
# path; when all are present `deps` is a fast no-op and touches no network.
#   Windows: winget (absolute path, user scope, no admin) installs uv and gitleaks
#            into WinGet\Links, which is exactly where UV and GITLEAKS point.
#   Linux/macOS: uv via its versioned official installer downloaded to build/,
#            verified against UV_INSTALLER_SHA256, then run into $(UV_DIR)
#            (default $(HOME)/.local/bin; no sudo, no shell profile edits, updater
#            disabled). gitleaks is NOT installed or checked by `deps` on POSIX
#            (only security-scan-secrets and install-hooks require it, via NEED_GITLEAKS).
# The first command on a bare Windows machine is installing make itself:
#   winget install --exact --id ezwinports.make --source winget --version 4.4.1
# then: "%LOCALAPPDATA%\Microsoft\WinGet\Links\make.exe" build   (see docs/SDLC.md §2)
# Versions are pinned for fresh installs only; an existing tool is left as is.
UV_VERSION          ?= 0.13.17
# SHA-256 of uv-installer.sh for UV_VERSION (Linux/macOS deps); update with UV_VERSION.
UV_INSTALLER_SHA256 ?= 36f357cce9558b7679f91d20c67afb0f8d48f5d782c377683ce72bf85f1142bc
GITLEAKS_VERSION    ?= 8.30.0

ifeq ($(OS),Windows_NT)
$(if $(LOCALAPPDATA),,$(error LOCALAPPDATA is not set))
SHELL     := C:/Windows/System32/cmd.exe
.SHELLFLAGS := /c
WINGET_LINKS := $(LOCALAPPDATA)/Microsoft/WinGet/Links
WINGET    ?= $(LOCALAPPDATA)/Microsoft/WindowsApps/winget.exe
UV_DEFAULT := $(WINGET_LINKS)/uv.exe
GIT       ?= C:/Program Files/Git/cmd/git.exe
GITLEAKS  ?= $(WINGET_LINKS)/gitleaks.exe
GH        ?= C:/Program Files/GitHub CLI/gh.exe
MERMAID_NODE ?=
MERMAID_NPM  ?=
HELP_RUN     = $(PYX)
HELP_IS_WIN := 1
UVX          = $(dir $(UV))uvx.exe
WINGET_INSTALL = "$(WINGET)" install --exact --id $(1) --version $(2) --source winget --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
INSTALL_UV       = $(call WINGET_INSTALL,astral-sh.uv,$(UV_VERSION))
INSTALL_GITLEAKS = $(call WINGET_INSTALL,Gitleaks.Gitleaks,$(GITLEAKS_VERSION))
# $(call ENSURE,<path>,<install command>): install only if <path> is missing.
ENSURE   = if not exist "$(1)" $(2)
# $(call REQUIRE,<path>,<message>): fail if <path> is still missing.
REQUIRE  = if not exist "$(1)" (echo $(2)& exit /b 1)
else
$(if $(HOME),,$(error HOME is not set))
SHELL        := /bin/sh
CURL         ?= $(firstword $(wildcard /usr/bin/curl /usr/local/bin/curl /opt/homebrew/bin/curl) /usr/bin/curl)
UV_DEFAULT   := $(firstword $(wildcard $(HOME)/.local/bin/uv $(HOME)/.cargo/bin/uv /usr/local/bin/uv /usr/bin/uv /opt/homebrew/bin/uv) $(HOME)/.local/bin/uv)
GIT          ?= $(firstword $(wildcard /usr/bin/git /usr/local/bin/git /opt/homebrew/bin/git) /usr/bin/git)
GITLEAKS     ?= $(firstword $(wildcard $(HOME)/.local/bin/gitleaks /usr/local/bin/gitleaks /usr/bin/gitleaks /opt/homebrew/bin/gitleaks) /usr/local/bin/gitleaks)
GH           ?= $(firstword $(wildcard /usr/bin/gh /usr/local/bin/gh /opt/homebrew/bin/gh $(HOME)/.local/bin/gh) /usr/bin/gh)
MERMAID_NODE ?= $(firstword $(wildcard /usr/bin/node /usr/local/bin/node /opt/homebrew/bin/node))
MERMAID_NPM  ?= $(firstword $(wildcard /usr/bin/npm /usr/local/bin/npm /opt/homebrew/bin/npm))
HELP_PY      := $(firstword $(wildcard /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3))
HELP_RUN      = $(if $(HELP_PY),"$(HELP_PY)",$(PYX))
HELP_IS_WIN  := 0
UV_DIR        = $(patsubst %/,%,$(dir $(UV)))
UVX           = $(dir $(UV))uvx
SHA256_CHECK = if [ -x /usr/bin/sha256sum ]; then /usr/bin/sha256sum -c -; elif [ -x /bin/sha256sum ]; then /bin/sha256sum -c -; elif [ -x /usr/bin/shasum ]; then /usr/bin/shasum -a 256 -c -; else echo "deps: need sha256sum or shasum to verify build/uv-installer.sh" >&2; exit 1; fi
INSTALL_UV       = mkdir -p build && "$(CURL)" --proto '=https' --tlsv1.2 -LsSf -o build/uv-installer.sh https://releases.astral.sh/github/uv/releases/download/$(UV_VERSION)/uv-installer.sh && printf '%s  %s\n' "$(UV_INSTALLER_SHA256)" build/uv-installer.sh | ( $(SHA256_CHECK) ) && /usr/bin/env UV_INSTALL_DIR="$(UV_DIR)" UV_NO_MODIFY_PATH=1 UV_DISABLE_UPDATE=1 /bin/sh build/uv-installer.sh
ENSURE   = test -x "$(1)" || { $(2); }
REQUIRE  = test -x "$(1)" || { echo "$(2)" >&2; exit 1; }
endif

# uv exports UV (the path of whichever uv is running) into every `uv run` child,
# so under `uv run bobp make` an environment UV is whatever uv PATH found. To keep
# build time off PATH, UV is overridable only on the command line (make UV=...).
ifeq ($(origin UV),command line)
else
UV := $(UV_DEFAULT)
endif

# Python is only ever run through uv, using the latest resolved environment
# (--python 3.15 --managed-python) so uv never picks an ambient Python from PATH
# or the registry and downloads 3.15 itself on a fresh machine.
#   PY  : bobp's own environment (dev extra); use for project scripts.
#   PYX : stdlib-only one-liners (help, touch, mkdir); no project sync needed.
UV_PY = --python 3.15 --managed-python
PY  = "$(UV)" run $(UV_PY) --extra dev python
PYX = "$(UV)" run $(UV_PY) --no-project python

# Node.js is NOT a bobp build input. It is needed only by the dev-only
# `lint-mermaid` target (mermaid's parser, tools/mermaid_validate). On POSIX,
# MERMAID_NODE and MERMAID_NPM probe fixed standard paths (/usr/bin,
# /usr/local/bin, /opt/homebrew/bin) with no fallback and no PATH lookup; on
# Windows they default to empty. When unset, `lint`/`lint-mermaid` fail closed:
#   make MERMAID_NODE="C:/Program Files/nodejs/node.exe" MERMAID_NPM="C:/Program Files/nodejs/npm.cmd" lint
# Caveat: npm's own launcher still locates `node` itself; that is npm's behavior,
# outside this Makefile.
NEED_NODE = $(if $(and $(MERMAID_NODE),$(MERMAID_NPM)),,$(error lint-mermaid is dev-only: set MERMAID_NODE and MERMAID_NPM to the full paths of node and npm))

# ── Platform-specific file helpers ─────────────────────────────────────────────
# Recipes below call these and never a bare rm/touch/mkdir.
# TOUCH and MKDIR_P are identical on every OS (run through uv's pinned Python).
# RM_RF takes a space-separated list (globs allowed) and uses each OS's own
# native remove, nothing clever:
#   Linux/macOS: rm -rf
#   Windows:     cmd's rmdir /s /q for directories, del /f /q for files, each
#                guarded by `if exist` so a missing path is not an error. $(wildcard)
#                expands globs (cmd's if exist cannot) and yields nothing for
#                missing paths, so `clean` on a clean tree is a no-op.
# `clean` uses RM_RF for build/ and .venv too; see docs/SDLC.md section 9 for how
# removing build/ interacts with the `bobp make` output capture.
TOUCH   = $(PYX) -c "import pathlib,sys; pathlib.Path(sys.argv[1]).touch()" $(1)
MKDIR_P = $(PYX) -c "import pathlib,sys; pathlib.Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)" $(1)

ifeq ($(OS),Windows_NT)
winpath = $(subst /,\,$(1))
# Group the entire IF/ELSE so CMD cannot attach the next target to ELSE.
# DEL may return success for a locked file: verify absence and fail immediately.
# Exit the recipe shell itself: EXIT /B in this & chain can lose failure status.
RM_RF   = $(foreach p,$(wildcard $(1)),(if exist "$(call winpath,$(p))\" (rmdir /s /q "$(call winpath,$(p))" || exit 1) else (if exist "$(call winpath,$(p))" (del /f /q "$(call winpath,$(p))" || exit 1))) & (if exist "$(call winpath,$(p))" (echo RM_RF failed to remove "$(call winpath,$(p))" >&2 & exit 1)) & )rem
else
RM_RF   = rm -rf $(1)
endif

MERMAID_DIR := tools/mermaid_validate
MERMAID_STAMP := $(MERMAID_DIR)/node_modules/.install.stamp
# $(wildcard) instead of `find`: pure make, and Windows has its own unrelated find.exe.
MERMAID_DIAGRAMS := $(wildcard agents/*.diagram.md agents/*/*.diagram.md agents/*/*/*.diagram.md)

.PHONY: deps install-hooks security-scan security-scan-secrets security-scan-python release install eval-setup eval system-install test test-q lint lint-mermaid build clean distclean help

$(MERMAID_STAMP): $(MERMAID_DIR)/package.json | deps
	$(NEED_NODE)
	cd $(MERMAID_DIR) && "$(MERMAID_NPM)" install
	$(call TOUCH,$(MERMAID_STAMP))

deps: ## Install missing build tools (uv; gitleaks on Windows) at their pinned paths; no-op when present
	@$(call ENSURE,$(UV),$(INSTALL_UV))
	@$(call REQUIRE,$(UV),deps: uv is still missing at $(UV) - set UV to the full path of uv)
ifeq ($(OS),Windows_NT)
	@$(call ENSURE,$(GITLEAKS),$(INSTALL_GITLEAKS))
endif

install: deps ## Install bobp and dev dependencies into the uv-managed .venv (uv fetches Python 3.15 if needed)
	"$(UV)" sync $(UV_PY) --inexact --extra dev

eval-setup: deps ## Check CLI harness prerequisites for bobp eval (claude/codex/gemini/uv/uvx/git/make/gitleaks; offline-safe, no eval extra)
	"$(UV)" run $(UV_PY) --extra dev bobp eval setup

EVAL_DIR        ?= build/eval/run
EVAL_SOURCE     ?= .
EVAL_HARNESS    ?= claude
EVAL_PROMPT     ?=
EVAL_REPORT_DIR ?= build/eval
EVAL_JSON_OUT   ?= build/eval/report.json

eval: deps ## Run bobp eval pipeline (setup/prepare/run/score/report); override EVAL_* or pass ARGS="..." (incl. --scenario/--control/--rules/--repeat/--transcript-dir/--tes-file/--skip-linters/--json-out)
ifeq ($(strip $(ARGS)),)
	"$(UV)" run $(UV_PY) --extra dev bobp eval setup
	"$(UV)" run $(UV_PY) --extra dev bobp eval prepare --dir "$(EVAL_DIR)" --source "$(EVAL_SOURCE)"
ifeq ($(strip $(EVAL_PROMPT)),)
	"$(UV)" run $(UV_PY) --extra dev bobp eval run --workspace "$(EVAL_DIR)" --harness "$(EVAL_HARNESS)"
else
	"$(UV)" run $(UV_PY) --extra dev bobp eval run --workspace "$(EVAL_DIR)" --harness "$(EVAL_HARNESS)" --prompt "$(EVAL_PROMPT)"
endif
	"$(UV)" run $(UV_PY) --extra dev bobp eval score --workspace "$(EVAL_DIR)"
	"$(UV)" run $(UV_PY) --extra dev bobp eval report --dir "$(EVAL_REPORT_DIR)" --json-out "$(EVAL_JSON_OUT)"
else
	"$(UV)" run $(UV_PY) --extra dev bobp eval $(ARGS)
endif

system-install: deps ## Install bobp as a uv-managed global tool (editable mode)
	"$(UV)" tool install $(UV_PY) --editable . --force

test: install ## Run the test suite
	"$(UV)" run $(UV_PY) --extra dev pytest --basetemp=build/pytest tests/ -q

test-q: install ## Run a focused test selection (pass ARGS=... to pytest)
	"$(UV)" run $(UV_PY) --extra dev pytest --basetemp=build/pytest tests/ -q $(ARGS)

lint: lint-mermaid ## Run all lint checks (needs MERMAID_NODE and MERMAID_NPM; see top of file)

lint-mermaid: $(MERMAID_STAMP) ## Dev-only: syntax-check every ```mermaid fence in agents/*.diagram.md (needs MERMAID_NODE, MERMAID_NPM)
	$(NEED_NODE)
	"$(MERMAID_NODE)" $(MERMAID_DIR)/validate.mjs $(MERMAID_DIAGRAMS)

build: install ## Build the sdist and wheel into dist/
	$(PY) -m build

clean: ## Reset the dev environment: remove build/, dist/, *.egg-info, and the .venv (run `install` to rebuild it)
	$(call RM_RF,dist build *.egg-info .venv)

distclean: clean ## Alias of clean (kept so existing docs and habits keep working)

.PHONY: test-windows-clean
test-windows-clean: deps ## Check Windows cleanup in retained disposable build fixtures (no root clean)
	$(PY) tools/check_windows_clean.py

# Reads the "## " comments off the targets for the active OS with stdlib Python (no grep/awk).
# Uses fixed system python3 on POSIX (when present) so `make help` works before `deps` installs uv.
help: ## Show available make targets
	@$(HELP_RUN) -c "import re,sys; w=sys.argv[1]=='1'; st=[]; d={}; [st.append(w if s.startswith('ifeq') and 'Windows_NT' in s else None) if s.startswith(('ifeq ','ifeq(','ifneq ','ifneq(','ifdef ','ifndef ')) else (st.__setitem__(-1, not st[-1]) if s=='else' and st and st[-1] is not None else (st.pop() if s=='endif' and st else (d.setdefault(m.group(1), m.group(2)) if all(x is not False for x in st) and (m:=re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', l)) else None))) for f in sys.argv[2:] for l in open(f, encoding='utf-8') for s in [l.strip()]]; [print('  \033[36m' + k.ljust(15) + '\033[0m ' + v) for k, v in d.items()]" $(HELP_IS_WIN) $(MAKEFILE_LIST)

# ── Publish to the pi-patch Forgejo registry (forge.pi-patch.lan) ──────────────
# POSIX-only (runs a .sh script): Linux/macOS/CI. Stub on Windows.
# Credentials: make -C $(PI_PATCH)/cluster forgejo-token
.PHONY: deploy-forgejo
ifeq ($(OS),Windows_NT)
deploy-forgejo: ## (Linux/CI only) Build and publish the bobp wheel/sdist to pi-patch Forgejo PyPI
	$(error deploy-forgejo is POSIX-only (Linux/macOS/CI); it runs forgejo-publish.sh)
else
PI_PATCH        ?= $(HOME)/Projects/pi-patch
FORGEJO_PUBLISH := $(PI_PATCH)/cluster/scripts/forgejo-publish.sh
FORGEJO_VERSION ?= $(shell "$(GIT)" describe --tags --always --dirty)

deploy-forgejo: build ## Build and publish the bobp wheel/sdist to pi-patch Forgejo PyPI
	$(FORGEJO_PUBLISH) pypi dist
endif

# ── Security scans (owned by Switch; run before release) ───────────────────────
# Each scan exits non-zero on findings. Secrets findings (gitleaks) are a hard
# block with no ignore file; the Python dependency gate honors only
# user-accepted, expiring risks (tools/audit_gate.py). Needs gitleaks, uv, and
# uvx; tools/audit_gate.py resolves uvx from absolute non-cwd PATH entries
# (honoring PATHEXT on Windows for uvx.exe) and accepts an explicit --uvx
# absolute path override. pip-audit runs through uvx. Mermaid's tools have no
# lockfile, so they cannot be audited reproducibly (documented gap in docs/SDLC.md).
NEED_GITLEAKS = $(PYX) -c "import os,sys; p=sys.argv[1]; sys.exit(0 if os.path.isfile(p) and os.access(p, os.X_OK) else 'gitleaks not found at ' + p + ': set GITLEAKS=<full path> (https://github.com/gitleaks/gitleaks)')" "$(GITLEAKS)"

security-scan: security-scan-secrets security-scan-python ## Scan for leaked secrets and vulnerable dependencies

install-hooks: deps ## Enable the repo's git hooks (gitleaks pre-commit) via core.hooksPath
	@$(NEED_GITLEAKS)
	"$(GIT)" config core.hooksPath .githooks
	@$(PYX) -c "print('git hooks enabled: .githooks/pre-commit (gitleaks)')"

security-scan-secrets: deps ## Scan current branch (HEAD) and uncommitted changes for secrets (gitleaks, git-aware)
	@$(NEED_GITLEAKS)
	"$(GITLEAKS)" git --log-opts=HEAD --redact --no-banner --ignore-gitleaks-allow .
	"$(GITLEAKS)" git --pre-commit --redact --no-banner --ignore-gitleaks-allow .
	"$(GITLEAKS)" git --pre-commit --staged --redact --no-banner --ignore-gitleaks-allow .

security-scan-python: install ## Audit Python dependencies (pip-audit incl. dev extra; user-accepted, expiring advisories are noted, not blocking)
	@$(call MKDIR_P,build)
	"$(UV)" export --extra dev --no-hashes --no-emit-project -o build/requirements-audit.txt
	$(PY) tools/audit_gate.py --ecosystem python --requirements build/requirements-audit.txt --accepted agents/switch/accepted-risks.json $(if $(wildcard $(UVX)),--uvx "$(UVX)")

# ── Publish to public PyPI via GitHub trusted publishing ───────────────────────
# Creating a GitHub Release triggers .github/workflows/release.yml, which builds
# and publishes to PyPI (OIDC; no token). Needs `gh` authenticated with
# permission to create releases. Version comes from bobp/__init__.py.
# POSIX-only (test, ||, $(...) in recipes): Linux/macOS/CI. Stub on Windows.
.PHONY: release
ifeq ($(OS),Windows_NT)
release: ## (Linux/CI only) Tag v<version> (if missing), push, and create the GitHub Release that publishes to PyPI
	$(error release is POSIX-only (Linux/macOS/CI); run it there)
else
# Lazy (=) so only `release` pays for starting Python.
VERSION = $(shell $(PYX) -c "import runpy; print(runpy.run_path('bobp/__init__.py')['__version__'])")

release: test ## Tag v<version> (if missing), push, and create the GitHub Release that publishes to PyPI
	@test -n "$(VERSION)" || { echo "cannot read version"; exit 1; }
	@test "$$("$(GIT)" rev-parse --abbrev-ref HEAD)" = main || { echo "release must run from main"; exit 1; }
	@"$(GIT)" diff --quiet HEAD -- pyproject.toml bobp uv.lock || { echo "uncommitted changes in package files"; exit 1; }
	@"$(GIT)" fetch -q origin main && test "$$("$(GIT)" rev-parse HEAD)" = "$$("$(GIT)" rev-parse origin/main)" || { echo "HEAD must match origin/main (push first)"; exit 1; }
	@"$(GIT)" rev-parse -q --verify refs/tags/v$(VERSION) >/dev/null || "$(GIT)" tag -a v$(VERSION) -m "bobp $(VERSION)"
	"$(GIT)" push origin v$(VERSION)
	@"$(GH)" release view v$(VERSION) >/dev/null 2>&1 && { echo "release v$(VERSION) already exists"; exit 1; } || true
	"$(GH)" release create v$(VERSION) --generate-notes --title "bobp $(VERSION)"
endif
