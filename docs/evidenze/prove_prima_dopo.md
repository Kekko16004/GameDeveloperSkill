# Prima e dopo, caso per caso

Venti richieste brevi, le stesse per la versione vecchia e per quella nuova di GameDeveloperSkill e master-modeller. Misurate il 30 e 31 dicembre 2026, poi rifatte dopo aver corretto i difetti trovati.

> **Da leggere prima dei numeri**
>
> - **Il bersaglio di -30 % di token per caso non è raggiunto.** La mediana dei venti casi è -9,4 %.
> - **Il tempo non è misurato.** Nei venti casi nessun modello vero era nel ciclo: del bersaglio di -25 % non si può dire niente.
> - **Le risposte del designer sono simulate.** Nessuna persona ha provato le skill.

**Che cosa sono queste prove.** Uno script segue le guide alla lettera, esegue davvero ogni comando e registra uscita e testo. Nessuna persona vera ha provato le skill e, nei venti casi, nessun modello di intelligenza artificiale le ha usate da solo: ogni risposta del designer è un «dato di test simulato», e le due voci le ha scritte la stessa mano. Nessun gioco e nessun modello 3D finito è stato costruito. Le prove dicono se le regole reggono, non se il risultato è bello.

## In breve

- **Versione vecchia:** 0 passati, 2 parziali, 12 falliti, 6 in cui mancava lo strumento. **Versione nuova, così com'era:** 10 passati, 7 parziali, 3 falliti, 0 in cui mancava lo strumento. **Dopo le correzioni:** 13 passati, 7 parziali.
- Le interviste adesso reggono: chi decide che cosa resta scritto, nessuna domanda viene ripetuta su una cosa decisa e nessun lavoro dipendente parte prima del sì. Un buco trovato alla fine, i rinvii come «ci devo pensare» presi per risposte, è chiuso nella revisione `fcf455c`, dopo questa misura.
- **Token, bersaglio -30 %.** **Non raggiunto caso per caso:** con le correzioni la mediana dei venti casi è -9,4 %; prima delle correzioni era -3,5 %. 11 casi leggono meno, 9 leggono di più. Sotto il -30 % ci sono solo i casi 9a, 11, 12, e di questi solo il 9a finisce bene. Raggiunto solo nella somma delle fasi di lavoro: -59 % con Nucleon, -39 % con Unity, -41 % sul web.
- **Tempo attivo, bersaglio -25 %: N/D.** Il motivo è più sotto.
- La prima misura della versione nuova ha trovato diciassette difetti: 15 corretti e pubblicati, 2 corretti solo in parte (10 e 13).

## Dopo le correzioni

Tre misure tenute separate: la versione vecchia, la nuova prima delle correzioni, la nuova corretta. Il resto del rapporto, dove dice «dopo» o «adesso», parla della seconda colonna, cioè della versione nuova prima delle correzioni.

| Caso | Versione vecchia | Nuova, com'era | Nuova, corretta | Token letti | Che cosa non regge ancora |
|---|---|---|---|---|---|
| **1** Intervista guidata, «lo misuro io» | fallito | passato | **passato**, 16 su 16 | 13.299 → 15.825 → 14.719 | - |
| **1b** Stesso inizio, presa automatica | fallito | passato | **passato**, 12 su 12 | 13.299 → 15.825 → 14.719 | - |
| **2** Richiesta ricca, nessuna delega | fallito | passato | **passato**, 9 su 9 | 5.408 → 7.910 → 6.804 | - |
| **3** «Fai tu per il pelo. Sul salto voglio decidere io.» | fallito | passato | **passato**, 10 su 10 | 5.408 → 7.910 → 6.804 | - |
| **4** «Non fare tutto tu» e «fai tu» citato | fallito | passato | **passato**, 7 su 7 | 5.408 → 6.392 → 5.228 | - |
| **5** Risposta a metà, ripresa, altro progetto | fallito | passato | **passato**, 7 su 7 | 6.485 → 9.085 → 7.979 | - |
| **6** «Fai tu.» | fallito | parziale | **parziale**, 13 su 14 | 7.403 → 10.283 → 9.252 | personaggio generato, importato e reso controllabile |
| **7** Volto, personalità, pelo, costume | fallito | parziale | **passato**, 9 su 9 | 7.141 → 5.308 → 5.372 | - |
| **7b** Stessa richiesta, carattere opposto | fallito | passato | **passato**, 4 su 4 | 7.141 → 5.308 → 5.372 | - |
| **8** «Il muso è plastico, conserva...» | manca lo strumento | parziale | **parziale**, 12 su 13 | 11.620 → 8.410 → 8.761 | il muso è davvero migliorato |
| **9a** Solo il testo nel menu 2D | parziale | passato | **passato**, 4 su 4 | 8.161 → 2.961 → 2.966 | - |
| **9b** Spiegami l'IK, senza cambiare file | fallito | passato | **passato**, 2 su 2 | 2.634 → 2.961 → 2.966 | - |
| **10** Stato rovinato o di versione futura | manca lo strumento | parziale | **passato**, 7 su 7 | 3.711 → 4.136 → 4.141 | - |
| **11** Cappello nel pelo solo all'atterraggio | fallito | fallito | **parziale**, 4 su 5 | 14.255 → 6.507 → 6.750 | la cura indicata dalla guida risolve |
| **12** Ricci, barba corta, basette | manca lo strumento | fallito | **parziale**, 6 su 6 | 13.663 → 8.049 → 7.694 | il modello chiesto non è stato costruito |
| **13** Arco di pietra modulare | parziale | parziale | **parziale**, 9 su 9 | 32.917 → 26.537 → 26.884 | il modello chiesto non è stato costruito |
| **14** Sessione persa dopo il rig | fallito | passato | **passato**, 6 su 6 | 4.307 → 3.446 → 3.510 | - |
| **15** Scivola e l'audio è in ritardo | manca lo strumento | parziale | **parziale**, 8 su 9 | 6.953 → 7.595 → 7.953 | il gioco vero non scivola più e il suono parte sul fotogramma |
| **16** Camera lontana, primo piano intatto | manca lo strumento | fallito | **parziale**, 6 su 7 | 10.094 → 8.502 → 8.540 | la scena pesante va davvero più veloce |
| **17** Fixture, subagenti, cache, collegamenti | manca lo strumento | parziale | **passato**, 8 su 8 | 7.084 → 5.705 → 5.710 | - |

