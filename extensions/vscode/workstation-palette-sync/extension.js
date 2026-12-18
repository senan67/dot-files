const vscode = require("vscode");
const fs = require("fs");
const path = require("path");
const os = require("os");

function activate(context) {
  const file = path.join(
    os.homedir(),
    ".local/state/workstation/current-theme"
  );

  async function sync() {
    try {
      const name = fs.readFileSync(file, "utf8").trim();
      const theme = "Workstation: " + name;
      if (
        !require("./package.json").contributes.themes.some(
          (t) => t.label === theme
        )
      )
        return;
      const config = vscode.workspace.getConfiguration("workbench");

      if (config.get("colorTheme") !== theme) {
        await config.update(
          "colorTheme",
          theme,
          vscode.ConfigurationTarget.Global
        );
      }
    } catch (error) {
      console.error("Workstation theme:", error);
    }
  }

  sync();

  const dir = path.dirname(file);
  fs.mkdirSync(dir, { recursive: true });
  const watcher = fs.watch(dir, { persistent: false }, (_, changed) => {
    if (!changed || changed === path.basename(file)) sync();
  });
  watcher.on("error", (err) => console.error("Workstation watcher", err));
  context.subscriptions.push({ dispose: () => watcher.close() });
}

exports.activate = activate;
