# Il movimento prima del livello (scene chiave)

Ispirato alla skill `scene` di mango-gamedev (MIT, [docs/PROVENANCE.md](../PROVENANCE.md)). Il passo che decide se un tratto di gioco è fluido e piacevole viene **prima** di ogni dettaglio, e costa minuti su una pagina dove nel motore costerebbe ore.

Si fa per le **scene chiave**: l'apertura, ogni set piece, ogni scena con personaggi che parlano, ogni tratto che il GDD descrive come un momento. Il resto dei livelli parte dal blueprint come sempre ([level-builder.md](level-builder.md)).

## La pagina

Un file `.gds/art/movement/<scena>.md` (testo; con un disegno 2D se aiuta) scritto dal level designer **prima** del blueprint:

1. **Pianta o tracciato** con la via segnata (anche solo come tabella di punti con quote: da dove entra il giocatore, per dove passa, dove esce, dove il gioco riparte).
2. **Linea del tempo**: per ogni tratto, quanto dura, cosa il giocatore vede cambiare, cosa sente, cosa fa e con quale controllo, dove finisce e in cosa continua. Una scena raccontata come momento è un tratto di un movimento che non si ferma: tra due scene non c'è taglio, a meno che il gioco ne abbia uno.
3. **Fallimento**: dove si può fallire, cosa succede, da quale punto si riparte. Se il gioco non ha fallimento (un costruttore, un giocattolo), cosa lo sostituisce: il risultato che il giocatore vede e porta via.
4. **Personaggi che parlano**: mai "due persone che parlano". Dove sta ciascuno e cosa sta facendo, da dove arriva chi arriva, ogni battuta sulla linea del tempo con il suo gesto.
5. **Controlli nuovi**: ogni controllo usato qui per la prima volta si mostra a schermo quando serve (il testo/icona e il momento).
6. **Nomi**: ogni cosa ha un solo nome chiaro nella pagina e nel brief; una parola che può voler dire due cose si risolve prima ([owner-communication.md](owner-communication.md)).

## Chi la approva

- Apertura e set piece: la pagina va nella **domanda unica** al proprietario insieme alle gallerie UI (una sola sosta, [workers.md](workers.md) "Scheduler a ondate", punto 6); il blueprint di quella scena parte dopo la risposta, il resto del lavoro continua intanto.
- Le altre scene chiave: la pagina la controlla il revisore cieco ([review.md](review.md)) contro `DECISIONI.md` e GDD; nessuna sosta.

## Dopo la costruzione

- Il blueprint si scrive **dalla pagina**, le cose usate hanno la loro spec prima ([single-source.md](single-source.md)); le cose che mancano si elencano e diventano task.
- Il tratto si cammina come lo percorre il giocatore (lungo il tracciato segnato, non in linea retta); il tratto prima arriva lì e il tratto dopo parte da lì senza comandi di servizio.
- **Un frame preso mentre si gioca**, accanto all'immagine approvata o al reference board: figure in posa non sono il gioco, e una scena può essere bella da ferma e sbagliata in gioco.
- Ordine di lettura, luci, camera e replay con tre momenti: [staging.md](staging.md).
- La scena è finita quando: si gioca dentro la scena approvata e il frame del gioco è lo stesso posto; succede tutto ciò che la pagina dice, coi suoi suoni; ci si arriva e si prosegue senza comandi né tagli; i controlli sono detti quando servono; il fallimento (o ciò che lo sostituisce) avviene dove la pagina dice; è stata giocata nel gioco, il frame time non è peggiorato, i test passano.
