# PHASE characters

Tu fai SOLO personaggi e animazioni (+ navigazione se il GDD ha nemici). Un personaggio **su misura** (e ogni protagonista) nasce con la skill `master-modeller` e il contratto di `nmodeller.md`: richiesta, consegna, ricevuta. Uno scheletro, vestiti, capelli o pelo, espressioni, clip ed eventi arrivano nella consegna; un gap del programma si dichiara. I minori possono venire da un pacchetto CC0 (una famiglia: KayKit, Kenney Animated, Quaternius).

<!-- engine: nucleon -->
1. Importa in `<meshes>/Characters/<nome>/`; attore con scheletro, grafo delle animazioni, capsula; velocità di gioco = velocità dichiarata dalla clip.
2. Sostituisci la capsula del greybox, stesso controller e stessi comandi.
3. Nemici: navigazione del motore + test `test_enemy_chases.lua`.
<!-- /engine -->
<!-- engine: unity unreal godot web -->
1. `GDS.Characters.SetHumanoidFolder(...)`, `ListClips()`, `BuildController("Player", ...)`, `MakePrefab(...)`; lo stesso per `Enemy`.
2. Sostituisci la capsula con `char_player` (stesso `PlayerController` + Input); `animator.SetFloat("Speed", ...)`.
3. Nemici: NavMeshSurface, `NavMeshAgent`, `EnemyChase.cs` + test `Enemy_ChasesPlayer`.
<!-- /engine -->
4. **Cambio di direzione** in corsa: frenata, un piede fermo che fa da perno, spinta (`characters.md`, "Change of direction"); il piede d'appoggio si sposta meno di 2 cm.
5. Altezza del GDD (umano 1,6-2,0 m). Lint 0. Foto in cammino `.gds/screenshots/050-characters.png`.
6. **Guarda i fotogrammi** (primo, centrale, estremo, ultimo) e scrivi cosa vedi: i numeri giusti non bastano. In prima persona: armi e braccia dalla camera di gioco, ogni clip al punto più vicino, mira, una o due mani ([genres.md](../genres.md) regole FPS).

Gate `.gds/gates/09-characters.md`: importazione, test, PNG, `lint:`, consegna e ricevuta, gap.