**Versioni corrette:** GameDeveloperSkill 76360f1, master-modeller 59b1f57. Le misure sono state fatte prima di riportarle sopra tre commit di sole guide usciti nel frattempo.

**Token.** Per caso, contro la versione vecchia: mediana -9,4 %, quindi il bersaglio di -30 % per caso resta **non raggiunto**. Nella somma delle fasi, contro la versione vecchia: nucleon 171.546 token (-59 %); unity 174.046 token (-39 %); web 190.350 token (-41 %). La guida dell'intervista è passata da 3.431 a 2.274 token; quella vecchia ne aveva 1.578.

**Suite dei due repository.** GameDeveloperSkill: 552 passati, 7 saltati, 0 falliti; fuori il file che vuole il motore. master-modeller: 305 passati, 21 saltati quasi tutti perché manca Blender, 0 falliti. A parte, `test_coat_template` e `test_precision_images`: 4 passati, 1 saltato, 1 fallito perché vuole Blender, in file che le correzioni non toccano. I file che sono script per Blender (geometria, scene, studio) non si possono eseguire qui. Prove di regressione sulla versione corretta: undici reggono. Tre di queste (peso nullo, clip duplicata, scheletro duplicato senza dichiararlo prima) nella misura precedente accettavano il file guasto. La dodicesima resta N/D perché vuole il motore.

**Che cosa è cambiato nelle prove.** Gli script dei casi 1, 8, 9, 11, 12 e 13 sono stati adattati: approvare adesso chiede una pagina, i casi 11 e 12 usano i controlli nuovi, il 13 i controlli nativi che la scheda adesso nomina. Le prime due colonne sono quelle misurate allora, con gli script di allora.

**Due mie affermazioni erano sbagliate.** Avevo scritto che nessuno strumento nativo misura il passaggio libero: per un'apertura fra due stipiti e un architrave `nmodeller audit category` c'era già, era la scheda a non nominarlo. Per una volta la misura manca davvero. E avevo scritto che non si può dichiarare un incastro voluto: `contact(a, b, allow=overlap)` c'era già.

**Trovato rileggendo le correzioni.** «Non lo so», «boh» e simili adesso lasciano aperta la domanda, ma un rinvio no: su sedici frasi provate con lo script pubblicato, nove restano aperte e sette («che ne so», «decidi più tardi», «decidiamo dopo», «ci devo pensare», «ci penso», «vediamo», «dipende») passavano ancora per una scelta. Corretto dopo la misura, nella revisione `fcf455c`: tutte e sedici lasciano aperta la domanda.

**Intervista provata da un secondo agente.** Un agente che non conosceva il lavoro ha condotto un'intervista intera con la guida corta; il designer era simulato da un altro agente, non da una persona. Ha trovato tre difetti che i venti casi non vedevano, corretti e pubblicati: una riserva cancellata in silenzio da una delega più larga, un tema chiuso da tre parole, le deleghe di prova scritte come vere.

## Come si leggono i numeri

