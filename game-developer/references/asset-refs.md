# Foglio dei riferimenti dei modelli

Quando si fa la **lista dei modelli** da costruire (task-decomposition, dalla tabella `## Assets` del `GDD.md`), la skill scrive **un file con ogni modello, il suo nome e il suo riferimento** (file, immagine, link o altro). Con `mode: director` lo guarda il proprietario **prima di qualsiasi modellazione**; con `autonomous` resta agli atti.

Script: `python SKILL/scripts/asset_refs.py <comando> PROJECT` (solo libreria standard). Dati: `.gds/art/asset_refs.json` (una lista; per ogni asset `asset`, `kind` hero|vehicle|building|weapon|character|prop|kit, `route` structured|classic, `refs` `[{file|url, view, kind photo|drawing|scan|ai|owner|kit, source, licence}]`, `status` found|partial|missing|freehand, `decision` pending|ok|replace|owner-sends|decide-yourself, `note`). Uscite: `.gds/art/ASSET_REFS.html` (una scheda per asset, miniature dei file locali con percorso relativo, link, fonte e licenza, stato a colori, decisione) e `ASSET_REFS.md` (stessa cosa in tabella).

| Comando | Cosa fa |
|---|---|
| `init` | costruisce il json dalla tabella `## Assets` del GDD (`--gdd FILE`); rieseguirlo non cancella refs né risposte (`--force` sì); poi scrive pagina e tabella |
| `ref ASSET --file F\|--url U --view V --kind K --source S --licence L` | aggiunge un riferimento (lo stato passa a `partial`: lo porta a `found` chi ha controllato che la vista sia usabile, `set --status found`) |
| `set ASSET --decision D [--status S] [--note T]` | la risposta del proprietario per un asset; `decide-yourself` porta `missing` a `freehand` |
| `render` · `check` · `ask` · `gate` | ricostruisce pagina e tabella · exit 1 se un modello che costruiamo noi (qualunque rotta) è `missing` con decisione `pending` (con `autonomous` solo `structured`: gli altri diventano `freehand`), o un file citato non esiste · la domanda unica · scrive `.gds/gates/<NN>-asset-refs.md` (`--nn`, default 05) |

Kit e modelli CC0 sono il proprio riferimento (`found`) e non si chiedono mai; la domanda unica e il contatore della pagina contano gli stessi modelli.

## Ordine di ricerca (stesso della card `structured-design` di master-modeller, passo 2)

1. le immagini del proprietario, solo in locale, mai caricate;
2. una ricerca propria: figura di manuale o brevetto, blueprint, foto dritta, scansione CC, con licenza e fonte nel foglio;
3. una vista trovata (vera, quasi dritta, oggetto intero) si ricalca; le viste parziali servono solo per le caratteristiche;
4. niente trovato: si chiede (director) o si va a mano libera (autonomous).

Le viste fatte con un'AI danno i dettagli, **mai le proporzioni** ([structured-assets.md](structured-assets.md), passo 4). Le foto di riferimento **non entrano nel repository**: restano in `.gds/art/` del progetto (ignorato) o dove le ha messe il proprietario.

## Per modalità

- **`director`**: `init`, apri `.gds/art/ASSET_REFS.html` e mostralo, poi **una sola domanda** per tutti i mancanti (`asset_refs.py ask PROJECT`):
  > «Per questi modelli non ho trovato riferimenti usabili: <elenco>. Mi mandi tu foto/viste (anche fatte con un'AI, ti do il prompt) o decido io a mano libera?»

  Il proprietario può rispondere per asset (`set ... --decision owner-sends|decide-yourself`, annotato in `DECISIONI.md`). Aspetta: gli asset con decisione `pending` non partono; il resto continua. Riga `OWNER` con `owner:ask` ([workflow-modes.md](workflow-modes.md)).
- **`autonomous`**: `init` scrive il foglio per gli atti, ogni `missing` diventa `freehand` + `decide-yourself`, non si chiede e non si aspetta; lo si dice nel report.

Gate: `python SKILL/scripts/asset_refs.py gate PROJECT` scrive `.gds/gates/<NN>-asset-refs.md` (`status`, `mode`, conteggi, `pending:`, `check:`, evidenze); senza `check: ok` = FAIL. Dopo il via, ogni asset `structured` segue [structured-assets.md](structured-assets.md) con il riferimento del foglio.
