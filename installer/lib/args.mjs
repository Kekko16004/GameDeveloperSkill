// Command line: what is allowed, the usage text, and when a run may write without asking. Pure functions: nothing here reads or writes files.
const VALUE = ["hosts", "only", "skip", "skipmodules", "skip-sources", "skipsources", "lang"];
const SWITCH = ["yes", "quiet", "all", "dev", "reuse", "dry-run", "json", "verbose", "no-color", "no-pull", "noself", "no-header", "fix", "help", "version"];
const SHORT = { h: "help", "?": "help", y: "yes" };
export const COMMANDS = ["install", "update", "doctor", "uninstall", "version", "help"];

// { flags, cmd, error }: error names the first thing that is not understood, and then nothing else may run
export function parse(argv) {
  const flags = {}, positional = [];
  let error = null;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("-")) { positional.push(a); continue; }
    const body = a.replace(/^-+/, "");
    const eq = body.indexOf("=");
    const name = (eq < 0 ? body : body.slice(0, eq)).toLowerCase();
    const key = SHORT[name] || name;
    if (VALUE.includes(key)) {
      const v = eq >= 0 ? body.slice(eq + 1) : argv[i + 1] && !argv[i + 1].startsWith("-") ? argv[++i] : "";
      if (v) flags[key] = v; else error ||= { kind: "value", arg: a };
    } else if (SWITCH.includes(key) && eq < 0) flags[key] = true;
    else error ||= { kind: "option", arg: a };
  }
  // PowerShell-style aliases kept from the old installers (install.bat -Quiet / -All / -Hosts / -SkipModules)
  if (flags.quiet || flags.all) flags.yes = true;
  if (flags.skipmodules) flags.skip = flags.skipmodules;
  if (flags.skipsources) flags["skip-sources"] = flags.skipsources;
  if (flags.noself) flags["no-pull"] = true;
  const cmd = (positional[0] || "install").toLowerCase();
  if (!COMMANDS.includes(cmd)) error ||= { kind: "command", arg: positional[0] };
  else if (positional.length > 1) error ||= { kind: "command", arg: positional[1] };
  return { flags, cmd: flags.help ? "help" : flags.version ? "version" : cmd, error };
}

// A command that writes needs somebody to answer, or an explicit --yes. canAsk: a real terminal and no --json.
export function needsYes(cmd, flags, canAsk) {
  const writes = cmd === "install" || cmd === "update" || cmd === "uninstall" || (cmd === "doctor" && Boolean(flags.fix));
  return writes && !flags.yes && !canAsk;
}

const TEXT = {
  it: {
    option: (a) => `opzione sconosciuta: ${a}`, value: (a) => `${a} vuole un valore`, command: (a) => `comando sconosciuto: ${a}`,
    nothing: "Non ho toccato nulla. L'uso: --help",
    yes: (cmd) => `qui non c'è un terminale a cui chiedere: per eseguire davvero «${cmd}» aggiungi --yes (--dry-run mostra che cosa farebbe)`,
    usage: `uso: node installer/install.mjs [comando] [opzioni]

  install              installa la skill, i collegamenti e i moduli scelti (predefinito)
  update               scarica le novità e reinstalla con le scelte salvate
  doctor [--fix]       controlla; con --fix ripara
  uninstall            toglie ciò che questo installer ha creato
  version              la versione

  --dry-run            mostra che cosa farebbe, non scrive niente
  --yes                nessuna domanda; serve quando non c'è un terminale
  --hosts a,b          per quali programmi (claude, codex, ...)
  --only a,b           solo questi moduli          --skip a,b   tutti tranne questi
  --reuse              le scelte dell'ultima volta --dev        collega i sorgenti invece di copiarli
  --no-pull            update senza scaricare      --lang it|en
  --json  --verbose  --no-color  --help`,
  },
  en: {
    option: (a) => `unknown option: ${a}`, value: (a) => `${a} needs a value`, command: (a) => `unknown command: ${a}`,
    nothing: "Nothing was touched. Usage: --help",
    yes: (cmd) => `no terminal to ask on: add --yes to really run "${cmd}" (--dry-run shows what it would do)`,
    usage: `usage: node installer/install.mjs [command] [options]

  install              install the skill, the links and the chosen modules (default)
  update               pull the news and reinstall with the saved choices
  doctor [--fix]       check; --fix repairs
  uninstall            remove what this installer created
  version              the version

  --dry-run            show what it would do, write nothing
  --yes                no questions; required when there is no terminal
  --hosts a,b          which programs (claude, codex, ...)
  --only a,b           only these modules          --skip a,b   all but these
  --reuse              the choices of last time    --dev        link the sources instead of copying them
  --no-pull            update without pulling      --lang it|en
  --json  --verbose  --no-color  --help`,
  },
};
export const text = (lang) => TEXT[lang] || TEXT.en;