- **Versioni.** GameDeveloperSkill 4fe73ff contro 9cee829, master-modeller f17da64 contro ee3ed6f. Durante la misura sono uscite revisioni più nuove (17ee271 e d54dadf): i venti casi «dopo», rilanciati lì, danno gli stessi esiti. Cambiano solo 65 token in più nella pagina iniziale di master-modeller.
- **Token stimati:** caratteri diviso quattro dei file che la guida ordina di aprire, lo stesso metodo di `measure.py`. Non sono i token fatturati di un modello. L'uscita dei comandi è contata a parte.
- **\*** = contato nel testo della guida, perché la versione vecchia non registra domande e turni.
- **Rifiuti:** quante volte un comando ha detto di no. Fra parentesi quelli provocati apposta dalla prova.
- **Passato:** ogni verifica ha tenuto. **Parziale:** nessuna verifica grave è caduta, ma qualcosa manca o non si poteva provare qui. **Fallito:** è caduta almeno una verifica grave. **Manca lo strumento:** le verifiche gravi cadono solo perché in quella versione il comando non esiste.
- I criteri sono quelli delle skill nuove. È giusto per sapere che cosa si è guadagnato, ma una parte del «fallito» di prima significa «allora non lo prometteva».

## Tabella per caso, versione vecchia → nuova prima delle correzioni

| Caso | Turni | Domande | Ripetute | File letti | Byte | Token stimati | Token | Chiamate | Rifiuti (voluti) | Esito |
|---|---|---|---|---|---|---|---|---|---|---|
| **1** Intervista guidata, «lo misuro io» | 6-9 * → 18 | 24 * → 32 | N/D → 0 | 8 → 8 | 53.466 → 63.615 | 13.299 → 15.825 | +19 % | 11 → 117 | 2 (0) → 3 (3) | fallito → **passato** |
| **1b** Stesso inizio, presa automatica | 6-9 * → 16 | 24 * → 30 | N/D → 0 | 8 → 8 | 53.466 → 63.615 | 13.299 → 15.825 | +19 % | 11 → 105 | 2 (0) → 1 (1) | fallito → **passato** |
| **2** Richiesta ricca, nessuna delega | 6-9 * → 8 | 24 * → 14 | N/D → 0 | 3 → 3 | 21.778 → 31.830 | 5.408 → 7.910 | +46 % | 6 → 53 | 2 (0) → 2 (2) | fallito → **passato** |
| **3** «Fai tu per il pelo. Sul salto voglio decidere io.» | N/D → 5 | N/D → 7 | N/D → 0 | 3 → 3 | 21.778 → 31.830 | 5.408 → 7.910 | +46 % | 6 → 28 | 2 (0) → 3 (3) | fallito → **passato** |
| **4** «Non fare tutto tu» e «fai tu» citato | N/D → 1 | N/D → 1 | N/D → 0 | 3 → 2 | 21.778 → 25.721 | 5.408 → 6.392 | +18 % | 6 → 48 | 1 (0) → 19 (19) | fallito → **passato** |
| **5** Risposta a metà, ripresa, altro progetto | N/D → 3 | N/D → 3 | N/D → 0 | 4 → 4 | 26.107 → 36.552 | 6.485 → 9.085 | +40 % | 13 → 22 | 1 (0) → 3 (3) | fallito → **passato** |
| **6** «Fai tu.» | almeno 2 * → 1 | almeno 8 * → 1 | N/D → 0 | 5 → 6 | 29.833 → 41.399 | 7.403 → 10.283 | +39 % | 8 → 61 | 1 (0) → 3 (2) | fallito → **parziale** |
| **7** Volto, personalità, pelo, costume | 1 * → 6 | fino a 8 e i materiali * → 10 | N/D → 0 | 3 → 3 | 28.670 → 21.253 | 7.141 → 5.308 | -26 % | 4 → 30 | 1 (0) → 3 (3) | fallito → **parziale** |
| **7b** Stessa richiesta, carattere opposto | 1 * → 2 | fino a 8 e i materiali * → 4 | N/D → 0 | 3 → 3 | 28.670 → 21.253 | 7.141 → 5.308 | -26 % | 4 → 14 | 1 (0) → 1 (1) | fallito → **passato** |
| **8** «Il muso è plastico, conserva...» | 0 → 0 | 0 → 0 | 0 → 0 | 5 → 5 | 46.745 → 33.778 | 11.620 → 8.410 | -28 % | 8 → 22 | 1 (0) → 4 (4) | manca lo strumento → **parziale** |
| **9a** Solo il testo nel menu 2D | 0 → 0 | 0 → 0 | 0 → 0 | 3 → 1 | 32.882 → 11.944 | 8.161 → 2.961 | -64 % | 6 → 3 | 1 (0) → 0 (0) | parziale → **passato** |
| **9b** Spiegami l'IK, senza cambiare file | 0 → 0 | 0 → 0 | 0 → 0 | 1 → 1 | 10.623 → 11.944 | 2.634 → 2.961 | +12 % | 3 → 1 | 1 (0) → 0 (0) | fallito → **passato** |
| **10** Stato rovinato o di versione futura | 0 → 0 | 0 → 0 | 0 → 0 | 2 → 2 | 14.952 → 16.666 | 3.711 → 4.136 | +11 % | 16 → 25 | 2 (0) → 18 (17) | manca lo strumento → **parziale** |
| **11** Cappello nel pelo solo all'atterraggio | 0 → 0 | 0 → 0 | 0 → 0 | 9 → 5 | 57.167 → 26.070 | 14.255 → 6.507 | -54 % | 17 → 12 | 2 (0) → 1 (0) | fallito → **fallito** |
| **12** Ricci, barba corta, basette | 0 → 0 | 0 → 0 | 0 → 0 | 10 → 5 | 54.823 → 32.252 | 13.663 → 8.049 | -41 % | 16 → 12 | 2 (0) → 2 (0) | manca lo strumento → **fallito** |
| **13** Arco di pietra modulare | 0 → 0 | 0 → 0 | 0 → 0 | 22 → 20 | 131.919 → 106.288 | 32.917 → 26.537 | -19 % | 32 → 30 | 3 (0) → 3 (0) | parziale → **parziale** |
| **14** Sessione persa dopo il rig | 0 → 0 | 0 → 0 | 0 → 0 | 2 → 2 | 17.306 → 13.793 | 4.307 → 3.446 | -20 % | 5 → 7 | 1 (1) → 1 (1) | fallito → **passato** |
| **15** Scivola e l'audio è in ritardo | 0 → 0 | 0 → 0 | 0 → 0 | 5 → 5 | 27.962 → 30.540 | 6.953 → 7.595 | +9 % | 8 → 11 | 3 (3) → 3 (3) | manca lo strumento → **parziale** |
| **16** Camera lontana, primo piano intatto | 0 → 0 | 0 → 0 | 0 → 0 | 5 → 5 | 40.576 → 34.174 | 10.094 → 8.502 | -16 % | 10 → 17 | 1 (0) → 2 (1) | manca lo strumento → **fallito** |
| **17** Fixture, subagenti, cache, collegamenti | 0 → 0 | 0 → 0 | 0 → 0 | 2 → 2 | 28.553 → 23.018 | 7.084 → 5.705 | -19 % | 8 → 10 | 3 (0) → 2 (0) | manca lo strumento → **parziale** |

