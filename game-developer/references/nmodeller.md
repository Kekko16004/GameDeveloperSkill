# Backend 3D: Blender, NModeller o automatico (D5)

Chi modella gli asset 3D lo sceglie il proprietario, una volta, alla domanda **D5** ([gdd-interview.md](gdd-interview.md), subito dopo D4 "chi fa gli oggetti"; non si chiede con un kit gratuito senza modelli importanti o se gli oggetti li dà il proprietario). Questo file dice cosa significa ogni risposta, come si instrada per tipo di asset, quando si usa la skill **master-modeller** e cosa cambia nel contratto del worker e nei gate. Con **Blender** non cambia niente: restano tutte le regole di [hero-procedural.md](hero-procedural.md), [blender-building.md](blender-building.md) e [blender-mcp.md](blender-mcp.md).

Fonti dei fatti qui sotto (rileggile se ti sembrano vecchi, il probe vince sempre): `~/.claude/skills/master-modeller/references/backend-capabilities.md` (matrice, aggiornata 2026-12-08), `~/.claude/skills/nmodeller/SKILL.md` + `references/characters.md`, `~/.claude/skills/master-modeller/SKILL.md`.

## La domanda (D5)

> **Chi modella i prop, i personaggi e gli edifici su misura?** (1) **Blender**: script procedurali headless, il percorso di oggi. (2) **NModeller**: la CLI `nmodeller` (headless, sessioni a stato, millisecondi per ricostruire, nessun Blender per *modellare*; export nativo Nucleon e `check-glb`). (3) **Automatico per asset**, consigliato: lo decide la tabella sotto e il worker lo dice in una riga per asset.

- **Consigliato: 3**, salvo che il proprietario voglia un solo strumento. Con 1 o 2 la scelta è sua e **definitiva** come il motore: un limite noto dello strumento si dice una volta ("NModeller non ha capelli a strisce né simulazione di stoffa: quei passi vanno in Blender") e decide lui; ciò che lo strumento scelto non copre si scrive in `scope-cuts` del gate, mai tolto in silenzio.
- Registra subito: `GDD.md` `modelBackend: blender|nmodeller|auto`, la riga `models:` di `## Tool stack`, una riga in `DECISIONI.md` (data, fonte) e `python SKILL/scripts/gds_paths.py backend PROJECT --set blender|nmodeller|auto` (scrive `.gds/project.json` `modelBackend`; senza `--set` risponde `ask: true` se manca, e un vecchio progetto vale `blender`). A `/resumegame` non si richiede se `gds_paths.py backend PROJECT` risponde `ask: false`.
- Con `auto` ogni asset scrive nel **ledger** (`ASSET-LEDGER.md`) `backend: blender|nmodeller|hybrid` e il perché in una riga; il probe NModeller (sotto) decide quando "non lo trova" significa Blender.
- Gli asset che non si modellano (kit CC0, Poly Pizza, voxel, mondo `gds_world`, terreno) non cambiano con la risposta.

## Probe prima di promettere

Prima del primo asset NModeller (e a ogni cambio di versione): `nmodeller --version`, `nmodeller spec` e, per ogni operatore che il piano userà, `nmodeller op NAME` (esiste? firma?). Con la skill master-modeller: `python -I "$s/scripts/env_probe.py" --project . --nmodeller auto --out .mm/audits/environment.json`. **Un operatore che il probe non trova = Blender per quel passo** (o taglio di scope dichiarato), anche se la matrice dice sì: la build installata può essere più vecchia. Usare il binario installato in `~/.local/bin` (aggiornato a ogni merge), non una copia in `target/release` (esempio verificato il 2026-12-09: `nmodeller 0.4.5` in `target/release` non aveva ancora `blobs`, `sculpt`, `armature`, `job`). Con master-modeller, `route_job.py --probe auto` prova davvero ogni capacità (verificata / assente / da verificare).

## Instradamento per tipo di asset

La colonna "Automatico" segue la matrice delle capacità; dove NModeller manca di una funzione, **resta meglio Blender**.

