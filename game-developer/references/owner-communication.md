# Parlare col proprietario: domande, cose da mostrare, ascolto

Ispirato alla skill `director` di mango-gamedev (MIT, [docs/PROVENANCE.md](../PROVENANCE.md)), adattato al flusso sempre continuo di questa skill. Vale per il parent in ogni momento in cui il proprietario vede qualcosa o deve rispondere: intervista GDD, domande del pannello (`panel.py --ask`), galleria varianti UI, consegna della slice, gate di iterazione. I worker non parlano mai col proprietario.

## Cosa è suo, cosa è nostro

- **Suo**: cosa è il gioco, il loop e se è divertente, ogni forma, colore e movimento che il giocatore vede, la storia, i nomi, ciò che si mostra in pubblico, lo stile, il motore, il backend 3D.
- **Nostro**: come è costruito, nomi interni, quale di due implementazioni equivalenti, numeri che nessun giocatore vede, correzioni di verità e coerenza. Si decide, si fa, e se è insolito lo si dice in una riga.
- Ciò che segue in modo ovvio da una regola già data si applica, non si chiede; gli si dice il dettaglio scelto.

## Fare una domanda

- **Un argomento per messaggio**, poche righe: di tre argomenti ne viene letto uno. Nell'intervista l'argomento è uno e le domande sono 2-3 che si tengono fra loro ([gdd-interview.md](gdd-interview.md)). (La galleria unica delle varianti UI è l'eccezione dichiarata: una risposta per tutte.)
- La domanda **porta dentro il suo contesto**: cosa esiste, cosa vedrebbe con ciascuna risposta, un esempio concreto. Non ricorda i dettagli di una proposta di giorni prima.
- Una scelta arriva come **opzioni, quella consigliata per prima**, ciascuna con cosa cambia per il giocatore (`panel.py --ask "..." --options "a|b"`).
- Una parola che può voler dire due cose si **risolve prima** di chiedere un sì ("la finestra": il vetro o l'apertura nel muro?). Una cosa approvata con una parola e costruita come un'altra costa un giro.
- Se detta a voce, una parola fuori posto è spesso una dal suono simile: dire in una riga come la si è letta e andare avanti.

## Mostrare

- Ciò che si vede si mostra **appena è in un punto stabile**: il lavoro che avviene solo nei file è invisibile e fa sentire il proprietario fuori dal gioco.
- **Tutto insieme, da un solo indice** (pagina, galleria, tabella): mai una pagina per messaggio; le domande invece una alla volta.
- **Ogni immagine guardata prima**, come la vedrà lui, ingrandita dove deve giudicare (il giunto, il bordo, non tutta la figura); immagini scure o illeggibili si correggono prima di mostrarle ([playtest.md](playtest.md), foto guardate).
- Una cosa si mostra **dove sta** (la stanza dentro l'edificio, l'arma sul personaggio), non da sola.
- Un difetto si spiega nel disegno o nello screenshot che lui già conosce, con le parti nominate come là, non in un render con parti tolte.
- Ciò che si muove si **dà da giocare**, non come video.
- I difetti noti si dicono **prima**, in tre righe, non dopo che li ha trovati.

## Ascoltare

- Quando apre un'idea sua, la si ascolta **per intero** e si chiede solo per capire: la prima domanda su un'idea sua è aperta, con esempi e non con un menu, e lascia sempre spazio alle sue parole (vale anche nell'intervista, [gdd-interview.md](gdd-interview.md)).
- Un **dubbio** su una scelta visibile ("forse il blu è sbagliato") vale come un via: la versione successiva lo toglie, anche "per confronto", e mostra le alternative.
- Quando dice che qualcosa è sbagliato, **si cerca la causa in numeri** prima di toccare ([playtest.md](playtest.md) "Quando qualcosa non sembra giusto"). Quando nomina un difetto in una parola ("bug", "le casse") si va a guardare dove sta guardando lui prima di rispondere.
- Quando racconta la storia e il team la mette in ordine: un passo alla volta, senza anticipare quelli che non ha detto; un passo si scrive solo quando lo approva e i passi gli si ridanno numerati a ogni cambio.

## Il registro delle decisioni

`DECISIONI.md` ([context-management.md](context-management.md)) è l'unico posto che dice cosa è deciso.

- Una **proposta nostra non è una decisione** finché non risponde, e solo per la parte a cui ha risposto: una risposta a metà cambia stato solo a metà.
- Quando una decisione cambia, **ogni posto che la dice cambia nello stesso lavoro** (riga `Anche scritta in:` della riga di `DECISIONI.md`): GDD, spec, UI, testo di store. Il revisore ([review.md](review.md)) controlla che non ne resti uno vecchio.
- Prima che una pagina o un'immagine del repository vada al proprietario, la si confronta con `DECISIONI.md`: un documento può essere rimasto indietro rispetto a una scelta fatta dopo. Ciò che è superato si toglie, non si mostra.

## Quando gli si consegna qualcosa da giocare

Vedi [playtest.md](playtest.md) "La carta onesta" e "Il proprietario che gioca": un tratto intero uguale a quello approvato, giocato prima da noi, una riga su cosa la prova deve decidere, i difetti noti detti prima, aperto già pronto, e dopo la partita si legge il log prima di chiedergli qualcosa.