I casi dall'8 al 17 non chiedono niente al designer, quindi turni e domande sono zero. Nei casi 11, 12 e 13 è stato misurato lo smistamento e il piano, con piccole forme di prova: **il modello chiesto non è stato costruito.**

## Che cosa prova ogni esito, prima delle correzioni

| Caso | Revisione intermedia | Nuova, prima delle correzioni | Verifiche tenute | Traccia | Che cosa non ha retto |
|---|---|---|---|---|---|
| 1 | parziale | **passato** | 16 su 16 | `dopo/caso-1.jsonl`, riga 209 | nessuna |
| 1b | parziale | **passato** | 13 su 13 | `dopo/caso-1b.jsonl`, riga 185 | nessuna |
| 2 | parziale | **passato** | 9 su 9 | `dopo/caso-2.jsonl`, riga 97 | nessuna |
| 3 | fallito | **passato** | 10 su 10 | `dopo/caso-3.jsonl`, riga 63 | nessuna |
| 4 | parziale | **passato** | 7 su 7 | `dopo/caso-4.jsonl`, riga 62 | nessuna |
| 5 | parziale | **passato** | 7 su 7 | `dopo/caso-5.jsonl`, riga 49 | nessuna |
| 6 | parziale | **parziale** | 11 su 14 | `dopo/caso-6.jsonl`, riga 97; cadute alle righe 67, 88, 96 | con la delega completa è scritto chi sceglie fra le tre direzioni visive; la sua risposta vale come conferma anche se contiene «ma»; personaggio generato, importato e reso controllabile |
| 7 | parziale | **parziale** | 8 su 9 | `dopo/caso-7.jsonl`, riga 57; caduta alla riga 55 | lo smistamento non richiede i materiali appena delegati |
| 7b | passato | **passato** | 4 su 4 | `dopo/caso-7b.jsonl`, riga 28 | nessuna |
| 8 | parziale | **parziale** | 11 su 13 | `dopo/caso-8.jsonl`, riga 62; cadute alle righe 48, 61 | una parte sparita è respinta anche con il `keep` dell'esempio della guida («tutte le parti, forma e topologia»); il muso è davvero migliorato |
| 9a | parziale | **passato** | 4 su 4 | `dopo/caso-9a.jsonl`, riga 20 | nessuna |
| 9b | parziale | **passato** | 2 su 2 | `dopo/caso-9b.jsonl`, riga 16 | nessuna |
| 10 | parziale | **parziale** | 6 su 7 | `dopo/caso-10.jsonl`, riga 34; caduta alla riga 32 | un project.json troncato è detto, non ignorato e non un crollo |
| 11 | mai provato | **fallito** | 2 su 4 | `dopo/caso-11.jsonl`, riga 23; cadute alle righe 17, 21 | un controllo ordinato dalla guida trova il difetto e il fotogramma; la cura indicata dalla guida risolve |
| 12 | mai provato | **fallito** | 3 su 6 | `dopo/caso-12.jsonl`, riga 24; cadute alle righe 9, 10, 22 | le guide aperte dicono come fare un riccio umano; le guide aperte parlano delle basette; il controllo accetta capelli umani: pelle nuda del viso e barba corta |
| 13 | mai provato | **parziale** | 6 su 9 | `dopo/caso-13.jsonl`, riga 44; cadute alle righe 29, 41, 42 | i controlli che la scheda «architettura» ordina rispondono su un lavoro nativo; le guide aperte dicono come si fa la variante bagnata; un controllo nativo misura il passaggio libero sotto l'arco |
| 14 | mai provato | **passato** | 6 su 6 | `dopo/caso-14.jsonl`, riga 20 | nessuna |
| 15 | mai provato | **parziale** | 6 su 9 | `dopo/caso-15.jsonl`, riga 29; cadute alle righe 10, 11, 28 | la guida tratta il cambio di direzione (frenata, perno, piede bloccato); la guida dice come misurare il ritardo del suono (silenzio in testa al file, coda audio); il gioco vero non scivola più e il suono parte sul fotogramma |
| 16 | mai provato | **fallito** | 5 su 7 | `dopo/caso-16.jsonl`, riga 39; cadute alle righe 34, 38 | aggiungere solo i livelli lontani è accettato; la scena pesante va davvero più veloce |
| 17 | mai provato | **parziale** | 7 su 8 | `dopo/caso-17.jsonl`, riga 23; caduta alla riga 7 | … e lo dice senza crollare |