| Asset | Automatico sceglie | Perché / limite | master-modeller |
|---|---|---|---|
| **Hero prop rigido** (orologio, macchina, arma esterna, mobile, insegna, statua di oggetti) | **NModeller** se il probe trova gli operatori (loft `rrect`/`superellipse`, `hull`, booleane esatte, `bevel`, `crease`+`subsurf`, `mirror_part`); altrimenti Blender (`hero_kit.py`) | booleane su loft curvi densi a volte falliscono per ordine di taglio; istanze = una mesh ciascuna, niente scatter su percorso | **Obbligatoria** (hero: il piano di dettaglio, la revisione indipendente, il blockout non basta mai) |
| **Asset da far somigliare a un riferimento** (immagine o model sheet del proprietario) | come l'hero | `nmodeller compare --ref/--sheet` misura IoU e line F1; un IoU basso non prova la somiglianza | **Obbligatoria** (reference-to-scene, camere calibrate, revisore con originali) |
| **Stile d'arte scelto** (low poly incluso, toon, stylized...) o `cambia stile` | NModeller per forme nette e low poly; Blender per look cinematici (Cycles/EEVEE, riflessi, ombre) | il rendering NModeller è software, senza riflessi né ombre: serve per i gate, non per il look finale | **Obbligatoria** quando lo stile è un requisito (`references/art-directions.md` e `styles/` della skill, low poly incluso) |
| **Kit modulare** (pareti, pavimenti, angoli, scale di una famiglia propria) | **NModeller**, uno script per pezzo, giunti e misure provati da `check-glb`; Blender solo per un operatore che manca | lo decide `kit:` del GDD: `original` (consigliato) e `mixed` = kit del gioco, [original-kit.md](original-kit.md); `free` = famiglia CC0, nessun backend | **Obbligatoria** (modalità set: libreria prima, una golden per categoria) |
| **Edificio esterno semplice** | Blender (`gds-building.ps1`, già deterministico e verificato) | NModeller può farlo (box, cut, array) ma non ha un generatore equivalente collaudato | non serve |
| **Interno / stanza per Nucleon** | NModeller se serve il formato nativo `.ncinterior`; altrimenti blueprint kit/ProBuilder come oggi | `.ncinterior` si legge e scrive in NModeller (crate `nm-nucleon`); il piazzamento in scena resta dell'editor | solo se è un hero |
| **Personaggio** (giocatore, nemico, NPC su misura) | **NModeller** per corpo/creatura/stilizzato: `blobs` → `sculpt` → vestiti (`extract` + `relax`/`inflate`) → `armature`/`rig`/`pose` con IK e `look_at` → shape key (morph nel glb, espressioni) → pesi dei vestiti copiati dal corpo → export di scena con skin → LOD e collisioni | **niente capelli a strisce né simulazione di stoffa**: capelli a ciuffi (cards) ok; capelli a strisce, stoffa simulata e animazioni complesse di molti minuti = Blender. Verificare con il probe: IK e shape key ci sono dalla build del 2026-12-09 | **Obbligatoria per ogni personaggio su misura** (corpo, abiti, capelli, occhi indipendenti; rigging-qa) |
| **Personaggio di pacchetto CC0** (KayKit, Kenney, Quaternius UAL) | come oggi, nessun backend | regola "una famiglia per slice" invariata | no |
| **Organico non umano / volti** | Blender (base MPFB/MakeHuman per i volti) o ripiego Poly Pizza → gen3d | `sculpt` NModeller copre il blockout organico, ma le facce vogliono morph e capelli veri | solo per il personaggio hero |
| **Capelli a curve, stoffa simulata, fluidi, modificatori non distruttivi, API Python, import e modifica di un GLB con più oggetti** | **Blender** | NModeller: no; import GLB parziale (appiattisce la scena) | — |
| **Render cinematici, turntable di presentazione** | Blender | preview NModeller solo software | — |
| **Voxel / mondo / terreno** | invariato (VoxelAI, `gds_world`) | — | no |

Regola dell'ibrido: parti rigide e kit in NModeller, esportati GLB, poi assemblaggio, materiali, rig e render in Blender; ogni passo dice nel ledger chi ha fatto cosa.

