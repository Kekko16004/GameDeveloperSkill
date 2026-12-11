# Un numero, un posto (dati di progetto)

Ispirato al metodo "design as data" di mango-gamedev (MIT, [docs/PROVENANCE.md](../PROVENANCE.md)). Un numero scritto due volte (nel modello e nel codice, nella spec e nel test, nello script e nella UI) prima o poi diverge, e un test può verificare solo ciò che è scritto una volta.

## La regola

Ogni misura, soglia, tempo, costo e bilanciamento del gioco vive **in un solo file di dati** (spec JSON, blueprint, `.gds/art/world/*.json`, tabella di bilanciamento, preset di lookdev). Gli script, i modelli, le scene, la UI e i test **leggono** da lì e non scrivono numeri propri. Quando qualcosa deve cambiare, cambia prima il dato.

- Un test di coerenza fallisce quando due posti dicono cose diverse (la UI mostra 30, la tabella dice 25; il collider del modello non è quello della spec). Un valore che la UI o un modello deve conoscere si **genera** dal dato con uno script, mai a mano.
- `Tools/<asset>_build.py` e i `.forma` di NModeller non hanno misure proprie: leggono quelle della spec dell'asset ([hero-procedural.md](hero-procedural.md), [nmodeller.md](nmodeller.md)). Un numero copiato a mano dentro lo script di un modello è un secondo progetto che deriva.
- Un asset ha **una** spec: si estende lì, non in un secondo file. Due file per la stessa cosa danno due forme che nessun test confronta.

## Da dove viene ogni valore

Nel dato (file `origin` del progetto: «etichetta: fonte», formato di master-modeller, controllato da `design_check.py`), una di queste etichette per ogni numero:

| Etichetta | Significato |
|---|---|
| `measured` | preso da una cosa reale o dal kit (la fonte segue l'etichetta) |
| `decided` | scelta del proprietario, con l'ID di `DECISIONI.md` |
| `art` | scelta di stile del reference board |
| `verify` | stima da controllare, non ancora una prova |
| `arbitrary` | libero: sta nella lista `arbitrary` del file |

Un valore senza etichetta e fuori da `arbitrary` è un numero di cui nessuno sa se si può cambiare: il revisore ([review.md](review.md)) lo segnala.

## Cose che si muovono, famiglie

- Una cosa che **si muove** (porta, ascensore, arma, veicolo) si progetta perché funzioni: per ogni giunto asse e corsa, cosa lo muove, i limiti; test che niente collida a fine corsa e che resti in equilibrio dove serve.
- Una **famiglia** (sedie, porte, casse, armi dello stesso tipo) è **un** progetto con parametri e un elenco di varianti: le varianti condividono ciò che la mano tocca e lo stile, e si distinguono a colpo d'occhio dalla distanza di gioco. Venti varianti di un buon progetto valgono più di venti progetti.
- Un numero che il gioco richiede e la realtà non dà (la velocità massima di una nave inventata) si scrive **una volta**, come tale, e ogni cosa dello stesso tipo lo usa.

## Dove si controlla

Contratto dei worker `systems`, `hero-asset`, `level-build`: i numeri vengono dalla spec. Il revisore cieco controlla il diff cercando numeri scritti a mano dove esiste un dato ([review.md](review.md), punto 1). Una soglia di test che serve a un test è ammessa se dice da dove viene.
