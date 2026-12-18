#!/usr/bin/env node
/**
 * Render a single Mermaid diagram to a standalone SVG using mermaid-cli
 * (real Chrome via Puppeteer — not the jsdom shim used by mermaid_validate's
 * syntax checker, which doesn't do real text layout and can't be trusted for
 * actual visual output).
 *
 * Usage: node render.mjs INPUT.mmd OUTPUT.svg
 * Exit code: 0 on success, 1 on failure (missing deps, no usable Chrome
 * found, or mermaid-cli itself failing) — always with a clear stderr reason,
 * since the caller (chat_report.py) treats failure as "fall back to the
 * live mermaid fence," not a hard error.
 *
 * Chrome discovery: mermaid-cli's own bundled Puppeteer Chrome has been
 * observed to fail to launch on ARM64 (exec format error from
 * chrome-headless-shell) — this looks for a system-installed Chrome/Chromium
 * first and only falls back to Puppeteer's bundled browser if none is found.
 * Honors PUPPETEER_EXECUTABLE_PATH if the caller has already set it.
 */
import { execFile } from "node:child_process";
import {
  accessSync,
  constants,
  existsSync,
  realpathSync,
  statSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import os from "node:os";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const CANDIDATE_BROWSERS = [
  "google-chrome-stable",
  "google-chrome",
  "chromium-browser",
  "chromium",
  "chrome",
];

// Fixed install locations that are not on PATH, used only on Windows.
function windowsBrowserPaths() {
  const bases = [process.env["ProgramFiles"], process.env["ProgramFiles(x86)"], process.env["LOCALAPPDATA"]];
  const rels = [
    ["Google", "Chrome", "Application", "chrome.exe"],
    ["Microsoft", "Edge", "Application", "msedge.exe"],
  ];
  return bases.filter(Boolean).flatMap((base) => rels.map((rel) => path.join(base, ...rel)));
}

function isFile(candidate) {
  try {
    return statSync(candidate).isFile();
  } catch {
    return false;
  }
}

function isExecutable(candidate) {
  if (!isFile(candidate)) return false;
  if (process.platform === "win32") return true;
  try {
    accessSync(candidate, constants.X_OK);
    return true;
  } catch {
    return false;
  }
}

// Look `name` up on PATH ourselves: `which` does not exist on Windows.
// Skip relative and CWD entries (SEC-019) and require X_OK on POSIX.
function onPath(name) {
  const isWin = process.platform === "win32";
  const exts = isWin
    ? ["", ...(process.env.PATHEXT || ".EXE").split(";").filter(Boolean)]
    : [""];
  let resolvedCwd;
  try {
    resolvedCwd = realpathSync(process.cwd());
  } catch {
    resolvedCwd = path.resolve(process.cwd());
  }
  for (const rawDir of (process.env.PATH || "").split(path.delimiter)) {
    const dir = isWin ? rawDir.trim().replace(/^"+|"+$/g, "") : rawDir;
    if (!dir || dir === "." || !path.isAbsolute(dir)) continue;
    let resolvedDir;
    try {
      resolvedDir = realpathSync(dir);
    } catch {
      continue;
    }
    if (resolvedDir === resolvedCwd) continue;
    for (const ext of exts) {
      const candidate = path.join(dir, name + ext);
      if (!isExecutable(candidate)) continue;
      let resolvedCand;
      try {
        resolvedCand = realpathSync(candidate);
      } catch {
        continue;
      }
      if (path.dirname(resolvedCand) === resolvedCwd) continue;
      return candidate;
    }
  }
  return null;
}

function findSystemChrome() {
  if (process.env.PUPPETEER_EXECUTABLE_PATH) {
    return process.env.PUPPETEER_EXECUTABLE_PATH;
  }
  for (const name of CANDIDATE_BROWSERS) {
    const found = onPath(name);
    if (found) return found;
  }
  return process.platform === "win32" ? windowsBrowserPaths().find(isFile) ?? null : null;
}

// mermaid-cli's JS entry point, run with the current node: the .bin/mmdc shim
// is a shell script on Windows (spawn fails with ENOENT) and a .cmd needs a shell.
function findMmdc() {
  const local = path.join(__dirname, "node_modules", "@mermaid-js", "mermaid-cli", "src", "cli.js");
  if (existsSync(local)) return local;
  return null;
}

export { findSystemChrome, isExecutable, isFile, onPath };

function isMainModule() {
  if (!process.argv[1]) return false;
  try {
    return realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url));
  } catch {
    return path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
  }
}

function main() {
  const [, , input, output] = process.argv;
  if (!input || !output) {
    console.error("Usage: node render.mjs INPUT.mmd OUTPUT.svg");
    process.exit(2);
  }

  const mmdc = findMmdc();
  if (!mmdc) {
    console.error(
      `mermaid-cli not installed — run 'npm install' in ${__dirname} first.`
    );
    process.exit(1);
  }

  const args = ["-i", input, "-o", output, "-q"];

  const chromePath = findSystemChrome();
  let puppeteerConfigPath = null;
  if (chromePath) {
    puppeteerConfigPath = path.join(os.tmpdir(), `mmdc-puppeteer-${process.pid}.json`);
    writeFileSync(
      puppeteerConfigPath,
      JSON.stringify({ executablePath: chromePath, args: ["--no-sandbox", "--disable-dev-shm-usage"] })
    );
    args.push("-p", puppeteerConfigPath);
  } else {
    console.error(
      "No system Chrome/Chromium found (checked: " + CANDIDATE_BROWSERS.join(", ") +
      ", and PUPPETEER_EXECUTABLE_PATH; on Windows also the usual Chrome/Edge folders) — falling back to mermaid-cli's bundled " +
      "browser, which has been unreliable on some platforms (e.g. ARM64)."
    );
  }

  execFile(process.execPath, [mmdc, ...args], (err, stdout, stderr) => {
    if (puppeteerConfigPath) {
      try { unlinkSync(puppeteerConfigPath); } catch {}
    }
    if (err) {
      console.error(`mermaid-cli render failed: ${err.message}`);
      if (stderr) console.error(stderr);
      process.exit(1);
    }
    console.log(`Wrote ${output}`);
  });
}

if (isMainModule()) {
  main();
}
