# Revisore cieco (`gd-reviewer`)

Ispirato al revisore cieco di mango-gamedev (MIT, vedi [docs/PROVENANCE.md](../PROVENANCE.md)). I test verdi misurano quello che è facile misurare; un revisore che **non ha costruito** il lavoro e **non conosce le conclusioni dell'autore** trova quello che i test e i gate dei worker non vedono: un numero scritto in due posti, un test che non prova niente, una decisione contraddetta in silenzio, un residuo.

## Quando

| Momento | Perimetro |
|---|---|
| Checkpoint prima di art-review, playtest e slice ([task-decomposition.md](task-decomposition.md) "Checkpoint", punto 6b) | il diff dall'ultimo checkpoint |
| Fine di un `iterate-gate` (dopo la slice) | il diff del gate + il suo gate |
| Dopo una lunga serie di output di worker senza revisione (3 checkpoint di fila) | il diff dall'ultima revisione |

Un solo revisore per perimetro, in background, **in parallelo** al resto: non prende lock dell'editor e non blocca nessun worker.

## Cosa riceve (e cosa no)

- Riceve: lo scopo del tratto di lavoro (una frase, dal GDD o dal brief), l'intervallo del diff (`git diff <commit-checkpoint>..HEAD`), `DECISIONI.md`, `GDD.md`, i gate e i test del tratto, i file di dati toccati, gli screenshot citati.
- **Non** riceve: i report dei worker, le conclusioni dell'autore, "cosa è stato fatto" scritto da chi l'ha fatto. Il parent passa il diff, non la sintesi.

## Cosa cerca, in ordine

1. **Comportamento sbagliato**: il gioco, una regola, un modello o una scena fa altro rispetto a scopo o dati. Un numero scritto in uno script, in una scena o in un modello che dovrebbe venire dalla spec o dal file di dati è un difetto ([single-source.md](single-source.md)).
2. **Test che non provano niente**: passa qualunque cosa faccia il codice; risposta attesa copiata dall'output; test di una posa o di un'impostazione che il gioco non usa; tolleranza allargata o asserzione tolta (contratto dei worker, regola 10).
3. **Deriva da `DECISIONI.md`, GDD o variante approvata**: il lavoro contraddice una riga decisa, o un documento dice una cosa che i dati non dicono più. Una decisione non è mai un "problema": se il lavoro la segue, il revisore tace.
4. **Residui**: codice morto, logica duplicata, output di debug, file fuori dallo scopo del tratto, processi o cartelle rimasti, file che il motore riscrive da solo e che sono tracciati (configurazione, cache) senza che il tratto lo volesse, gate con riga senza percorso di prova.

## Formato di ogni risultato

Ogni risultato, anche piccolo: **file e riga**, cosa non va, **il caso concreto in cui fallisce**, quanto è sicuro (`sicuro` / `probabile` / `ipotesi`). Niente stile. Una sezione `non controllato:` dice cosa non ha potuto verificare (niente editor, niente foto, nessun accesso): il silenzio non è un "passa".

## Cosa fa il parent della risposta

1. Legge `.gds/reviews/<nome>.md` (solo conteggi e righe `sicuro` / `probabile`), mai il transcript del revisore.
2. **Verifica ogni risultato prima di correggerlo** (apre il file, riproduce il caso): una segnalazione falsa si scarta con una riga di motivo, non si "sistema".
3. I confermati diventano task di fix nella fase del colpevole (`tasks.py`), prima del task successivo; il checkpoint non si chiude con un `sicuro` confermato aperto.
4. Una segnalazione che **riapre una decisione** non è un risultato: va come proposta etichettata (`Riapre la decisione: D-NNN`), vedi [context-management.md](context-management.md).

## Costi

Sonnet, sola lettura, un perimetro limitato dal diff: costa poco rispetto a un worker che rifà il lavoro due checkpoint dopo. Se il diff supera ~1500 righe di codice, il parent lo divide per cartella e lancia più revisori con perimetri disgiunti.

## Critico dei dettagli (asset importanti, a gate verdi)

Non è il revisore del diff: guarda **il modello**, non il codice. Lanciato fresco (senza il lavoro dell'autore) quando i gate di un asset sono verdi e c'è tempo ([asset-contract.md](asset-contract.md), "Accettazione", punto 4). Pacchetto di revisione: tutte le viste (fronte, retro, lati, **dall'alto**, tre quarti), i primi piani dei pezzi piccoli (maniglie, giunti, volante, ruote, impugnature), il riferimento accanto, le misure del progetto. Risposta: difetti `critico` / `maggiore` / `minore` con vista e pezzo, e un voto da 1 a 10. Si correggono critici e maggiori e si rilancia con un critico nuovo finché il voto è almeno 8 o finisce il tempo.
