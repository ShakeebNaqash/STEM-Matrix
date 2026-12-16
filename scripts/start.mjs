import { spawn, spawnSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:net";
import os from "node:os";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const solverBackendDir = path.join(root, "stemmatrix-unix", "backend");
const referenceBackendCandidates = [
  path.join(root, "stemmatrix-backend"),
  path.resolve(root, "..", "stemmatrix-backend"),
];
const referenceBackendDir =
  referenceBackendCandidates.find((dir) => existsSync(path.join(dir, "app", "api", "main.py"))) ??
  referenceBackendCandidates[0];
const frontendDir = path.join(root, "frontend");
const demoEnvPath = path.join(root, "scripts", "demo.env");
const DEFAULT_ROUTES_SOLVER = "health,chat,books,sources,practice,grade";
const DEFAULT_ROUTES_REFERENCE = "*";

// Set after parseArgs() so --setup and the other helpers use the selected backend.
let backendDir = solverBackendDir;

const colorEnabled = Boolean(process.stdout.isTTY) && !process.env.NO_COLOR;

const options = {
  setup: false,
  rebuild: false,
  mockUi: false,
  testModel: false,
  withOllama: false,
  open: false,
  help: false,
  backend: "solver",
  chunks: null,
  backendPort: 8000,
  frontendPort: 3000,
};

const children = [];
let stopping = false;

function paint(code, text) {
  return colorEnabled ? `\u001b[${code}m${text}\u001b[0m` : text;
}

function fail(message) {
  console.error(message);
  process.exit(1);
}

function readPort(value, flag) {
  const port = Number(value);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    fail(`${flag} needs a port from 1 to 65535.`);
  }
  return port;
}

function readBackend(value, flag) {
  if (value === "solver" || value === "reference") return value;
  fail(`${flag} needs "solver" or "reference".`);
}

function readPath(value, flag) {
  if (!value) fail(`${flag} needs a file path.`);
  return path.resolve(root, value);
}

function chunksPath() {
  return options.chunks ?? path.join(root, "corpus", "processed", "chunks.jsonl");
}

function parseArgs(argv) {
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index] ?? "";
    const [flag, inline] = arg.split("=", 2);
    const value = inline ?? argv[index + 1];
    switch (flag) {
      case "--setup":
        options.setup = true;
        break;
      case "--rebuild":
        options.rebuild = true;
        break;
      case "--mock-ui":
        options.mockUi = true;
        break;
      case "--test-model":
        options.testModel = true;
        break;
      case "--with-ollama":
        options.withOllama = true;
        break;
      case "--backend":
        options.backend = readBackend(value, flag);
        if (!inline) index += 1;
        break;
      case "--full":
        options.backend = "reference";
        break;
      case "--chunks":
        options.chunks = readPath(value, flag);
        if (!inline) index += 1;
        break;
      case "--open":
        options.open = true;
        break;
      case "--help":
      case "-h":
        options.help = true;
        break;
      case "--backend-port":
        options.backendPort = readPort(value, flag);
        if (!inline) index += 1;
        break;
      case "--frontend-port":
        options.frontendPort = readPort(value, flag);
        if (!inline) index += 1;
        break;
      default:
        fail(`Unknown option ${arg}. Run: node scripts/start.mjs --help`);
    }
  }
}