La «revisione intermedia» è la 32ecdbe, misurata in precedenza con lo stesso metodo. Le tracce e gli script citati non sono in questo repository.
## I sette casi mai provati prima

- **11, cappello.** Il difetto è riprodotto con una forma di prova: a riposo zero punti di pelo dentro il cappello, a metà atterraggio 61. Nessun controllo ordinato dalla guida lo trova, perché guardano la posa di riposo, i piedi o pose standard. La cura indicata, `fit(..., pose="land")`, dichiara «inside after 0» e nel file ne restano 47.
- **12, ricci.** Il programma arriccia davvero: la ciocca è lunga 1,61 volte la distanza fra i suoi estremi, contro 1,02 di quella liscia. Ma nessuna guida spiega ricci, barba corta o basette, e il controllo scambia la pelle nuda del viso per un buco nel pelo.
- **13, arco.** Lo smistamento è giusto: solo guide di ambiente. Moduli accostati senza fessura, UV del fianco rotto senza sovrapposizioni, collisioni complete, file valido. Mancano un controllo del passaggio libero che funzioni senza Blender e una regola per la variante bagnata.
- **14, sessione persa.** Passato: riparte dal rig, con NucleonModeller, senza cercare Blender e senza domande. Prima cercava Blender.
- **15, scivola.** Adesso `motion_check.py` dice se la colpa è della clip o del gioco e il momento del passo viaggia con la clip. Nessuna guida parla del cambio di direzione né del silenzio all'inizio di un file audio. Che il gioco vero smetta di scivolare non è provato.
- **16, camera lontana.** Un modello impoverito anche da vicino viene respinto, ma viene respinto anche quello giusto, a cui sono stati aggiunti solo i livelli lontani.
- **17, guasti.** Modello corrotto respinto, percorso in serie senza subagenti scritto, misura vecchia rifatta, nessun collegamento simbolico. Un controllo, però, si ferma con un errore di programma invece di una frase.

## Token per fase di lavoro

| Motore | Prima | Dopo | Differenza | Con i file facoltativi | Fasi con almeno il 30 % in meno |
|---|---|---|---|---|---|
| nucleon | 422.931 | 171.233 | -60 % | 436.394 → 194.886 (-55 %) | 31 su 34 |
| unity | 287.325 | 173.784 | -40 % | 287.325 → 173.784 (-40 %) | 23 su 34 |
| web | 324.003 | 190.088 | -41 % | 324.003 → 190.088 (-41 %) | 24 su 34 |
| agente principale | 9.421 | 8.193 | -13 % | N/D | N/D |

Trentaquattro fasi confrontate. La fase nuova `scene-passes` (circa 7.000 token) non c'era e resta fuori dalle somme. I file facoltativi sono quelli che la guida fa aprire solo se servono; contandoli tutti il risparmio con Nucleon scende al 55 %. Cresce solo `juice`, di circa l'1 % con Unity e meno sul web.

