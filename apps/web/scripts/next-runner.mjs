import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const mode = process.argv[2] ?? "start";
const host = process.env.WEB_HOST || "127.0.0.1";
const port = process.env.WEB_PORT || "3020";
const scriptDir = dirname(fileURLToPath(import.meta.url));
const nextBin = join(scriptDir, "..", "node_modules", "next", "dist", "bin", "next");

const child = spawn(
  process.execPath,
  [nextBin, mode, "--hostname", host, "--port", port],
  {
    stdio: "inherit",
    shell: false,
  }
);

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 0);
});