function printHelp() {
  console.log(`StemMatrix demo

Usage
  node scripts/start.mjs [--setup] [--rebuild] [--mock-ui] [--test-model]
                         [--backend solver|reference] [--full]
                         [--chunks PATH] [--with-ollama] [--open]
                         [--backend-port 8000] [--frontend-port 3000]

  --setup         Create the selected backend virtualenv, install its
                  requirements, install frontend packages, and build the
                  frontend. This is the only step that uses the network.
  --rebuild       Build the frontend again before starting.
  --mock-ui       Start only the scripted frontend. No backend.
  --test-model    Start the backend with STEMMATRIX_MODEL=mock.
                  The status pill says Test model.
  --backend       solver (default) uses stemmatrix-unix/backend. Live routes
                  are health, chat, books, sources, practice, and grade.
                  Flashcards and feedback stay on the scripted preview.
                  reference uses stemmatrix-backend and all API routes.
  --full          Same as --backend reference.
  --chunks PATH   Corpus JSONL for the reference backend. Defaults to
                  corpus/processed/chunks.jsonl.
  --with-ollama   Requires --full or --backend reference, the ollama command
                  on PATH, a .gguf file in stemmatrix-unix/backend/model/ or
                  stemmatrix-unix/backend/models/, and the repo-root Modelfile.
                  The reference backend is not in this repo. The script copies
                  that Modelfile, rewrites FROM to the GGUF path, and keeps the
                  ChatML template, the <|im_end|> stop, and the sampling
                  parameters. It registers the model as stemmatrix and sets
                  STEMMATRIX_MODEL=ollama. It exits if any requirement is missing.
  --open          Open the app in a browser once it answers.
  --help          Show this message.
`);
}

function nodeMajor() {
  const major = Number(process.versions.node.split(".")[0]);
  return Number.isFinite(major) ? major : 0;
}

function venvPython() {
  return process.platform === "win32"
    ? path.join(backendDir, ".venv", "Scripts", "python.exe")
    : path.join(backendDir, ".venv", "bin", "python");
}

function commandOnPath(command) {
  const result = spawnSync(command, ["--version"], { encoding: "utf8", stdio: "ignore" });
  return result.status === 0;
}

function pythonLauncher() {
  const candidates = process.platform === "win32"
    ? [["py", "-3.12"], ["py", "-3.11"], ["py", "-3"], ["python"], ["python3"]]
    : [["python3.12"], ["python3.11"], ["python3"], ["python"]];
  for (const candidate of candidates) {
    const command = candidate[0];
    const prefix = candidate.slice(1);
    if (!command) continue;
    const result = spawnSync(command, [...prefix, "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"], {
      encoding: "utf8",
    });
    if (result.status !== 0) continue;
    const [majorText, minorText] = (result.stdout ?? "").trim().split(".");
    const major = Number(majorText);
    const minor = Number(minorText);
    if (major > 3 || (major === 3 && minor >= 10)) return { command, prefix };
  }
  return null;
}

function run(command, args, cwd) {
  const result = spawnSync(command, args, {
    cwd,
    stdio: "inherit",
    shell: process.platform === "win32" && command.endsWith(".cmd"),
  });
  if (result.error) fail(`Could not run ${command}: ${result.error.message}`);
  if (result.status !== 0) process.exit(result.status ?? 1);
}

function npmCommand() {
  return process.platform === "win32" ? "npm.cmd" : "npm";
}

function setup() {
  if (!existsSync(venvPython())) {
    const python = pythonLauncher();
    if (!python) {
      fail("Python 3.10 or newer is required to create the backend virtual environment. Install it from https://www.python.org/downloads/ and run this again.");
    }
    console.log(`Creating the backend virtual environment in ${path.relative(root, backendDir)}.`);
    run(python.command, [...python.prefix, "-m", "venv", path.join(backendDir, ".venv")], backendDir);
  }
  console.log(`Installing backend requirements for ${path.relative(root, backendDir)}.`);
  run(venvPython(), ["-m", "pip", "install", "-r", "requirements.txt"], backendDir);
  console.log("Installing frontend packages.");
  run(npmCommand(), ["ci"], frontendDir);
  console.log("Building the frontend.");
  run(npmCommand(), ["run", "build"], frontendDir);
}

function missingPrerequisites() {
  const missing = [];
  if (nodeMajor() < 20) {
    missing.push(`Node.js ${process.versions.node} is installed. StemMatrix needs Node.js 20 or newer: https://nodejs.org`);
  }
  if (!options.mockUi && !existsSync(venvPython())) {
    missing.push(
      `The backend virtual environment is missing in ${path.relative(root, backendDir)}. Run: node scripts/start.mjs --setup`,
    );
  }
  if (!existsSync(path.join(frontendDir, "node_modules"))) {
    missing.push("frontend/node_modules is missing. Run: node scripts/start.mjs --setup");
  }
  if (!existsSync(path.join(frontendDir, ".next"))) {
    missing.push("The frontend build is missing. Run: node scripts/start.mjs --setup");
  }
  return missing;
}

