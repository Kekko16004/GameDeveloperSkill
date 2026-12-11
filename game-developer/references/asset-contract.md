# Asset contract

All 3D assets, CC0 kit or authored. Prefer kit. Blender last.

| Rule | Value |
|---|---|
| Scale | 1 unit = 1 meter |
| Origin | on the ground plane, centered XZ |
| Forward | glTF default; Unity import: scale 1, bake axis |
| File | one asset = one `.gds/art/exports/<id>.glb` (fbx/gltf ok if kit native) |
| Source | `kenney` `kaykit` `quaternius-standard` `probuilder` `blender` `voxel` |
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

Per entrambe le rotte (`structured` e `classic`) e per entrambi i backend (Blender, NModeller). Il gate del worker porta la prova di ognuno.

1. **Nessuna parte fluttuante**: `python SKILL/scripts/contact_check.py model.glb` deve stampare `ok` (copia vendorizzata di master-modeller; serve numpy e scipy). Un volante a 8 cm dalla colonna passa ogni controllo di sagoma: solo questo lo trova. Riga del gate `contact: ok`.
2. **Sagoma contro un riferimento vero** sulla vista che definisce l'oggetto, IoU ≥ 0,85: `nmodeller compare --ref-mask M.png --session S`, oppure con Blender `python <master-modeller>/scripts/sil_iou.py --pair render.png mask.png`. Riga `silhouette: iou 0.NN (vista)`. Il riferimento del foglio ([asset-refs.md](asset-refs.md)) è la maschera; senza riferimento (`freehand`) il gate lo dice.
3. **Ruote e misure dei pezzi vengono da misure note** (la ruota di una jeep, una porta, una persona), mai adattate a una foto sovrapposta: la sovrapposizione si allinea per altezza e nasconde l'errore. Ogni misura ha l'etichetta di origine ([single-source.md](single-source.md)).
4. **Il tempo è per la qualità**: a gate verdi e tempo che avanza, un **critico dei dettagli** nuovo (agente fresco) legge il pacchetto di revisione, tutte le viste compresa quella dall'alto e i primi piani dei pezzi piccoli ([review.md](review.md), "Critico dei dettagli"). Si correggono i difetti critici e maggiori finché il critico dà almeno 8/10 o finisce il tempo; fermarsi prima, potendo nominare difetti correggibili, è FAIL.
5. **Livello del modello per harness, senza nomi fissi**: modelli, progetti e disegni li fanno i livelli forti (Claude Code: Opus o Sonnet; Codex: Astra o Sol; altri: Sonnet o Sol, e si chiede se non è chiaro); il livello più piccolo (Haiku, Luna o Terra) solo i passi meccanici ([specialists.md](specialists.md)).
