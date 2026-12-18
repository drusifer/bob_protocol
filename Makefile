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
#            verified against UV_INSTALLER_SHA256, then run into $(HOME)/.local/bin
#            (no sudo, no shell profile edits, updater disabled). gitleaks is NOT
#            auto-installed (it would need sudo/a distro package); `deps` prints how
#            and carries on, since only security-scan-secrets and install-hooks need it.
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
WINGET_INSTALL = "$(WINGET)" install --exact --id $(1) --version $(2) --source winget --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity
INSTALL_UV       = $(call WINGET_INSTALL,astral-sh.uv,$(UV_VERSION))
INSTALL_GITLEAKS = $(call WINGET_INSTALL,Gitleaks.Gitleaks,$(GITLEAKS_VERSION))
# $(call ENSURE,<path>,<install command>): install only if <path> is missing.
ENSURE   = if not exist "$(1)" $(2)
# $(call REQUIRE,<path>,<message>): fail if <path> is still missing.
REQUIRE  = if not exist "$(1)" (echo $(2)& exit /b 1)
else
$(if $(HOME),,$(error HOME is not set))
SHELL     := /bin/sh
CURL      ?= /usr/bin/curl
UV_DEFAULT := $(HOME)/.local/bin/uv
GIT       ?= /usr/bin/git
GITLEAKS  ?= /usr/local/bin/gitleaks
GH        ?= /usr/bin/gh
UV_DIR = $(patsubst %/uv,%,$(UV))
SHA256_CHECK = if [ -x /usr/bin/sha256sum ]; then /usr/bin/sha256sum -c -; elif [ -x /bin/sha256sum ]; then /bin/sha256sum -c -; elif [ -x /usr/bin/shasum ]; then /usr/bin/shasum -a 256 -c -; else echo "deps: need sha256sum or shasum to verify build/uv-installer.sh" >&2; exit 1; fi
INSTALL_UV       = mkdir -p build && "$(CURL)" --proto '=https' --tlsv1.2 -LsSf -o build/uv-installer.sh https://releases.astral.sh/github/uv/releases/download/$(UV_VERSION)/uv-installer.sh && printf '%s  %s\n' "$(UV_INSTALLER_SHA256)" build/uv-installer.sh | ( $(SHA256_CHECK) ) && /usr/bin/env UV_INSTALL_DIR="$(UV_DIR)" UV_NO_MODIFY_PATH=1 UV_DISABLE_UPDATE=1 /bin/sh build/uv-installer.sh
INSTALL_GITLEAKS = echo "deps: gitleaks not found at $(GITLEAKS); install it (https://github.com/gitleaks/gitleaks) or set GITLEAKS=<full path>. Needed only by security-scan-secrets and install-hooks." >&2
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

# Python is only ever run through uv, pinned to 3.15 and the lockfile, and only
# ever a uv-managed interpreter (--managed-python): uv never picks a python.exe
# from PATH or the registry, and downloads 3.15 itself on a fresh machine.
#   PY  : bobp's own environment (dev extra); use for project scripts.
#   PYX : stdlib-only one-liners (help, touch, mkdir); no project sync needed.
UV_PY = --python 3.15 --managed-python
PY  = "$(UV)" run $(UV_PY) --locked --extra dev python
PYX = "$(UV)" run $(UV_PY) --no-project python