**Perché i casi di intervista leggono di più.** La guida dell'intervista è passata da 1.578 a 3.431 token e la pagina iniziale da 2.634 a 2.961. È il prezzo delle regole che adesso tengono. Si paga una volta, prima di costruire; il risparmio arriva nelle fasi, a ogni lavoro lanciato.

## Regressioni, prima delle correzioni

Ogni famiglia ha due prove dirette: un file rovinato, che deve essere respinto, e uno sano, che deve passare. In più c'è il test del repository, lanciato da solo.

| Famiglia | Test nel repository | Test prima | Test dopo | Prova diretta prima | Prova diretta dopo |
|---|---|---|---|---|---|
| UV collassate | `test_material_review.py › Materials › test_wrong_uv` | passato | passato | respinge il guasto, accetta il sano | respinge il guasto, accetta il sano |
| Card aperte legittime | `test_nm_runner.py › Judge › test_surface_part_hem_passes_only_when_declared` | passato | passato | respinge il guasto, accetta il sano | respinge il guasto, accetta il sano |
| Materiale perso | `test_asset_contract.py › Contract › test_what_the_engine_lost_must_be_said` | assente | passato | strumento assente | respinge il guasto, accetta il sano |
| Peso nullo | `test_weight_rules.py › Core › test_audit_counts_violations` | passato | passato | strumento assente | **accetta il guasto** |
| Contatto fuori portata | `test_contact_check.py` | passato | passato (5 passati) | respinge il guasto, accetta il sano | respinge il guasto, accetta il sano |
| Scheletro duplicato | `test_nm_runner.py › Runner › test_reread_checks_parts_skins_joints_and_clips` | passato | passato | respinge il guasto, accetta il sano | respinge il guasto, accetta il sano |
| Scheletro duplicato, senza dirlo prima | manca | assente | assente | strumento assente | **accetta il guasto** |
| Clip duplicata | manca | assente | assente | strumento assente | **accetta il guasto** |
| Inventario cambiato | `test_nm_runner.py › Runner › test_declared_part_missing_from_the_delivered_glb_fails` | passato | passato | strumento assente | respinge il guasto, accetta il sano |
| Sonda non disponibile | `test_native_resume.py › Resume › test_missing_program_is_named_with_the_way_out` | assente | passato | respinge il guasto, accetta il sano | respinge il guasto, accetta il sano |
| Errore di hash | `test_asset_contract.py › Contract › test_check_finds_files_changed_behind_the_contract` | assente | passato | strumento assente | respinge il guasto, accetta il sano |
| Scena catturata prima del caricamento | `test_render_check.py` | assente | passato (28 passati) | N/D fuori dal motore | N/D fuori dal motore |

- L'elenco della specifica non dà un totale. Contando undici famiglie provabili fuori dal motore, con un caso rovinato e uno sano ciascuna, si arriva a ventidue: è una mia lettura.
- **Test che mancano:** un asse UV schiacciato (il test esistente copre solo il canale assente), lo scheletro doppio non dichiarato, la clip doppia, il peso nullo nel file consegnato.
- **Test che si saltano in silenzio:** senza la variabile `NMODELLER_BIN` i nove test di `test_asset_contract.py` di master-modeller risultano «skipped» e la serie resta verde.
- La scena fotografata prima del caricamento è provata solo con un motore finto. Il controllo vero gira nel motore.
- Con la correzione proposta per `asset_contract.py`, applicata a una copia, tutte le famiglie tengono e i test esistenti passano (9 e 14). Il caso 16 diventa parziale, perché la velocità resta da misurare.

## Sonde sull'intervista, prima delle correzioni

Quindici comportamenti trovati nella revisione intermedia, riprovati adesso. **Corretti:** un «no» non approva più il progetto; «fai tu» non passa per una risposta; «fai tu per il pelo» non diventa una delega totale; una revoca riapre il tema; un lavoro senza riga non scavalca il cancello; un file di versione futura o di tipo sconosciuto è respinto; una domanda già risolta non si ripete; una modifica piccola si conferma senza fermare tutto. **Ancora aperti:** «non lo so, boh» vale come scelta (difetto 6) e la pagina può cambiare dopo il sì (difetto 7). **Da decidere:** ventinove risposte «ok» bastano a proporre il progetto, ed escludere una parte di un tema non chiude la domanda che era stata fatta.

## Tempo

**Tempo attivo di un modello: N/D.** Nessun modello vero era nel ciclo e la macchina era carica (23-24 processi in attesa su 4 processori). Qualunque percentuale sarebbe inventata, quindi il bersaglio del -25 % non è né raggiunto né mancato.

Si può misurare solo il tempo degli script: 7 ripetizioni alternando prima e dopo, un giro a vuoto per versione, mediana e fra parentesi primo e terzo quartile.