function portFree(port) {
  return new Promise((resolve) => {
    const server = createServer();
    server.once("error", () => resolve(false));
    server.once("listening", () => {
      server.close(() => resolve(true));
    });
    server.listen(port, "127.0.0.1");
  });
}

function readRoutes(defaultRoutes) {
  if (!existsSync(demoEnvPath)) return defaultRoutes;
  const lines = readFileSync(demoEnvPath, "utf8").split(/\r?\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const separator = trimmed.indexOf("=");
    if (separator === -1) continue;
    const key = trimmed.slice(0, separator).trim();
    if (key === "BACKEND_LIVE_ROUTES") return trimmed.slice(separator + 1).trim() || defaultRoutes;
  }
  return defaultRoutes;
}

function pipe(stream, write) {
  let pending = "";
  stream.setEncoding("utf8");
  stream.on("data", (chunk) => {
    pending += chunk;
    const lines = pending.split(/\r?\n/);
    pending = lines.pop() ?? "";
    for (const line of lines) write(line);
  });
}

function prefix(name, code) {
  const label = paint(code, `[${name}]`);
  return (line) => {
    console.log(`${label} ${line}`);
  };
}

function track(child, name) {
  children.push(child);
  child.on("exit", (code, signal) => {
    if (stopping) return;
    const detail = signal ? `signal ${signal}` : `code ${code ?? 0}`;
    console.error(paint("31", `[${name}] exited (${detail}). Stopping the other processes.`));
    void shutdown(code && code !== 0 ? code : 1);
  });
}

function startProcess(name, code, command, args, cwd, env) {
  const child = spawn(command, args, {
    cwd,
    env: { ...process.env, ...env },
    stdio: ["ignore", "pipe", "pipe"],
  });
  if (child.stdout) pipe(child.stdout, prefix(name, code));
  if (child.stderr) pipe(child.stderr, prefix(name, code));
  track(child, name);
  return child;
}

