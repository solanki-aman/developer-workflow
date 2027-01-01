// Compatibility entry point. Never silently substitute a generic slide.
const {spawnSync} = require("node:child_process");
const path = require("node:path");
const result = spawnSync("python3", ["-I", path.join(__dirname,"media.py"), "build",
  ...process.argv.slice(2)], {stdio:"inherit"});
if (result.error) console.error(result.error.message);
process.exitCode = result.status ?? 1;