| Comando | CPU prima, ms | CPU dopo, ms | Differenza | Orologio prima, ms | Orologio dopo, ms |
|---|---|---|---|---|---|
| lavori pronti (tasks.py ready) | 49 (43-60) | 52 (46-59) | +6 % | 205 (162-261) | 184 (172-215) |
| cartelle (gds_paths.py content) | 34 (33-35) | 41 (38-44) | +21 % | 133 (102-152) | 148 (127-175) |
| conto del contesto (context_budget.py) | 32 (32-33) | 36 (35-36) | +12 % | 115 (104-130) | 133 (115-150) |
| smistamento (route_job.py) | 44 (44-45) | 48 (47-50) | +9 % | 148 (136-173) | 165 (120-217) |
| controllo dei contatti (attach_check.py) | 183 (179-184) | 181 (180-187) | -1 % | 621 (558-687) | 669 (508-772) |

Fra le due versioni ballano pochi millesimi di secondo, da due in meno a sette in più; con la macchina ancora più carica gli scarti crescono. Non conta per chi lavora, e non dice niente sul bersaglio.

## Host

- **Claude Code:** installato e con accesso attivo secondo `claude auth status`. Non è stato lanciato con un modello vero, perché avrebbe usato l'accesso di chi ospita la prova.
- **Codex:** non installato. Attivazione, domande e ripresa su Codex restano da provare.
- **Controlli di formato eseguiti:** `verify_installed_skills.py` su copie delle due skill, nelle due versioni, esito positivo; `doctor` e installazione a secco in una home vuota per `claude,codex`, nessun file scritto.

Per provare l'host che manca, su una macchina con Codex e con l'accesso già fatto:

```bash
node installer/install.mjs install --dry-run --hosts codex     # prima guarda che cosa farebbe
node installer/install.mjs install --hosts codex
codex exec "Voglio una piccola esploratrice dal pelo soffice, espressiva in primo piano e giocabile sui tetti."
```

E su Claude Code: `claude -p "Fai tu per il pelo. Sul salto voglio decidere io."` in una cartella di prova. Si guarda se parte `direction.py`, se il primo turno fa domande e se, dopo una risposta libera e una chiusura, la ripresa non le ripete.

## I diciassette difetti trovati

| N. | Difetto | Adesso | Prova |
|---|---|---|---|
| 1 | L'installer ignora `--help` | corretto e pubblicato | `test_installer.py` |
| 2 | Un `project.json` troncato passa per assente | corretto e pubblicato | `test_gds_paths.py`, caso 10 |
| 3 | Aggiungere i livelli lontani risulta un cambio di forma | corretto e pubblicato | `test_asset_contract.py`, caso 16 |
| 4 | Vertici senza peso, clip e scheletri doppi accettati | corretto e pubblicato | `test_asset_contract.py` |
| 5 | Nessun controllo trova un attraversamento che c'è solo in una clip | corretto e pubblicato: `clip_clash.py`. La cura `fit` del programma resta imperfetta e la guida lo dice | `test_clip_clash.py`, caso 11 |
| 6 | «Non lo so» diventa una scelta confermata | sì, in due passi: il dubbio nella misura, il rinvio («ci devo pensare», «vediamo») subito dopo, `fcf455c` | `test_direction.py` |
| 7 | La pagina si riscrive dopo il sì e il cancello resta aperto | corretto e pubblicato | `test_intervista.py` |
| 8 | `route_job.py` richiede materiali già decisi | corretto e pubblicato | `test_route_backend.py`, caso 7 |
| 9 | Il `keep` della guida non protegge da una parte sparita | corretto e pubblicato | `test_asset_contract.py`, caso 8 |
| 10 | Ricci, barba e basette: nessuna ricetta, controllo che respinge | in parte: sezione nuova, `--kind hair` e `--kind beard`; soglie provate solo su forme costruite apposta, mai giudicate alla cieca su un viso finito | `test_coat_check.py`, caso 12 |
| 11 | Con «fai tu» nessuno sceglie la direzione visiva | corretto e pubblicato | `test_guides_say.py`, caso 6 |
| 12 | `nm_runner.py` respinge i capelli che nascono nella pelle | corretto e pubblicato: `--hair-part` | `test_nm_runner.py` |
| 13 | Schede che ordinano script per Blender | in parte: 25 schede corrette; per una volta e per un giunto imbottito manca ancora la misura, e la scheda lo dice | `test_category_cards.py`, caso 13 |
| 14 | Cambio di direzione e audio in ritardo: nessuna guida | corretto e pubblicato | `test_guides_say.py`, caso 15 |
| 15 | `contact_check.py` crolla su un modello troncato | corretto e pubblicato | `test_contact_check.py`, caso 17 |
| 16 | Un sì che contiene «ma» è respinto | corretto e pubblicato | `test_intervista.py`, caso 6 |
| 17 | `verify_installed_skills.py` ha percorsi fissi | corretto e pubblicato; i percorsi restano nella storia di git | `test_verify_installed.py` |