async function waitFor(url, label, limitMs) {
  const started = Date.now();
  let lastError = "no response";
  while (Date.now() - started < limitMs) {
    if (stopping) return;
    try {
      const response = await fetch(url);
      if (response.ok) return;
      lastError = `HTTP ${response.status}`;
    } catch (error) {
      lastError = error instanceof Error ? error.message : "connection failed";
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
  }
  console.error(`${label} did not answer at ${url} within ${Math.round(limitMs / 1000)}s (${lastError}).`);
  await shutdown(1);
}

function openBrowser(url) {
  if (process.platform === "darwin") {
    spawn("open", [url], { stdio: "ignore", detached: true }).unref();
    return;
  }
  if (process.platform === "win32") {
    spawn("cmd", ["/c", "start", "", url], { stdio: "ignore", detached: true }).unref();
    return;
  }
  spawn("xdg-open", [url], { stdio: "ignore", detached: true }).unref();
}

async function ollamaAlreadyUp() {
  try {
    const response = await fetch("http://127.0.0.1:11434/api/tags");
    return response.ok;
  } catch {
    return false;
  }
}

const OLLAMA_MODEL = process.env.OLLAMA_MODEL || "stemmatrix";
const modelDirs = [
  path.join(root, "stemmatrix-unix", "backend", "model"),
  path.join(root, "stemmatrix-unix", "backend", "models"),
];

function findGguf() {
  for (const dir of modelDirs) {
    if (!existsSync(dir)) continue;
    for (const name of readdirSync(dir)) {
      if (name.toLowerCase().endsWith(".gguf")) return path.join(dir, name);
    }
  }
  return null;
}

async function installedOllamaModels() {
  try {
    const response = await fetch("http://127.0.0.1:11434/api/tags");
    if (!response.ok) return [];
    const body = await response.json();
    return (body.models ?? []).map((model) => model.name ?? "");
  } catch {
    return [];
  }
}

function ollamaModelfile(gguf) {
  const source = path.join(root, "Modelfile");
  if (!existsSync(source)) {
    fail("--with-ollama requires the repo-root Modelfile, and that file is missing.");
  }
  const fromPath = gguf.includes(" ") ? `"${gguf}"` : gguf;
  let replaced = false;
  const lines = readFileSync(source, "utf8").split(/\r?\n/).map((line) => {
    if (!replaced && /^\s*FROM\s+/i.test(line)) {
      replaced = true;
      return `FROM ${fromPath}`;
    }
    return line;
  });
  if (!replaced) {
    fail("The repo-root Modelfile has no FROM line, so Ollama cannot load the GGUF.");
  }
  let body = lines.join("\n");
  if (!body.endsWith("\n")) body += "\n";
  if (!/^\s*PARAMETER\s+top_p\s+/im.test(body)) {
    body += "PARAMETER top_p 0.9\n";
  }
  return body;
}

async function ensureOllamaModel() {
  if (!options.withOllama || options.backend !== "reference") return;
  if (!commandOnPath("ollama")) {
    fail("--with-ollama requires the ollama command on PATH.");
  }
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (await ollamaAlreadyUp()) break;
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  if (!(await ollamaAlreadyUp())) {
    fail("Ollama did not answer on port 11434. --with-ollama requires a running Ollama server.");
  }
  const models = await installedOllamaModels();
  if (models.some((name) => name === OLLAMA_MODEL || name === `${OLLAMA_MODEL}:latest`)) return;
  const gguf = findGguf();
  if (!gguf) {
    fail(
      `No GGUF found for Ollama model "${OLLAMA_MODEL}". --with-ollama requires a .gguf file in stemmatrix-unix/backend/model/ or stemmatrix-unix/backend/models/. The weights are not in this repo.`,
    );
  }
  const modelfile = path.join(os.tmpdir(), "stemmatrix-Modelfile");
  writeFileSync(modelfile, ollamaModelfile(gguf));
  console.log(`Registering ${path.basename(gguf)} with Ollama as "${OLLAMA_MODEL}" using the repo-root Modelfile...`);
  const result = spawnSync("ollama", ["create", OLLAMA_MODEL, "-f", modelfile], { stdio: "inherit" });
  if (result.status !== 0) {
    fail(`Could not register "${OLLAMA_MODEL}" with Ollama. --with-ollama requires a successful ollama create.`);
  }
}

async function maybeStartOllama() {
  if (!options.withOllama) return;
  if (options.backend !== "reference") {
    fail("--with-ollama requires --full or --backend reference. The reference backend is not in this repo, and the solver backend has no Ollama client.");
  }
  if (!commandOnPath("ollama")) {
    fail("--with-ollama requires the ollama command on PATH. Install Ollama, then rerun with --full --with-ollama.");
  }
  if (await ollamaAlreadyUp()) {
    console.log("Ollama is already answering on port 11434.");
    return;
  }
  startProcess("ollama", "33", "ollama", ["serve"], root, {});
}

async function shutdown(code) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) child.kill("SIGTERM");
  }
  await new Promise((resolve) => setTimeout(resolve, 1500));
  for (const child of children) {
    if (child.exitCode === null && child.signalCode === null) child.kill("SIGKILL");
  }
  process.exit(code);
}

