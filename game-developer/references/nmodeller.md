# Modelli 3D: si fanno con NucleonModeller

Tutto ciò che il gioco fa costruire a noi (oggetti, kit, edifici, creature, personaggi, pelo, vestiti, animazioni) nasce in **NucleonModeller** (`nmodeller`), da uno script che lo ricostruisce da zero. Non si chiede con quale programma. Un limite del programma si dice una volta, si scrive in `engine_gap:` e nel registro dei gap, e si cerca un'altra strada **nativa**. Un progetto vecchio con `modelBackend: blender` finisce i suoi asset come sono nati: [blender-old.md](blender-old.md).

## Chi fa cosa

| Asset | Come |
|---|---|
| Personaggio, creatura, hero, arma, veicolo, tutto ciò che deve somigliare a un riferimento | skill **master-modeller** con il contratto qui sotto |
| Kit del gioco | [original-kit.md](original-kit.md); master-modeller per la coppia d'oro |
| Edificio | [native-buildings.md](native-buildings.md) |
| Oggetto semplice | questo file |
| Kit gratuito, modello di libreria | `library_model.py` ([cc0-sources.md](cc0-sources.md)); il terreno e i mondi restano di `gds_world` |

## Prima di promettere

`python -I <master-modeller>/scripts/env_probe.py --project .` prova davvero ogni capacità in circa 3 secondi e lo rifà solo se il programma cambia: scheletri, IK, espressioni, capelli, pelo, stoffa, retopologia, bake. Senza quella skill: `nmodeller --version` e `nmodeller op NOME` per ogni operatore del piano. `absent` = gap dichiarato, mai una sorpresa a metà lavoro.

## Il contratto con master-modeller

`asset_contract.py` è lo stesso file nelle due skill. Tre file per asset, un proprietario ciascuno:

1. **Richiesta**, tua: `asset_contract.py request ID --from richiesta.json` → `.gds/contract/ID.request.json`: decisioni approvate, uso, azioni, misure, camere, riferimenti, priorità, budget. Per una correzione: `defects` (dove, che cosa ci si aspetta) e `keep`, ciò che il proprietario vuole com'è: `[{"parts": ["*"], "aspects": ["shape", "topology", "skeleton", "weights"], "why": "silhouette e rig approvati"}, {"parts": ["Berretto"], "aspects": ["*"], "why": "costume"}]`. Una consegna che li cambia, o che perde una di quelle parti, è rifiutata. I livelli lontani sono un aspetto a sé (`lods`): aggiungerli non cambia ciò che si vede da vicino.
2. **Consegna**, sua: `.mm/contract/ID.delivery.json`: sorgente, GLB, parti, scheletro, clip ed eventi, pelo, LOD, collisioni, prove, domande.
3. **Ricevuta**, tua: importa, guarda dalle camere del gioco, `asset_contract.py receipt ID --from ricevuta.json`: cosa è arrivato, foto legate all'hash del GLB, difetti con la correzione chiesta.

**Materiali.** `warnings` nella consegna nomina i pezzi con un solo colore piatto: con un aspetto realistico è una bozza, la ricevuta li rimanda come difetto («superficie vera, una riga `smart(..)` per pezzo»). Vale anche per i cubi e i piani messi da te nel livello: un materiale con texture, o un motivo scritto nel gate.

`asset_contract.py next` dice di chi è il turno. Solo tu parli col proprietario: le domande di master-modeller tornano nella consegna e le fai tu ([gdd-interview.md](gdd-interview.md)). Lo stesso difetto rimandato tre volte ferma il giro: si cambia metodo.

## Il lavoro

1. **Riferimento** nel foglio ([asset-refs.md](asset-refs.md)); scrivi i tre dettagli che nessuno dimenticherebbe e una misura vera.
2. **Script** `PROJECT/Tools/<asset>.forma`. Sessione: `nmodeller eval --session S --quiet -` con le sole righe nuove; ogni blocco accettato entra nello script. Mai ritoccare il GLB. Le misure si leggono dalla spec ([single-source.md](single-source.md)).
   **Una chiamata prima di cento righe**: maglia vera, cuscino, treccia, coda di cavallo, baffi, coda, tubo piegato, foglia, roccia e muro con le finestre il programma li fa da sé: `references/one-call.md` di master-modeller, o `nmodeller spec --topic NOME`. `spring(..)` dopo `rig(..)`, ed esportazione `.ncactor`: code, orecchie e ciocche oscillano nel motore senza codice.
3. **Forma prima, dettaglio poi**: volumi e sagoma, spigoli e giunti, dettagli, materiali. Un blockout non è mai un oggetto finito.
4. **Guarda** dopo ogni passo: `nmodeller render --scene --look pbr --size 640 --camera 35,20 --out a.png Tools/<asset>.forma` (`--scene` = tutte le parti; fronte, tre quarti, dettaglio) accanto al riferimento; scrivi le differenze prima di toccare lo script. `nmodeller compare --ref-mask M.png --session S` misura la sagoma, non la somiglianza.
5. **Esporta**: `nmodeller export --session S --scene --profile nucleon --lods 3 --share-materials --out .gds/art/exports/<ID>.glb`, poi `nmodeller check-glb --profile nucleon`. `--share-materials` unisce i materiali omonimi e identici: toglilo se una parte deve poter cambiare materiale da sola. `--texels 300` (pixel per metro) per case e stanze, 1000 per ciò che si tiene in mano: ogni materiale ha mappe della sua misura e l'esportazione dice i MB. Unity, Unreal, Godot e Web: lo stesso GLB senza profilo nucleon.
6. **Nel motore**: import, foto dalla camera di gioco con le luci vere. Il giudizio finale è quello, mai l'anteprima.

Metri, Z in alto nello script, pivot alla base, 3-8 materiali. Triangoli dal budget della scena: oggetto piccolo sotto 50.000, pezzo da vetrina sotto 500.000.

**Trappole già pagate.** Un'operazione che restituisce una parte va riassegnata (`h = h | wrinkles(..)`), altrimenti il risultato si perde. Più parti con lo stesso scheletro vogliono lo stesso `skeleton="ID"` in `rig(..)`, o il file porta due scheletri. `load()` salda le parti che si toccano, `load_scene()` no. Colori: la prima idea è sempre troppo chiara e troppo satura; niente metallo su stoffa e vernice. Gli ornamenti seguono la superficie e non coprono il punto importante. Numeri e scritte incisi, non texture sfocate.

## Il gate (`.gds/gates/07-hero-<ID>.md`)

`source: procedural (Tools/<asset>.forma)` · lo script che ricostruisce · almeno 3 render letti accanto al riferimento (cosa corrisponde, cosa è semplificato) · GLB sopra 15 KB con triangoli e byte · `check_glb: errors 0` · import nel motore e foto letta · `lint: {"issues":0}` · per hero, veicoli, edifici, armi e personaggi anche `contact:`, `silhouette:` e il critico dei dettagli ([asset-contract.md](asset-contract.md)) · con master-modeller il percorso di consegna e ricevuta. Senza `.forma` che ricostruisce, o senza render e GLB: FAIL.