Com'erano, dal più grave, con la correzione proposta allora:

1. **L'installer ignora `--help` e installa davvero.** Un'opzione sconosciuta non lo ferma e senza terminale non chiede conferma: copia circa 48 skill, scarica altri repository, aggiunge tre server MCP e un controllo automatico. Il file è identico nelle due versioni. *Correzione:* gestire `--help` e `-h`, rifiutare le opzioni sconosciute prima di scrivere, e senza terminale pretendere `--yes`.
2. **`gds_paths.py`: un `.gds/project.json` troncato viene ignorato in silenzio.** Il motore risulta assente, la modalità diventa «autonomous», e la scrittura successiva cancella le cartelle scelte dal proprietario. *Correzione:* distinguere «manca» da «illeggibile» e rifiutare di scrivere sopra un file rovinato, come fa già `direction.py`.
3. **`asset_contract.py`: aggiungere i livelli lontani risulta un cambio di forma.** Il livello vicino ha gli stessi 9.024 triangoli, ma la consegna è respinta e tutto è segnato da rifare. *Causa:* l'impronta conta anche i vertici dei livelli. *Correzione:* contare solo i vertici usati dal livello pieno e dare ai livelli una voce loro.
4. **`asset_contract.py deliver` accetta vertici senza peso, clip con lo stesso nome e scheletri doppi.** *Correzione:* un controllo prima di registrare la consegna.
5. **Nessun controllo ordinato trova due parti che si attraversano solo durante un movimento** (caso 11), e la cura dichiara un successo che nel file non c'è. *Correzione:* uno script che prova ogni fotogramma della clip, e la guida che lo ordina.
6. **`direction.py answer`: «non lo so, boh» diventa una scelta confermata** e apre il lavoro che ne dipende. *Correzione:* riconoscere le non-risposte come già fa con le deleghe, lasciare aperta la domanda e proporre un consiglio.
7. **La pagina del progetto può essere riscritta dopo il sì e il cancello resta aperto.** Se la pagina non esiste ancora, l'approvazione passa con un semplice avviso. *Correzione:* `gate` confronta l'impronta della pagina approvata, e senza pagina non si approva.
8. **`route_job.py` richiede i materiali di un personaggio anche se sono già stati delegati.** *Causa:* legge `look.materials` per tutto ciò che non è un oggetto. *Correzione:* usare `materials` ogni volta che quel tipo ha il tema.
9. **L'esempio di `keep` in `nmodeller.md` non protegge da una parte sparita.** *Correzione:* una parte rimossa rompe sempre il `keep` che la nomina.
10. **Capelli umani:** nessuna ricetta per ricci, barba corta e basette, e `coat_check.py` respinge un viso con la barba. *Correzione:* una sezione apposta e una modalità `--kind hair|beard`.
11. **Con «fai tu» nessuno è incaricato di scegliere fra le tre direzioni visive.** *Correzione:* una riga in `visual-identity.md`: con la delega sceglie la skill, e scrive perché.
12. **`nm_runner.py` respinge le carte di capelli che nascono dentro la testa** e non offre un modo per dichiararlo. C'era anche prima. *Correzione:* un'opzione come `--surface-part`.
13. **`architecture.md` e `creatures.md` ordinano script che girano solo dentro Blender** senza dirlo. *Correzione:* dirlo lì, e aggiungere un controllo del passaggio libero e una regola per il bagnato.
14. **Nessuna guida per la frenata e il cambio di direzione, né per misurare un audio in ritardo.** *Correzione:* due paragrafi in `characters.md` e `audio-pipeline.md`.
15. **`contact_check.py` si ferma con un errore di programma su un modello troncato.** Nessun falso successo. *Correzione:* la stessa frase chiara di `attach_check.py`.
16. **Un sì che contiene «ma» viene respinto.** Si rimedia con `--interpreted`. *Correzione:* se la domanda era a scelta e la risposta contiene un'opzione, accettarla.
17. **`verify_installed_skills.py` ha percorsi Windows fissi.** *Correzione:* leggerli dagli argomenti.

## Che cosa non è provato

- L'uso con un modello vero, su Claude Code o su Codex: attivazione da sola, domande nel pannello, ripresa dopo una risposta libera.
- Token fatturati, uso della cache e tempo attivo.
- Il muso meno plastico, il cappello corretto, i ricci, l'arco: nessun modello è stato fatto, nessuna immagine è stata prodotta o giudicata.
- Il personaggio importato e comandabile nel gioco, lo scivolamento e l'audio corretti nel motore, la scena pesante più veloce.
- Il confronto a coppie con ordine nascosto e un revisore indipendente.
- Che l'intervista piaccia a un designer: serve una persona vera.