async function main() {
  parseArgs(process.argv.slice(2));
  if (options.help) {
    printHelp();
    return;
  }
  backendDir = options.backend === "reference" ? referenceBackendDir : solverBackendDir;
  if (options.backend === "reference" && !options.mockUi && !existsSync(path.join(backendDir, "app", "api", "main.py"))) {
    fail(
      `The reference backend was not found. Place it in ${path.relative(root, referenceBackendCandidates[0])} or ${referenceBackendCandidates[1]}.`,
    );
  }
  if (nodeMajor() < 20 && options.setup) {
    fail(`Node.js ${process.versions.node} is installed. StemMatrix needs Node.js 20 or newer: https://nodejs.org`);
  }
  if (options.setup) setup();
  if (options.rebuild) {
    console.log("Building the frontend.");
    run(npmCommand(), ["run", "build"], frontendDir);
  }

  const missing = missingPrerequisites();
  if (missing.length > 0) {
    for (const line of missing) console.error(line);
    process.exit(1);
  }

  const ports = options.mockUi ? [["frontend", options.frontendPort]] : [["backend", options.backendPort], ["frontend", options.frontendPort]];
  for (const [name, port] of ports) {
    if (!(await portFree(port))) {
      fail(`Port ${port} is already in use (${name}). Stop that process, or pass --${name}-port.`);
    }
  }

  process.on("SIGINT", () => {
    void shutdown(0);
  });
  process.on("SIGTERM", () => {
    void shutdown(0);
  });

  await maybeStartOllama();
  await ensureOllamaModel();

  const defaultRoutes = options.backend === "reference" ? DEFAULT_ROUTES_REFERENCE : DEFAULT_ROUTES_SOLVER;
  const routes = options.mockUi ? "" : readRoutes(defaultRoutes);
  const useOllama = options.withOllama && options.backend === "reference";
  const modelMode = options.testModel ? "mock" : useOllama ? "ollama" : "none";
  const appUrl = `http://127.0.0.1:${options.frontendPort}`;
  const corpusPath = chunksPath();
  const corpusExists = existsSync(corpusPath);

  if (!options.mockUi && options.backend === "reference" && !corpusExists) {
    console.log(`No corpus at ${corpusPath}; the reference backend will use its small seed corpus.`);
  }

  if (!options.mockUi) {
    const backendEnv = { STEMMATRIX_MODEL: modelMode };
    if (modelMode === "ollama") backendEnv.OLLAMA_MODEL = OLLAMA_MODEL;
    if (options.backend === "reference" && corpusExists) {
      backendEnv.STEMMATRIX_CHUNKS = corpusPath;
    }
    startProcess("api", "36", venvPython(), ["-m", "uvicorn", "app.api.main:app", "--host", "127.0.0.1", "--port", String(options.backendPort)], backendDir, backendEnv);
    await waitFor(`http://127.0.0.1:${options.backendPort}/api/health`, "The backend", 60_000);
  }

  const nextBin = path.join(frontendDir, "node_modules", "next", "dist", "bin", "next");
  startProcess("web", "32", process.execPath, [nextBin, "start", "-p", String(options.frontendPort)], frontendDir, {
    BACKEND_URL: options.mockUi ? "" : `http://127.0.0.1:${options.backendPort}`,
    BACKEND_LIVE_ROUTES: routes,
  });
  await waitFor(appUrl, "The frontend", 60_000);

  const routeLine = options.mockUi ? "none (scripted preview)" : routes;
  const modelLine = options.mockUi
    ? "preview"
    : modelMode === "mock"
      ? "mock (the pill says Test model)"
      : modelMode === "ollama"
        ? "ollama (falls back to none if unreachable)"
        : "none";
  const backendLine = options.backend === "reference" ? "reference (all API routes)" : "solver (health, chat, books, sources, practice, grade)";
  console.log("");
  console.log("StemMatrix is ready");
  console.log(`  URL          ${appUrl}`);
  console.log(`  Backend      ${backendLine}`);
  console.log(`  Live routes  ${routeLine}`);
  console.log(`  Model        ${modelLine}`);
  if (options.backend === "reference") {
    console.log(`  Corpus       ${corpusExists ? corpusPath : "seed corpus"}`);
  }
  console.log("");

  if (options.open) openBrowser(appUrl);
}

main().catch((error) => {
  const message = error instanceof Error ? error.message : "The demo failed to start.";
  fail(message);
});
