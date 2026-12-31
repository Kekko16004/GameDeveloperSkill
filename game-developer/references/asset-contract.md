# Asset contract

All 3D assets, made for the game or from a library. Who makes them and how: [nmodeller.md](nmodeller.md).

| Rule | Value |
|---|---|
| Scale | 1 unit = 1 meter |
| Origin | on the ground plane, centered XZ |
| Forward | glTF default; Unity import: scale 1, bake axis |
| File | one asset = one `.gds/art/exports/<id>.glb` (fbx/gltf ok if kit native) |
| Source | `kenney` `kaykit` `quaternius-standard` `probuilder` `procedural (Tools/<id>.forma)` `voxel` |
| Collision | box or low-poly convex, not the render mesh if dense |
| Lights | **none** in the file |
| Cameras | **none** |
| Naming | `role_name` — `prop_crate`, `char_player`, `env_wall_a` |
| Ledger | every file in `ASSET-LEDGER.md` |

Ledger row:

```
| id | role | source | license | path | scale | collision | notes |
```

Strip imported lights/cameras in Unity if a tool added them anyway.

Numbers (scale, collision, sizes, budgets) live once in the asset's spec and are read by scripts, models and tests, never retyped: [single-source.md](single-source.md).

## Accettazione di un asset importante (hero, veicolo, edificio, arma, personaggio)

Per entrambe le rotte (`structured` e `classic`). Il gate del worker porta la prova di ognuno.

1. **Nessuna parte fluttuante**: `python SKILL/scripts/contact_check.py model.glb` deve stampare `ok` (copia vendorizzata di master-modeller; serve numpy e scipy). Un volante a 8 cm dalla colonna passa ogni controllo di sagoma: solo questo lo trova. Riga del gate `contact: ok`.
   **E sta in piedi**: `python SKILL/scripts/stand_check.py model.glb` per tutto ciò che si regge da solo. `FALLS` = pende dalla parte sbagliata, ha il sostegno capovolto o il peso oltre i piedi: si raddrizza il modello, non lo si nasconde in scena. Appeso, in mano o piantato: `--fixed "appeso alla trave"`. Riga `stands: ok`.
2. **Sagoma contro un riferimento vero** sulla vista che definisce l'oggetto, IoU ≥ 0,85: `nmodeller compare --ref-mask M.png --session S`. Riga `silhouette: iou 0.NN (vista)`. Il riferimento del foglio ([asset-refs.md](asset-refs.md)) è la maschera; senza riferimento (`freehand`) il gate lo dice.
3. **Ruote e misure dei pezzi vengono da misure note** (la ruota di una jeep, una porta, una persona), mai adattate a una foto sovrapposta: la sovrapposizione si allinea per altezza e nasconde l'errore. Ogni misura ha l'etichetta di origine ([single-source.md](single-source.md)).
4. **Il tempo è per la qualità**: a gate verdi e tempo che avanza, un **critico dei dettagli** nuovo (agente fresco) legge il pacchetto di revisione, tutte le viste compresa quella dall'alto e i primi piani dei pezzi piccoli ([review.md](review.md), "Critico dei dettagli"). Il critico lavora **con la checklist**: prima di modellare il worker scrive `.mm/features.md` (8-15 fatti contabili presi dal riferimento: numeri, posizioni, rapporti, 3-5 marcati `core`); il critico risponde sì, no o incerto a ogni voce con la vista usata PRIMA di dare il voto, e il voto è limitato dai no (`python <master-modeller>/scripts/critic_packet.py build|check|merge`). Due critici in disaccordo non si votano: si ritaglia il render e si conta. Ai critici solo riferimenti veri, mai viste generate dall'AI (una vista AI con 7 feritoie ha ingannato tutti i critici su una jeep che ne ha 9). Si correggono i difetti critici e maggiori finché il critico dà almeno 8/10 senza no `core` o finisce il tempo; punteggi fermi non sono un motivo per fermarsi (si passa al difetto successivo della propria lista); si lavora fino al 90 % del tempo, e fermarsi prima, potendo nominare difetti correggibili, è FAIL. Prima dell'export finale il worker esegue `python <master-modeller>/scripts/stop_check.py --start HH:MM --budget-min N --flaws qa/flaws.md --tris T --tri-budget B`: uscita 1 = si continua sul difetto che nomina; budget di triangoli pieno non è un motivo per fermarsi (si spostano triangoli dalle facce che nessuna camera vede).
5. **Ricette dei veicoli e degli oggetti in lamiera** : carrozzeria curva, dettagli, scritte e usura da `nmodeller/references/hardsurf.md` con gli esempi `examples/vehicle_body.nm` e `vehicle_detail.nm`; mai cofani, parafanghi o vasche fatti di scatole (banco jeep: la ricetta vale circa +2 punti con lo stesso revisore cieco).
6. **Livello del modello per harness, senza nomi fissi**: modelli, progetti e disegni li fanno i livelli forti (Claude Code: Opus o Sonnet; Codex: Astra o Sol; altri: Sonnet o Sol, e si chiede se non è chiaro); il livello più piccolo (Haiku, Luna o Terra) solo i passi meccanici ([specialists.md](specialists.md)).

## Texture generate da modello immagine (chiave del proprietario)

Fonte in più accanto a CC0 e procedurale; registro con `source` = `generated`.

1. **Chi decide**: in modalità regista si chiede una volta quale provider e modello, mostrando `nmodeller models`; in automatico si usa il provider predefinito del proprietario solo se impostato (`nmodeller provider list`), altrimenti CC0 o procedurale.
2. **Mai spendere crediti senza permesso**: `nmodeller texgen` solo se il brief o la risposta del proprietario lo consente. La chiave non entra mai nel progetto, nei log o nel registro (`--key-env VAR`).
3. **Mappe sempre derivate**: `texgen ... --maps normal,height,rough,ao,orm` oppure `nmodeller maps IN.png --all`, poi controllo sulla sfera di materiale.
4. **Provenienza**: la riga del registro nasce da `FILE.png.json` (provider, modello, prompt, dimensione, seme, data); licenza "generata, chiave del proprietario, termini del provider".
5. **Motore (Nucleon)**: lati multipli di 4, normali +Y, ORM = R occlusione, G ruvidità, B metallo, ogni mappa scritta nel `.ncmat`.
