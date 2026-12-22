# PHASE characters

Tu fai SOLO personaggi + animazioni (+ NavMesh se il GDD ha nemici). Leggi `characters.md`, `gds-editor.md`. Un personaggio **su misura** con `modelBackend` `nmodeller` o `auto` (e un hero con qualsiasi backend, se `master-modeller` è installata) segue [nmodeller.md](../nmodeller.md): blobs → sculpt → vestiti → rig → LOD e collisioni, `check-glb`, rig e posa provati su entrambi i lati; i personaggi di pacchetto CC0 non cambiano. Ciò che NModeller non copre (IK, shape keys, capelli a strisce, stoffa simulata) resta Blender, dichiarato nel gate.
1. Pack dal GDD (KayKit Adventurers/Skeletons, Kenney Animated, Quaternius UBC+UAL) → `<meshes>/Characters/<pack>/`.
2. `GDS.Characters.SetHumanoidFolder(...)`, `ListClips()`, `BuildController("Player", ...)`, `MakePrefab(...)`. Stesso per `Enemy`.
3. Sostituisci la capsula del greybox con `char_player` (mantieni `PlayerController` + Input). `animator.SetFloat("Speed", ...)` nel controller.
4. Nemici: Skill `initialize-ai-navigation` → NavMeshSurface bake, `NavMeshAgent`, `EnemyChase.cs` + test `Enemy_ChasesPlayer`.
5. Altezza player 1.6–2.0 m (Geometra) — altrimenti `SetImportScale` sulla cartella.
6. Lint 0. Play Mode screenshot `.gds/screenshots/050-characters.png` (personaggio in walk).
Una clip che guardata sembra sbagliata non è finita perché i controlli numerici passano: leggi i frame (primo, centrale, estremo, ultimo) e scrivi cosa vedi ([art-direction.md](../art-direction.md) §5). Armi e braccia in prima persona: giudicate nel motore dalla camera di gioco, ogni clip al frame più vicino (near plane), ADS, una o due mani per tipo di arma ([genres.md](../genres.md) regole FPS).
Gate: `.gds/gates/09-characters.md` con JSON delle chiamate, test, PNG, `lint:`.
