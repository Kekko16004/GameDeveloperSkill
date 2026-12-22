# PHASE project

Tu fai SOLO attach o create + strumentazione. Leggi `SKILL/references/project-attach.md`, `unity-cli.md`, `gds-editor.md` (Nucleon: `nucleon/core.md`, `nucleon/bridge.md` e il §9 di `nucleon-loop.md`; Unreal: `unreal-loop.md`; Godot: `godot-loop.md`).

**ENGINE=nucleon** (al posto dei punti 1-4 Unity):
1. Attach, oppure `python SKILL/scripts/ncli.py --exe <paths.nucleon> exe new-project PROJECT --template <first-person|third-person|top-down|empty dal genere>`.
2. `python SKILL/scripts/ncli.py setup PROJECT`: harness `Content/Scripts/gds_test.lua` + `test_move.lua`, `.gds/art/blueprints/_example.json`, cartelle della skill, righe `.gitignore`.
3. Trasporto: editor aperto dal proprietario con Editor Preferences > AI > Enable Server (chiedilo UNA volta, nel recap del GDD) → HTTP; altrimenti `--stdio <editor>` (`--save current` su ogni build).
4. Verifica: `ncli ping` (upAxis `z`), `ncli lint --write .gds/lint/scene-lint.json` → JSON, `NC_GDS_TEST=1` + `ncli play-test --expect "GDS-TEST DONE pass=1 fail=0"` con `test_move.lua`.
5. Poi i punti 5-6 di Unity (chiave gen3d, git; nel `.gitignore` valgono le righe scritte da `ncli setup`).
Gate Nucleon: `project.ncproject` + `ncli ping` JSON + lint JSON + play-test PASS + `.gds/gates/04-project.md` PASS.

**ENGINE=unity:**
1. Attach o `unity projects create ... --template com.unity.template.urp-blank` (2D: `com.unity.template.universal-2d`). Unity 6000.x installato; 6000.5+ richiede ProBuilder ≥ 6.1.2 (l'installer usa le versioni consigliate dall'Editor).
2. `powershell -File SKILL/scripts/install-gds-editor.ps1 -ProjectPath PROJECT` (+ `-WithToonShader` se `toon: yes`, `-WithOutline` se `outline: yes`). Copia GDS Editor + Runtime, esempi `.gds/art/world/`, pacchetti, e `unity pipeline install`.
3. Apri/lascia aprire l'Editor: `unity command recompile` → `recompile_status` completed → `unity command console` 0 errori. `unity command package_add` per Cinemachine se il GDD lo usa.
4. Verifica: `unity command gds_ping` e `unity command gds_lint` rispondono JSON.
5. Se `GDD gen3d: meshy|tripo`: verifica che `MESHY_API_KEY`/`TRIPO_API_KEY` sia nell'env del MCP (non chiederla in chat, non loggarla).
6. Git: se il progetto non è già un repo, `git init` + `.gitignore` Unity (Library/, Temp/, Logs/, obj/, UserSettings/, Build*/, `<meshes>/AssetStore/`, `.gds/art/cc0/**/*.zip`) + primo commit `project: GDS ready`. Serve ai checkpoint ogni 10 task.
**Ogni motore, dopo la strumentazione:** `gds_paths.py init PROJECT` (cartella `.gds/`), `gds_paths.py content PROJECT` (le cartelle del gioco sono quelle confermate dal proprietario: crea solo quelle che servono subito, mai una cartella `Game`), `gds_paths.py snapshot PROJECT`, e `DECISIONI.md` dal template con le righe vere del GDD (via gli esempi).
NON modellare, NON scrivere gameplay, NON UI.
Scrivi `.gds/gates/04-project.md` con `projectPath`, versione Unity, output del lint, `folders:` da `gds_paths.py check PROJECT` e `PASS`.

Gate: `ProjectSettings/` + `<content>/Editor/GDS/GDS.Editor.asmdef` + `gds_ping` JSON + console 0 errori + `.gds/gates/04-project.md` PASS.
