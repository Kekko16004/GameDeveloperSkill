# PHASE project

Tu fai SOLO attach o create + strumentazione. NON modellare, NON scrivere gameplay, NON UI.

<!-- engine: nucleon -->
1. Attach, oppure `python SKILL/scripts/ncli.py --exe <paths.nucleon> exe new-project PROJECT --template <first-person|third-person|top-down|empty dal genere>`.
2. `python SKILL/scripts/ncli.py setup PROJECT`: harness `Content/Scripts/gds_test.lua` + `test_move.lua`, `.gds/art/blueprints/_example.json`, cartelle della skill, righe `.gitignore`.
3. Trasporto: editor aperto dal proprietario con Editor Preferences > AI > Enable Server (chiesto UNA volta, nel recap del GDD) → HTTP; altrimenti `--stdio <editor>` (`--save current` su ogni build).
4. Verifica: `ncli ping` (upAxis `z`), `ncli lint --write .gds/lint/scene-lint.json` → JSON, `NC_GDS_TEST=1` + `ncli play-test --expect "GDS-TEST DONE pass=1 fail=0"` con `test_move.lua`.
<!-- /engine -->
<!-- engine: unity -->
1. Attach o `unity projects create ... --template com.unity.template.urp-blank` (2D: `com.unity.template.universal-2d`). Unity 6000.x installato; 6000.5+ richiede ProBuilder ≥ 6.1.2.
2. `powershell -File SKILL/scripts/install-gds-editor.ps1 -ProjectPath PROJECT` (+ `-WithToonShader` se `toon: yes`, `-WithOutline` se `outline: yes`). Copia GDS Editor + Runtime, esempi `.gds/art/world/`, pacchetti, e `unity pipeline install`.
3. `unity command recompile` → `recompile_status` completed → `unity command console` 0 errori. `unity command package_add` per Cinemachine se il GDD lo usa.
4. Verifica: `unity command gds_ping` e `unity command gds_lint` rispondono JSON.
<!-- /engine -->
<!-- engine: unreal godot web -->
1. Attach o crea il progetto e installa lo strumento come dice la guida del motore qui sotto; verifica che risponda.
<!-- /engine -->
5. Se `GDD gen3d: meshy|tripo`: la chiave è nell'env del MCP (non chiederla in chat, non scriverla nei log).
6. Git: se non è già un repo, `git init` + `.gitignore` del motore (+ `.gds/art/cc0/**/*.zip`) + primo commit `project: GDS ready`. Serve ai checkpoint.
7. `gds_paths.py init PROJECT`, `gds_paths.py content PROJECT` (solo le cartelle confermate dal proprietario, e solo quelle che servono subito; mai una cartella `Game`), `gds_paths.py snapshot PROJECT`, `DECISIONI.md` dal template con le righe vere del GDD.

Gate `.gds/gates/04-project.md` PASS: `projectPath`, versione del motore, risposta dello strumento (`ncli ping` / `gds_ping`), lint JSON, test di movimento o console 0, `folders:` da `gds_paths.py check PROJECT`.