# Node.js is NOT a bobp build input. It is needed only by the dev-only
# `lint-mermaid` target (mermaid's parser, tools/mermaid_validate). There is no
# default and no PATH lookup: the developer must supply the full paths, e.g.
#   make MERMAID_NODE="C:/Program Files/nodejs/node.exe" MERMAID_NPM="C:/Program Files/nodejs/npm.cmd" lint
# Caveat: npm's own launcher still locates `node` itself; that is npm's behavior,
# outside this Makefile.
MERMAID_NODE ?=
MERMAID_NPM  ?=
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
RM_RF   = $(foreach p,$(wildcard $(1)),if exist "$(call winpath,$(p))\" (rmdir /s /q "$(call winpath,$(p))") else (if exist "$(call winpath,$(p))" del /f /q "$(call winpath,$(p))") & )rem
else
RM_RF   = rm -rf $(1)
endif

MERMAID_DIR := tools/mermaid_validate
MERMAID_STAMP := $(MERMAID_DIR)/node_modules/.install.stamp
# $(wildcard) instead of `find`: pure make, and Windows has its own unrelated find.exe.
MERMAID_DIAGRAMS := $(wildcard agents/*.diagram.md agents/*/*.diagram.md agents/*/*/*.diagram.md)

.PHONY: deps install-hooks security-scan security-scan-secrets security-scan-python security-scan-npm release install install-evals system-install test test-q lint lint-mermaid build clean distclean help

$(MERMAID_STAMP): $(MERMAID_DIR)/package.json
	$(NEED_NODE)
	cd $(MERMAID_DIR) && "$(MERMAID_NPM)" install
	$(call TOUCH,$(MERMAID_STAMP))

deps: ## Install missing build tools (uv; gitleaks on Windows) at their pinned paths; no-op when present
	@$(call ENSURE,$(UV),$(INSTALL_UV))
	@$(call REQUIRE,$(UV),deps: uv is still missing at $(UV) - set UV to the full path of uv)
	@$(call ENSURE,$(GITLEAKS),$(INSTALL_GITLEAKS))

install: deps ## Install bobp and dev dependencies into the uv-managed .venv (uv fetches Python 3.15 if needed)
	"$(UV)" sync $(UV_PY) --locked --extra dev

install-evals: deps ## Show how to install global Promptfoo dependencies for persona evaluations
	"$(UV)" run $(UV_PY) --locked --extra dev bobp persona-eval --setup

system-install: deps ## Install bobp as a uv-managed global tool (editable mode)
	"$(UV)" tool install $(UV_PY) --editable . --force

test: install ## Run the test suite with locked dependencies
	"$(UV)" run $(UV_PY) --locked --extra dev pytest --basetemp=build/pytest tests/ -q

test-q: install ## Run a focused test selection (pass ARGS=... to pytest)
	"$(UV)" run $(UV_PY) --locked --extra dev pytest --basetemp=build/pytest tests/ -q $(ARGS)

lint: lint-mermaid ## Run all lint checks (needs MERMAID_NODE and MERMAID_NPM; see top of file)

lint-mermaid: $(MERMAID_STAMP) ## Dev-only: syntax-check every ```mermaid fence in agents/*.diagram.md (needs MERMAID_NODE, MERMAID_NPM)
	$(NEED_NODE)
	"$(MERMAID_NODE)" $(MERMAID_DIR)/validate.mjs $(MERMAID_DIAGRAMS)

build: install ## Build the sdist and wheel into dist/
	$(PY) -m build

clean: ## Reset the dev environment: remove build/, dist/, *.egg-info, and the .venv (run `install` to rebuild it)
	$(call RM_RF,dist build *.egg-info .venv)

distclean: clean ## Alias of clean (kept so existing docs and habits keep working)

# Reads the "## " comments off the targets with stdlib Python (no grep/awk).
help: ## Show available make targets
	@$(PYX) -c "import re,sys; d={}; [d.setdefault(m.group(1), m.group(2)) for f in sys.argv[1:] for l in open(f, encoding='utf-8') for m in [re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', l)] if m]; [print('  \033[36m' + k.ljust(15) + '\033[0m ' + v) for k, v in d.items()]" $(MAKEFILE_LIST)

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
# block with no ignore file; npm and Python dependency gates honor only
# user-accepted, expiring risks (tools/audit_gate.py). Needs gitleaks, uv, uvx,
# and npm; tools/audit_gate.py resolves npm and uvx from absolute non-cwd PATH
# entries (honoring PATHEXT on Windows for npm.cmd/uvx.exe) and accepts explicit
# --npm/--uvx absolute path overrides. pip-audit runs through uvx. Mermaid's
# tools have no lockfile, so they cannot be audited reproducibly (documented gap
# in docs/SDLC.md).
NEED_GITLEAKS = $(PYX) -c "import os,sys; sys.exit(0 if os.path.exists(sys.argv[1]) else 'gitleaks not found at ' + sys.argv[1] + ': set GITLEAKS=<full path> (https://github.com/gitleaks/gitleaks)')" "$(GITLEAKS)"

security-scan: security-scan-secrets security-scan-python security-scan-npm ## Scan for leaked secrets and vulnerable dependencies

install-hooks: deps ## Enable the repo's git hooks (gitleaks pre-commit) via core.hooksPath
	@$(NEED_GITLEAKS)
	"$(GIT)" config core.hooksPath .githooks
	@$(PYX) -c "print('git hooks enabled: .githooks/pre-commit (gitleaks)')"

security-scan-secrets: deps ## Scan git history for committed secrets (gitleaks, git-aware)
	@$(NEED_GITLEAKS)
	"$(GITLEAKS)" detect --source . --no-banner

security-scan-python: install ## Audit locked Python dependencies (pip-audit; user-accepted, expiring advisories are noted, not blocking)
	@$(call MKDIR_P,build)
	"$(UV)" export --locked --extra dev --no-hashes --no-emit-project -o build/requirements-audit.txt
	$(PY) tools/audit_gate.py --ecosystem python --requirements build/requirements-audit.txt --accepted agents/switch/accepted-risks.json

security-scan-npm: deps ## Audit the packaged persona-eval npm lockfile (high and above; user-accepted advisories are noted, not blocking)
	$(PY) tools/audit_gate.py --ecosystem npm --prefix bobp/tools/persona_eval_assets --accepted agents/switch/accepted-risks.json --level high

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