## Quando si carica master-modeller

Il worker `hero-asset` e `characters` (e `building-gen` quando l'edificio è un hero o un kit su misura) **leggono `~/.claude/skills/master-modeller/SKILL.md` e lo seguono** nei casi in grassetto sopra: hero, riferimento da riprodurre, stile d'arte scelto, kit modulare, personaggio su misura. Non per un prop da kit, un edificio dal generatore Blender o un pacchetto CC0. Se la skill non è installata lo si dice in una riga e si usa il percorso di questo file e di hero-procedural.md (mai fermarsi).

- **Cartella del job**: `PROJECT/.gds/art/mm/<ASSET_ID>/` (contiene `.mm/`; mai dentro la cartella della skill). Le consegne vanno comunque in `.gds/art/exports/<ASSET_ID>.glb` e nel ledger.
- **Il backend non si richiede**: lo si passa a master-modeller come già deciso (`backend: blender|nmodeller|hybrid` nel `.mm/brief.md`, `route_job.py --backend X`). Con D5 = `auto` lo sceglie la tabella e lo si registra.
- **I gate di master-modeller non dipendono dal backend**; con NModeller le prove sono `nm_runner.py` (`eval --strict --scene --json --critique`) e `nmodeller audit all`. **Oggi il ledger e `release` di master-modeller accettano solo checkpoint `.blend`**: senza Blender l'asset resta **INCOMPLETO** per quella skill. Il gate del gioco lo riporta così (campo `mm_release: INCOMPLETE (no Blender)`) invece di nasconderlo; il gate del gioco richiede le prove della sezione "Gate" sotto.
- Il **contatore del lavoro** (`nmodeller job start NOME` / `job mark "pass N"` / `job end`) è attivo di default: il rapporto (tempo, calcolo, token per passaggio) va nel gate.

## Contratto del worker con NModeller

Lo spirito è quello di Blender: **solo script e sessioni, mai modellazione a mano** (niente clic in un'interfaccia, niente ritocchi della mesh finale). Il worker scrive **`.forma` / sessioni CLI**:

1. Sessione `S` per asset: `nmodeller eval --session S --quiet -` con il codice su stdin; **solo le righe nuove**, mai tutto lo script da capo; legge il delta, corregge errori e avvisi, passo piccolo dopo passo piccolo.
2. **Il sorgente dell'asset è `PROJECT/Tools/<asset>.forma`**: ogni blocco accettato si aggiunge lì (stesso testo inviato), così `nmodeller eval --session nuova Tools/<asset>.forma` ricostruisce da zero lo stesso GLB. Si committa lo script, mai si ritocca il GLB.
3. Dopo ogni tappa `nmodeller inspect --session S --lint` (`--part P`, `--uv`, `--colors`); `tx checkpoint` prima di un passo rischioso, `tx rollback` per tornare indietro. Modalità `solid` (varietà chiusa) di default; `--mode surface` solo per superfici aperte, dichiarato.
4. Guarda con render mirati: `export --session S --out a.png --camera 35,20 --fit tight --style toon --tonemap srgb --ambient 0.35` (frontale, 3/4, dettaglio; `--style wire`), poi confronto col riferimento: `nmodeller compare --ref ref.png --session S` (o `--sheet S.png --views front,side,back`). Un giro vince solo se **migliorano line F1 e le regioni peggiori**, non solo l'IoU (`--scorecard c.json`, giro dopo `--vs c.json`).
5. **Mai fermarsi al blockout** per un hero: blockout → rivestimenti (curvatura vera con loft o subsurf+crease, `bevel` di ogni spigolo duro, booleane per fessure e prese, anelli, linee di pannello) → dettagli secondari → look, fino al pavimento di dettaglio e alla somiglianza richiesti; si dà un tempo a ogni giro, non a tutto il lavoro.
6. Cerca la sintassi a richiesta, non a memoria: `nmodeller op NOME`, `nmodeller spec --topic T` (deform curves uv remesh scene modes nucleon build render retopo lang blobs editmesh sculpt; nascosti hires shade rig), `nmodeller help CMD`.
7. **Ripiego Blender** solo dove NModeller non ha l'operatore: `nmodeller bridge ops` poi `bridge run --op NAME --in IN --out OUT --reason TESTO`; si registra in `.nm/fallbacks.jsonl` e il gate lo elenca in `fallbacks:`.
8. Personaggi: `blobs([sphere, capsule, ellipsoid, rbox, chain, skeleton], blend=, sym=x)` → `sculpt` (maschere, face set, `trim`, `multires`, `dyntopo`; sopra i 100k facce si parte con `mode(edit)` e si chiude con `| mode(solid)`) → `extract(thickness=)` per gli abiti → `armature(bones=[..], sym=x)`, `rig`, `pose` → `--out x.glb` scrive un GLB scheletrato con le clip di posa. Altezza umana 1,6-2,0 m, controllata nel motore (`measure`).

## Export verso Nucleon e altri motori

- **Nucleon**: `nmodeller export --session S --out .gds/art/exports/<ID>.glb --scene --profile nucleon --lods 3` (metri, Y su, nodi con nome, PBR, NORMAL sempre, LOD in `NC_primitive_lods`, `--tangents` se serve; vetro: tieni `alpha<1`, la trasmissione viene scartata). Poi **`nmodeller check-glb --profile nucleon <file>.glb`** (con `--json` per il gate). Facoltativi, quando la build li espone (`nmodeller spec --topic nucleon`, `nmodeller help export`): i file nativi `.ncmat`, `.ncactor` (mesh + collisione + slot), `.ncinterior` con GUID dall'`AssetDatabase.json`; NModeller **non** produce `.ncmesh` (è una cache cotta). Il piazzamento in scena resta di `ncli` (`asset_import`, spec, `ncli shot`), come per gli altri asset.
- **Orientamento e scala**: il profilo nucleon è Y su in metri; la regola "Z su, fronte verso -Y, pivot alla base" di hero-procedural.md vale per gli script Blender. Con NModeller si **controlla con un solo import e uno shot** (`measure`/bounds, verso del fronte) prima del batch, e si scrive nel gate la rotazione che serve.
- **Unity / Unreal / Godot**: `export ... --out X.glb --scene` (senza profilo nucleon); altri formati per estensione: `obj`, `stl`, `3mf`, `step`, `blend` (saldato, con landmark e camere). Non c'è un export FBX: si importa il GLB con l'importer dell'engine, stesso piazzamento.
- Budget triangoli come hero-procedural.md (< 50k piccolo, < 500k vetrina; LOD con `--lods`).

## Gate per il percorso NModeller

I file del gate (`.gds/gates/07-hero-<ID>.md`, `<NN>-characters-<nome>.md`) portano **solo prove**:

- `backend: nmodeller` (o `hybrid`/`blender` per quell'asset) e `source: procedural (Tools/<asset>.forma)` nel ledger;
- il `.forma` e l'elenco `fallbacks:` (vuoto, o le righe di `.nm/fallbacks.jsonl`);
- i **render** (≥ 3 viste, accanto al riferimento nel testo: cosa corrisponde, cosa è semplificato) e, per i personaggi, i fotogrammi di posa letti;
- il **GLB** (> 15 KB; polycount e `bytes`) e l'output di **`check-glb --profile nucleon`** (`errors: 0`);
- `nmodeller inspect --lint` pulito e, con master-modeller, i JSON di `nmodeller audit all --policy geometry-policy.json`;
- il **rapporto del contatore** (`job end`: tempo, calcolo, token per passaggio);
- l'import nel motore + lo screenshot del motore letto, e `lint: {"issues":0}` dopo il rebuild, come per ogni asset;
- per hero, veicoli, edifici, armi e personaggi: `contact: ok`, `silhouette: iou ≥ 0.85` (qui con `compare --ref-mask`) e il critico dei dettagli ([asset-contract.md](asset-contract.md), "Accettazione").

Un gate NModeller con il solo `.forma` e nessun render + GLB + `check-glb` = FAIL. "Ho usato NModeller" senza `.forma` rieseguibile = FAIL.
