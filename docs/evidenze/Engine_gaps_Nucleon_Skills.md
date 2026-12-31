# Lacune note di NucleonEngine, NucleonModeller e delle due skill

Aggiornato: 31 dicembre 2026. Serve a chi lavora con le skill: dice che cosa può andare storto e che cosa fare intanto.

NucleonEngine e NucleonModeller sono programmi non pubblici: qui ci sono i difetti visti da fuori e la soluzione provvisoria, non i dettagli interni. Gli ID sono gli stessi del registro completo.

| Programma o skill | Lacune aperte | di cui corrette e non ancora uscite | Già risolte |
|---|---|---|---|
| NucleonModeller | 59 | 51 | 30 |
| NucleonEngine | 43 | 6 | 21 |
| master-modeller | 4 | 0 | 37 |
| game-developer | 0 | 0 | 42 |

## Come leggere lo stato

- **Visto accadere:** qualcuno l'ha riprodotto.
- **Letto, non ancora provato:** si vede nei sorgenti o nel testo della guida, ma nessuno ha eseguito la prova.
- **Da verificare:** un sospetto.
- **Corretto, non ancora uscito:** la versione che hai in mano ha ancora il difetto.
- **Correzione pronta:** scritta con la sua prova, non ancora uscita.
- **Correzione in corso:** qualcuno ci sta lavorando.

## Le cinque distanze più visibili

1. **Un protagonista che regge da vicino: prima la forma, poi il pelo.** È ciò che si nota per primo: visi e animali costruiti in fretta sembrano pupazzi. *Intanto:* aprire prima le guide sui personaggi, cercare le misure vere in due fonti, giudicare in grigio e far guardare il risultato a chi non l'ha costruito. (MM-25, NM-34, NM-29, MM-28)
2. **Immagine pulita anche quando si muove.** Appena la camera gira brulicano le zone appena scoperte, le fughe bagnate e i riflessi stretti; un cavo sottile sparisce. *Intanto:* giudicare una sequenza e non una foto, allargare cavi e ringhiere lontani, evitare superfici molto lucide con rilievo fitto. (NE-31, NE-10, NE-16, NE-13, NE-30, NE-35)
3. **Luce vera dentro il pelo, sulla pelle e negli occhi.** Il pelo resta chiaro fino alla radice, e la pelle di chi si muove sembra plastica. *Intanto:* scurire la radice nel colore e provare `NC_HAIR_ENV` e `NC_SSS_SKINNED` nel file del progetto. (NE-14, NE-12, NM-46, NE-28, NE-29)
4. **Lampade, ombre e riflessi che non tradiscono la scena.** Disco a gradini nella nebbia attorno alle luci, ombre vicine ancora a gradini, pozze che non riflettono la luce dei lampioni. *Intanto:* materiali luminosi vicino all'acqua, `spotResolution=1024` se le lampade importanti sono più di una. (NE-15, NE-04, NE-17)
5. **Movimento che reagisce, e controlli che si accorgono degli errori.** Code e orecchie restano rigide, e il comando che toglie un cappello dal pelo può dichiarare un successo che nel file non c'è. *Intanto:* disegnare l'oscillazione nella clip e controllare il file esportato con `clip_clash.py`. (NM-30, NM-60, NM-55, NE-06)

## NucleonEngine

Dalla più importante.

| ID | Che cosa succede | Che cosa fare intanto | Peso | Stato |
|---|---|---|---|---|
| NE-14 | Il pelo non fa ombra dentro la propria massa | Scurire la radice nel colore. È un trucco: non segue la luce. | alta | letto, non ancora provato, correzione in corso |
| NE-31 | In movimento restano puntini e rumore: zone appena scoperte, fughe bagnate, riflessi stretti | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | visto accadere, correzione in corso |
| NE-12 | La diffusione sotto la pelle è spenta sui personaggi animati | Accendere `NC_SSS_SKINNED` nel file del progetto. Effetto e costo su un personaggio animato non misurati. | alta | letto, non ancora provato, correzione in corso |
| NE-15 | Ombre locali a blocchetti e ombre morbide spente nel profilo Balanced | `renderProfileValues={softShadows=true, spotResolution=1024}`. Il costo su scheda grafica non è stato misurato qui. | alta | visto accadere, correzione in corso |
| NE-29 | Manca un asset di fili veri con disegno dedicato | Pelo a triangoli dal modellatore. Pesa: 223 MB per 873.000 peli. | alta | letto, non ancora provato, correzione in corso |
| NE-10 | Un cavo largo un quarto di pixel quasi sparisce | Allargare il cavo da lontano. Oppure `featureToggles={NC_TAA_FIXED_SAMPLE=true}` nel progetto: torna il cavo, ma tornano i puntini su pelo e bordi. | media | visto accadere, correzione in corso |
| NE-35 | Il pelo si spezza in puntini quando il filo è più sottile di un pixel | Fotografare il manto fermo dal fotogramma 64 in poi. Da lontano ciocche piatte, `hair_cards(manto, fit=true)`, al posto dei fili: indicazione non ancora provata. | alta | visto accadere |
| NE-16 | L'ombra di una lampada a punto ha cuciture fra le facce del cubo e gradini a luce radente | `spotResolution=1024`: a 512 i gradini sono circa il doppio. La cucitura resta. | media | visto accadere, correzione in corso |
| NE-13 | `NC_HAIR_DITHER` acceso aggiunge grana quadrettata alle carte con texture | Interruttore spento. Il bordo delle carte resta più netto. | media | visto accadere, correzione in corso |
| NE-04 | Attorno alle luci puntiformi la nebbia disegna un disco a bordo netto e a gradini | Densità 0,006, `local` 0,5, raggi più larghi del visibile. Si perde intensità del fascio. I valori di `fogScatter` provati allora non avevano effetto (NE-33): la forza è `volumetricScattering`. | media | visto accadere, correzione in corso |
| NE-17 | Con le ombre in atlante il raggio della sorgente è uno per tutte le lampade | Un `lightSize` di compromesso per tutta la scena. | media | letto, non ancora provato, correzione in corso |
| NE-06 | Il player Linux avviato da riga di comando parte come server dedicato: i tasti simulati non arrivano al gioco | Finestra nascosta 160x90 in resa `classic`. Costa una resa inutile e serve uno schermo virtuale. | alta | visto accadere, correzione in corso |
| NE-28 | Capelli, occhio, tessuto e vernice del motore non hanno una prova documentata | Provare ogni modello di resa su una sfera prima di usarlo. La diffusione sotto la pelle è già stata provata. | media | letto, non ancora provato, correzione in corso |
| NE-07 | Il player software usa oltre 2 GB anche con una scena quasi vuota | Nessuna trovata: ridurre texture, cielo e ombre non è bastato. | media | da verificare, correzione in corso |
| NE-42 | La luce che attraversa il pelo passa anche attraverso il corpo | Nelle inquadrature di spalle mettere hairBacklit a 0 e aggiungere un riempimento debole dal lato della camera. | alta | visto accadere, correzione in corso |
| NE-43 | Un bordo d'ombra quasi parallelo alla griglia della mappa fa i dentini a sega | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | corretto, non ancora uscito, correzione pronta |
| NE-44 | Le superfici ruvide lontane scintillano perché la rugosità dei mip non conta le normali perse | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | letto, non ancora provato, correzione in corso |
| NE-45 | Con NTU e TSR restano puntini nelle zone appena scoperte | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | letto, non ancora provato |
| NE-47 | Dove una luce sfiora il manto il pelo si riempie di scacchi a bordo netto | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | visto accadere, correzione in corso |
| NE-49 | Le mappe di colore dentro un modello vengono compresse in BC1 e mostrano blocchi da vicino | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | letto, non ancora provato |
| NE-50 | Un materiale senza texture perde UV e tangenti: il pelo non riceve la direzione dei fili | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | visto accadere, correzione in corso |
| NE-51 | Al primo avvio gli oggetti compaiono tardi: ogni variante dello shader principale costa da 7 a 22 s di compilazione | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | visto accadere, correzione in corso |
| NE-52 | Da lontano il rilievo si perde nei livelli piccoli delle normali e il riflesso torna liscio | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | letto, non ancora provato |
| NE-53 | Ogni mappa di una decalcomania è ridotta a 256 x 256: bordi molli o a gradini sui segni grandi | Nessuna provata. Giudicare sempre una sequenza, non una foto. | alta | letto, non ancora provato |
| NE-58 | L'esposizione automatica si assesta durante la ripresa, non prima | Esposizione fissa per l'inquadratura. | alta | corretto, non ancora uscito, correzione pronta |
| NE-59 | Una traccia camera non può tenere a fuoco un personaggio | Uno script che scrive dofTrackPoint, con l'opzione -scripts. | alta | corretto, non ancora uscito, correzione pronta |
| NE-63 | Uno script che cancella un modello ancora nella scena lo fa liberare due volte | Togliere l'oggetto dalla scena prima di cancellarlo. | alta | visto accadere, correzione in corso |
| NE-65 | Le risorse di un server dedicato non partono mai | Nessuna provata. | alta | visto accadere, correzione in corso |
| NE-01 | Lo scatto da riga di comando mostra il riquadro dei fotogrammi al secondo e il logo del motore | `hideWatermark()` e `hideFramerate()` chiamati dal gioco. Costo nullo. Limite: ogni progetto deve ricordarsene. | bassa | visto accadere, correzione in corso |
| NE-08 | I livelli di dettaglio automatici si calcolano all'avvio e si rifanno se il processo si chiude prima | `NC_AUTOOPT_LODS=0` nelle prove. Si perdono i livelli di dettaglio. | media | da verificare, correzione in corso |
| NE-25 | Il motore non conferma se la diffusione sotto la superficie è stata eseguita | Stato del materiale più confronto d'immagine. Prova indiretta. | bassa | visto accadere, correzione in corso |
| NE-30 | La striscia d'ombra nel fascio segue l'oggetto in ritardo | Oggetti e luci più lenti nel fascio. | bassa | visto accadere, correzione in corso |
| NE-40 | A pochi fotogrammi al secondo le texture restano piccole per oltre un minuto | Scartare i primi 40 fotogrammi di ogni ripresa e controllare che nel registro non restino righe «[stuck]». | media | visto accadere, correzione in corso |
| NE-46 | Con FSR i puntini in ingresso passano nell'immagine finale | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | letto, non ancora provato |
| NE-48 | Ombre a raggi e mappe virtuali accese non fanno nulla nel percorso Standard, senza avviso | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | visto accadere |
| NE-54 | I vertici di .ncmesh sono in float pieni: 48 byte l'uno, il doppio del necessario | Nessuna provata. Giudicare sempre una sequenza, non una foto. | media | letto, non ancora provato |
| NE-55 | Vertici in float anche nella memoria della scheda video | Nessuna provata. Giudicare sempre una sequenza, non una foto. | bassa | letto, non ancora provato |
| NE-56 | La schermata di caricamento finisce nel primo fotogramma di un filmato avviato dal gioco | Usare il comando dell'editor, o scartare il primo fotogramma. | media | corretto, non ancora uscito, correzione pronta |
| NE-57 | Rendere solo un intervallo salta gli eventi che lo precedono | Partire un secondo prima e buttarlo. | media | corretto, non ancora uscito, correzione pronta |
| NE-60 | Una luce non può avere la lista dei soli oggetti che illumina | Assegnare i canali a mano su luci e oggetti. | media | letto, non ancora provato |
| NE-61 | Una cattura fatta dal gioco non aspetta che la luce sia assestata | Contare 40 fotogrammi prima della cattura. | media | corretto, non ancora uscito, correzione pronta |
| NE-62 | Il programma cade mentre si chiude | Nessuna: la partita è già salvata quando cade. | media | visto accadere, correzione in corso |
| NE-64 | Con un oggetto vicinissimo alla camera, due superfici lontane e vicine fra loro si confondono | Tenere le pareti lontane a più di mezzo metro fra loro, o fissare il Near Clip di quella camera. | bassa | visto accadere, correzione in corso |

## NucleonModeller

Dalla più importante.

| ID | Che cosa succede | Che cosa fare intanto | Peso | Stato |
|---|---|---|---|---|
| NM-30 | Il modellatore non genera le ossa a molla per coda, orecchie e ciocche | Codice Lua a mano per ogni catena, oppure clip con oscillazione disegnata. | alta | corretto, non ancora uscito, correzione pronta |
| NM-63 | Materiali pronti: solo undici famiglie, nessuna lucidatura, nessun nome | Nessuno | alta | corretto, non ancora uscito |
| NM-65 | Nessuna mappa di altezza esportata per il parallax del motore | Altezza disegnata a parte e `nmodeller maps --from-height` | alta | corretto, non ancora uscito, correzione pronta |
| NM-34 | `packet` non produce primi piani, numeri e confronto in un foglio solo | Script della skill che montano le viste. | alta | corretto, non ancora uscito, correzione pronta |
| NM-60 | `fit(pose=)` dichiara «nessun punto dentro», ma nel file esportato ce ne sono ancora | Non fidarsi della riga di `fit`: guardare la clip fotogramma per fotogramma. Costa tempo. | alta | corretto, non ancora uscito, correzione pronta |
| NM-29 | Sopracciglia a 4 punti e ciglia a 5: angoli visibili; nessun comando per i baffi | Baffi come `tube` a mano. | media | corretto, non ancora uscito, correzione pronta |
| NM-46 | La mappa radice-punta delle carte non è collegata al materiale | Sfumatura dipinta nel colore. | media | corretto, non ancora uscito, correzione pronta |
| NM-39 | Mancano treccia, rotolo, taglio e lisciatura delle acconciature | Ciocche posate una per una. | media | corretto, non ancora uscito, correzione pronta |
| NM-55 | I controlli su piedi che scivolano e pavimento attraversato non si possono lanciare | Script della skill `motion_check.py`. | alta | corretto, non ancora uscito, correzione pronta |
| NM-01 | `proc` perde i colori dei vertici: il pezzo tinto torna bianco | Deformazione messa nelle posizioni delle istanze. Vale solo per pezzi istanziati. | alta | corretto, non ancora uscito, correzione pronta |
| NM-51 | Unire tutti i pezzi in un modello solo mette ogni materiale in una sola mappa: l'edificio diventa sfocato | Tenere i pezzi separati. | alta | corretto, non ancora uscito, correzione pronta |
| NM-35 | Non esiste una maglia vera: solo un disegno ripetuto | Mappa di normali ripetuta. Da vicino si vede. | media | corretto, non ancora uscito |
| NM-38 | La stoffa simulata non ha pressione, volume né imbottitura | Forma gonfia modellata a mano. Mancano le pieghe. | media | corretto, non ancora uscito, correzione pronta |
| NM-24 | `retopo` non avvisa quando un anello guida non si può tenere | Leggere tutto il rapporto, cercare «not kept» e controllare a occhio. | alta | corretto, non ancora uscito, correzione pronta |
| NM-49 | `retopo` richiede `mode(surface)` per le palpebre sottili e non lo dice | `mode(surface)` a mano. | media | corretto, non ancora uscito, correzione pronta |
| NM-31 | L'anteprima non mostra l'alfa dei vertici e i ritagli come il motore | Giudicare solo nel motore. Ogni giro costa un export. | alta | corretto, non ancora uscito, correzione pronta |
| NM-32 | L'anteprima studio disegna contorni neri sul pelo e ha un limite di facce | Resa `pbr`, molto più lenta: NM-33. | media | corretto, non ancora uscito, correzione pronta |
| NM-33 | La resa fedele è lenta e il pelo non lascia passare la luce | Toppe piccole al posto del personaggio intero. | media | visto accadere, correzione in corso |
| NM-03 | Tetti fissi: 20.000 chiamate di macro e 8.192 giri di lista per script | 8 prototipi più istanze con scala, tinta e rotazione proprie. Si perde il danno unico di ogni pezzo. | media | corretto, non ancora uscito, correzione pronta |
| NM-02 | I pezzi di servizio `_nome` nati da `join` o `realize` finiscono nel GLB | `del()` a mano dopo ogni uso. Facile da dimenticare. | media | corretto, non ancora uscito, correzione pronta |
| NM-58 | `cut` su un pezzo fatto di molti gusci sovrapposti lascia facce ad area zero e il pezzo viene rifiutato | `mode(off)` solo su quel pezzo. Si perde il controllo della superficie, quindi va guardato a mano. | media | corretto, non ancora uscito, correzione pronta |
| NM-64 | Un pezzo di legno fatto di più parti ha una sola direzione di vena | Tenere separati piano, colonna e gambe | media | visto accadere |
| NM-66 | Limiti troppo bassi: anello quasi chiuso, 256 punti di tubo, 20.000 chiamate, `octaves` in un solo rumore | Nessuno | media | corretto, non ancora uscito |
| NM-67 | Una maschera calcolata nella forma non arriva al materiale | Riscrivere la stessa formula nel materiale | alta | corretto, non ancora uscito, correzione pronta |
| NM-69 | `tube` e `sheet` nascono senza UV | `unwrap`, oppure `uv=(1,1)` sul foglio | media | corretto, non ancora uscito, correzione pronta |
| NM-70 | Una sola misura di mappe per tutto il file | Ridurre le mappe dopo | media | corretto, non ancora uscito, correzione pronta |
| NM-73 | `hair` non ha un tetto ai triangoli e `chain` sul pelo lascia anelli separati | Due modelli, uno pieno e uno lontano | media | corretto, non ancora uscito, correzione pronta |
| NM-74 | Il pelo non ha livelli di dettaglio: `export --lods` li scarta tutti | Tenere un filo su tre e allargarlo di tre volte; controllare la copertura | alta | corretto, non ancora uscito, correzione pronta |
| NM-75 | L'anteprima fedele non mostra usura dei bordi, sporco nelle fessure e occlusione | Esportare con --bake-materials e guardare il file esportato | alta | corretto, non ancora uscito, correzione pronta |
| NM-76 | Una faccia piatta tagliata dopo lo smusso si sfuma come un cuscino | Fare i tagli prima dello smusso, oppure weighted_normals() | alta | corretto, non ancora uscito, correzione pronta |
| NM-77 | Nella versione web una lista calcolata ferma il programma | Usare la versione per computer, oppure scrivere gli elementi uno per uno | alta | corretto, non ancora uscito, correzione pronta |
| NM-78 | `bevel(all)` smussa anche i lati di un cilindro: riflesso a trattini | `bevel("sharp", ..)` | alta | corretto, non ancora uscito, correzione pronta |
| NM-79 | `load_scene` rifiuta i modelli di gioco che non sono solidi chiusi | Aprire i pezzi uno per uno con `mode(surface)` | alta | corretto, non ancora uscito, correzione pronta |
| NM-80 | Con `alpha=` la trasparenza dell'immagine di base si perde | Unire le due maschere in un'immagine | media | corretto, non ancora uscito, correzione pronta |
| NM-82 | Dentro un pezzo la densità delle mappe cambia da una zona all'altra | Una mappa a parte per la fascia | alta | corretto, non ancora uscito, correzione pronta |
| NM-83 | retopo di una forma simmetrica senza indicazioni non fa anelli chiusi | Scrivere `sym=x` | alta | corretto, non ancora uscito, correzione pronta |
| NM-84 | «Annulla» dopo una molla, una posa o una clip toglie il passo prima | Un punto di ripristino prima della molla | alta | corretto, non ancora uscito, correzione pronta |
| NM-85 | `mat("pezzo", color=..)` su una riga da sola risponde OK e perde il colore | `top = top \| mat("legno", color=..)` | alta | corretto, non ancora uscito, correzione pronta |
| NM-86 | Un modello tutto a colori piatti passa i controlli in silenzio | `material_gate.py` della skill master-modeller | alta | corretto, non ancora uscito, correzione pronta |
| NM-88 | I materiali a nodi possono uscire con il disegno e senza rilievo: sembrano plastica, e nessuno avvisa | `plastic_check.py` delle skill, poi `strength=1` e profondità vera in metri | alta | visto accadere |
| NM-57 | La topologia automatica potrebbe non dare anelli chiusi abbastanza estesi | Anelli guida a mano: vedi NM-24. | media | corretto, non ancora uscito |
| NM-56 | `check-glb` non esamina le animazioni | `motion_check.py` di master-modeller per piedi e cicli; un validatore esterno per la struttura. | media | corretto, non ancora uscito, correzione pronta |
| NM-43 | Lo spostamento della superficie esiste solo in cottura, non in resa | Cuocere a ogni prova. | bassa | letto, non ancora provato, correzione in corso |
| NM-44 | La simulazione dei capelli non resiste alla torsione | Posa fissa. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-04 | `tube` rifiuta le curve strette invece di raccordarle | Curve allargate o `extrude2d` con foro. Cambia la forma voluta. | media | corretto, non ancora uscito, correzione pronta |
| NM-48 | `extrude2d(holes=)` rifiuta un foro stondato | Foro con meno punti o taglio. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-59 | `solidify` rifiuta un foglio sottile con una piega viva | Foglio a una faccia con l'orlo girato in giù: da sopra lo spessore si vede lo stesso. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-50 | `loft` smussa gli angoli tondi se manca `segs` | `segs=` a mano. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-52 | `deform bend` porta una foglia a 1.280 triangoli | Foglia piegata a mano. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-54 | `eye(iris=)` si ferma a 0,8 | Iride grande dipinta. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-05 | Mancano fette e rovesciamento di liste; «+» fra due mesh dà un errore che non aiuta | Formule riscritte a mano e `add()`. | bassa | corretto, non ancora uscito, correzione pronta |
| NM-68 | `inst(tint=)` e `vcolor()` usano due convenzioni di colore diverse | Convertire a mano da sRGB a lineare | media | corretto, non ancora uscito, correzione pronta |
| NM-71 | Nessuna foto dall'interno di una stanza | Togliere un muro da una copia | media | corretto, non ancora uscito, correzione pronta |
| NM-72 | L'unione di pezzi lascia triangoli microscopici che il controllo poi rifiuta | Ripulire il file dopo l'esportazione | media | corretto, non ancora uscito, correzione pronta |
| NM-81 | Un carattere `.woff` rovinato chiede 4 GB e ferma il programma | Usare il file `.ttf` | media | corretto, non ancora uscito, correzione pronta |
| NM-87 | Solo il pelo esce con i vertici compressi, il resto del modello in float pieni | Nessuno | media | letto, non ancora provato |
| NM-90 | Nessun controllo dice se un oggetto starebbe in piedi | Guardare di lato e da dietro | media | visto accadere |
| NM-89 | `retopo` di una mano a pochi triangoli può uscire a 12-46 facce, in silenzio | Chiedere almeno 900 triangoli | media | visto accadere, correzione in corso |
| NM-91 | Una forma casuale su cinquanta ha due incroci e tre triangoli rovesciati nell'atlante | Nessuno necessario: l'errore è sotto il pixel | bassa | visto accadere |

## game-developer

Dalla più importante.

| ID | Che cosa succede | File della skill | Che cosa fare intanto | Peso | Stato |
|---|---|---|---|---|---|

## master-modeller

Dalla più importante.

| ID | Che cosa succede | File della skill | Che cosa fare intanto | Peso | Stato |
|---|---|---|---|---|---|
| MM-25 | Su volti e animali la versione della sera del 30 dicembre fa peggio della precedente | `SKILL.md`, `references/anatomy-forms.md`, `references/techniques/organic-forms.md` | Aggiornare la skill: le guide giuste ora vengono prima, ma l'effetto non è ancora provato. Per un volto o un animale aprire comunque prima `characters.md` e `character-detail-method.md`, e cercare le misure in due fonti. | alta | visto accadere, correzione in corso |
| MM-28 | Capelli ricci, barba corta e basette: ricetta e soglie del controllo mai giudicate su un viso finito | `references/hair-and-fur.md`, `scripts/coat_check.py` | Usare `--kind hair` o `--kind beard` e guardare comunque il viso da vicino: un esito buono non è un giudizio. | media | letto, non ancora provato |
| MM-32 | Il danno insegnato per intonaci e lamiere sembra un timbro | Guide su usura e superfici | Pelle continua spostata con `proc`, due soglie di distacco, rigonfiamento prima della rottura, materiale vero sotto. | media | visto accadere, correzione in corso |
| MM-30 | Nessuna misura nativa per il passaggio sotto una volta né per il giunto di un bracciolo imbottito | `references/categories/architecture.md`, `references/categories/creatures.md` | Far passare la capsula del personaggio sotto la volta dentro il motore, e dire che la prova è quella. | media | letto, non ancora provato |

## Già risolte

Se le incontri, stai usando una versione vecchia.

| ID | Che cosa succedeva |
|---|---|
| NM-07 | `.ncactor` e `.ncinterior` escono senza texture |
| NM-08 | `from_pbr` non dichiara il modello di resa: pelo, pelle e tessuto diventano plastica |
| NM-09 | Le proprietà che il motore non legge si perdono senza avviso |
| NM-10 | Una base con ritaglio (`alpha=`) esce opaca |
| NM-11 | Le parti con espressioni non avevano livelli di dettaglio |
| NM-12 | Nei livelli di dettaglio l'immagine si stirava sulla superficie |
| NM-13 | La resa ignorava le mappe della vernice |
| NM-14 | L'import OBJ perdeva UV e nomi dei materiali |
| NM-15 | La cottura si ripeteva anche quando nulla era cambiato |
| NM-16 | `inst(tint=)` duplicava le texture per ogni tinta |
| NM-17 | Esportare un personaggio con pelo arriva a oltre 6 GB di memoria |
| NM-18 | Il pelo ha un solo colore e un solo livello di ciocche |
| NM-19 | Le carte prendono la luce dal loro piano e non dalla pelle |
| NM-20 | I peli sono tutti uguali fra vicini |
| NM-21 | Il pelo pesa 64 byte per vertice |
| NM-22 | Le clip vecchie restano quando si rilancia `eval` |
| NM-23 | `lasso()` non si può mettere in una variabile |
| NM-25 | `blobs` usa 128 celle per tutti: dita e dettagli piccoli escono a cubetti |
| NM-26 | Il raccordo fra volumi morbidi lascia un gomito nella luce |
| NM-27 | `lids()` e `eye_opening()` non si limitano al viso: con occhi grandi le palpebre si rompono |
| NM-28 | Tagli e intersezioni escono senza raccordo |
| NM-36 | Il cuoio di `smart(..,"leather")` esce a quadratini |
| NM-37 | L'usura schiarisce tutto ciò che è curvo, non solo gli spigoli |
| NM-40 | `join()` perde pezzi senza avviso |
| NM-41 | Una `def` non si può usare dopo `\|` |
| NM-42 | Più di 50 argomenti d'aiuto esistono ma non si trovano |
| NM-45 | `sub=` di `blobs` non accetta una catena |
| NM-53 | Ogni `draw` ricalcola tutta la pittura |
| NM-61 | Il manto esportato come `.ncactor` esce quasi bianco nel motore |
| NM-62 | Un GLB semplice ripete la stessa immagine per ogni parte |
| NE-02 | L'antialias temporale resta fermo su un solo campione: pelo, baffi e bordi a puntini quadrati |
| NE-03 | `CreateCloth` con una texture fa cadere il player |
| NE-05 | La scena si disegna e si fotografa prima che la geometria sia arrivata |
| NE-09 | `renderProfileValues` fuori posto, o senza profilo `custom`, viene ignorato in silenzio |
| NE-11 | Gli interruttori di pelo, pelle, occhi e TAA non si potevano impostare dal progetto |
| NE-18 | La cornea arriva come un velo grigio sopra l'iride |
| NE-19 | Il lettore glTF ignora in silenzio le estensioni dei materiali |
| NE-20 | Un `.ncmat` senza mappe cancella quelle dentro il GLB |
| NE-21 | La riflessione planare non contiene le lampade locali |
| NE-22 | La riflessione planare perde ciò che esce dall'inquadratura |
| NE-23 | Ogni lampada di livello disegna un disco luminoso netto, tagliato dalla scena |
| NE-24 | `thickness` è descritto in due modi opposti |
| NE-26 | Un valore in più in un nodo di rumore azzera la scala senza avviso |
| NE-27 | L'occlusione ambientale disegna una cornice scura a destra e in alto |
| NE-33 | `fogScatter` accetta un numero senza avvisare e lo tratta come «vero» |
| NE-34 | `SetEntityVisible` su una decalcomania o sull'acqua ferma lo script |
| NE-36 | Il gioco si fermava quando creava un attore col modello mai letto |
| MM-01 | L'autore che si critica da solo trova quasi solo difetti di superficie |
| MM-02 | Superfici a quadratini consegnate come lisce |
| MM-03 | `facet_check.py` non conosce la distanza di gioco |
| MM-04 | `facet_check.py` scambia i rilievi veri per gradini |
| MM-05 | La ripresa di un lavoro nativo si bloccava senza l'altro programma di modellazione |
| MM-06 | Una revisione su un lavoro congelato lo faceva ripartire da capo |
| MM-07 | Metodo e stile erano mescolati e la guida principale era lunga |
| MM-08 | Macchie del pelo con confini netti |
| MM-09 | Occhi spenti dentro il motore |
| MM-10 | Sciarpe, berretti e cuscini sembravano plastica rigida |
| MM-11 | Le mani con maschere dipinte mostrano pixel da vicino: nessuna densità minima di texel |
| MM-12 | La tracolla saltava sul braccio |
| MM-13 | Istruzioni di `rig_audit` e `fit` che il programma rifiutava |
| MM-14 | Le clip uscivano senza controllo del movimento |
| MM-15 | `contact_check.py` non finisce in tempo su modelli medi |
| MM-16 | La guida dice che l'anteprima non mostra i colori dei vertici |
| MM-17 | Tre soglie diverse per la stessa silhouette |
| MM-18 | Il catalogo delle misure dichiara assenti controlli che ora esistono |
| MM-19 | I tetti di Forma non sono scritti nelle guide |
| MM-20 | Senza `scipy` quattro script si fermano con un errore interno invece di dire che cosa installare |
| MM-21 | Personaggi corretti ma senza attrattiva |
| MM-22 | Il pelo nascondeva un corpo non finito |
| MM-23 | `mirror(..., copy=false)` non è insegnato |
| MM-24 | La procedura del rig descriveva il vecchio flusso e non quello nativo |
| MM-26 | Nessun controllo trova due parti che si attraversano solo durante un movimento |
| MM-27 | `route_job.py` richiede i materiali di un personaggio anche quando sono già delegati |
| MM-29 | `nm_runner.py` respinge le carte di capelli che nascono dentro la testa |
| MM-31 | `contact_check.py` si ferma con un errore di programma su un modello troncato |
| MM-33 | La prima ricetta per appoggiare un foglio sulla forma vera lo faceva affondare |
| MM-34 | La guida delle forme organiche tace su due trappole: anelli lungo gli arti e tagli che portano via le braccia |
| MM-35 | Nessuna guida dice di giudicare la sagoma di un animale con lo spessore del pelo |
| MM-36 | Nessuna misura di proporzione per un animale che sta in piedi |
| GD-01 | La guardia scriveva impronta e diario in una cartella annidata |
| GD-02 | La produzione partiva senza il sì del designer |
| GD-03 | L'intervista interpretava male 36 risposte tipiche |
| GD-04 | Ogni specialista leggeva troppo prima di lavorare |
| GD-05 | Passi a timer e fermo-colpo che bloccava tutto il gioco |
| GD-06 | Percorso sbagliato per la mappa dei comandi |
| GD-07 | Le scene si fermavano alla bozza |
| GD-08 | Un numero non misurato poteva passare il controllo |
| GD-09 | Prove di resa con coppie che una persona non distingue |
| GD-10 | Significato di `thickness` invertito |
| GD-11 | Allo scadere del tempo il player restava acceso |
| GD-12 | Le due skill consigliavano `NC_HAIR_DITHER=1`, che aggiunge grana |
| GD-13 | I modelli passavano da un programma esterno |
| GD-14 | Fra le due skill mancava un contratto sugli asset |
| GD-16 | La guida dice che il progetto non accetta gli interruttori di resa |
| GD-17 | `juice.md` ferma ancora tutto il tempo di gioco |
| GD-18 | Nessuna guida spiega come dare tasti veri al gioco su Linux senza schermo |
| GD-19 | Le passate non chiedono che la scena sia caricata prima della foto |
| GD-20 | Vecchi script di ritratto con luci quadrate |
| GD-21 | Per un gioco nel motore la guida delle luci rimanda a una pagina che parla di Unity |
| GD-24 | Mancano prove di attivazione della skill |
| GD-25 | L'installer ignora `--help` e installa davvero, senza chiedere |
| GD-26 | Un `project.json` rovinato viene ignorato e le scelte del proprietario si perdono |
| GD-27 | Aggiungere i livelli lontani risulta un cambio di forma |
| GD-28 | La consegna accetta vertici che nessun osso muove, clip con lo stesso nome e scheletri doppi |
| GD-29 | Una parte sparita supera il controllo anche quando il lavoro chiedeva di conservarla |
| GD-30 | Un rinvio («ci devo pensare», «vediamo», «dipende») diventa una scelta confermata |
| GD-31 | La pagina del gioco si può riscrivere dopo il sì e il lavoro continua |
| GD-32 | Con «fai tu» nessuno è incaricato di scegliere fra le tre direzioni visive |
| GD-33 | Nessuna guida per frenata e cambio di direzione, né per misurare un suono in ritardo |
| GD-34 | Un sì che contiene «ma» viene respinto |
| GD-35 | `verify_installed_skills.py` ha percorsi fissi di una sola macchina |
| GD-36 | Un manto ridipinto risulta «invariato» nel contratto fra le due skill |
| GD-37 | Un tema detto in generale chiude la domanda, e nessuno chiede il resto |
| GD-38 | Una delega di prova resta scritta come parole vere del designer |
| GD-39 | Una delega più larga cancella in silenzio ciò che il designer aveva tenuto per sé |
| GD-40 | L'installer salta in silenzio il collegamento per un programma mai avviato |
| NE-37 | `ssao = false` nel progetto veniva ignorato senza dirlo |
| NE-38 | La posizione di un osso può essere quella di un pezzo con lo stesso nome |
| NE-39 | Il piano vicino di serie, a 0,30 m, taglia gli oggetti in primo piano senza avviso |
| NE-41 | Le mappe normali e di altezza vengono compresse come colori |
| MM-37 | La skill quasi non nominava i materiali pronti: i pezzi uscivano a tinta piatta |
| MM-38 | Occhi spenti nel gioco anche con un modello perfetto: nessuna regola né misura |
| MM-39 | Nessuna regola sul rilievo e sulla rugosità veri: legno, pietra e stoffa sembrano plastica in ogni motore |
| MM-40 | Vernice, crepe e macchie modellate come solidi invece che dipinte |
| MM-41 | Nessun controllo dice se un oggetto starebbe in piedi |
| GD-41 | Nessuna guida per i filmati |
| GD-42 | Nessuna regola sul rilievo e sulla rugosità veri: legno, pietra e stoffa sembrano plastica in ogni motore |
| GD-43 | Vernice, crepe e macchie modellate come solidi invece che dipinte |
| GD-44 | Nessun controllo dice se un oggetto starebbe in piedi |
| GD-45 | Nessuna guida diceva come girare un filmato in Nucleon |

## Le dodici tecniche di resa

Provate con il player Linux e la resa su processore, 960x540, qualità High. I tempi su una scheda grafica non sono misurati.

| Tecnica | Nome | Esito | Limite osservato |
|---|---|---|---|
| 01 | Rumore procedurale | verificato | Vale come colore: il rilievo dei pori non c'è finché il grafo non alimenta anche la normale. |
| 02 | Mappe delle normali | verificato | Il rilievo non proietta ombra e non cambia il profilo della lastra. |
| 03 | Mappe di rugosità | verificato | Con la camera in moto il riflesso stretto sulle fughe bagnate si spezza in trattini chiari. |
| 04 | Occlusione ambientale | parziale | Cornice scura di circa 5 pixel a destra e in alto. |
| 05 | Cielo HDRI e luce ambientale | verificato | La sfera cromata riflette solo il cielo: muro e pavimento non compaiono senza una sonda o riflessi di schermo. |
| 06 | Ombre morbide | verificato | Puntini lungo le fughe dopo il passaggio dell'ombra; una sola larghezza di sorgente per tutte le lampade. |
| 07 | Riflessioni planari | parziale | Ciò che esce dal quadro sparisce dal riflesso; le lampade locali non illuminano la scena riflessa. |
| 08 | Diffusione sotto la superficie | verificato | Gradini e una cucitura d'ombra con la lampada radente. |
| 09 | Particelle | verificato | Un solo schizzo per quattro zampe; da vicino le gocce grandi si leggono come dischi sfumati. I dentini d'ombra sotto la sciarpa vengono dalla lampada, non dalle particelle. |
| 10 | Luce volumetrica | verificato | La striscia segue la barra in ritardo di qualche fotogramma. Alone a gradini con valori alti. |
| 11 | Mosso di movimento | verificato | Pochi puntini sul muro appena scoperto, presenti anche senza mosso. |
| 12 | Correzione del colore | verificato | Tabella colore a 16 livelli per lato: bande possibili su sfumature lunghe, non osservate. |

## Che cosa nessuno ha ancora provato

| Prova | Che cosa serve | Rischio che resta |
|---|---|---|
| Tempi e memoria su scheda grafica | Una scheda grafica con driver aggiornato | Una correzione può costare troppo in gioco |
| Direct3D 12, HLSL e ray tracing | Windows con scheda compatibile | La variante HLSL del pelo è scritta e mai eseguita |
| Ombre a pagine contro ombre in atlante | Macchina che lo attiva | La stessa scena può cambiare aspetto fra due computer |
| Confronto A/B dal vivo con Unreal Engine 5 | Una macchina con i due motori e gli stessi asset | Il paragone resta con la documentazione, non con un'immagine |
| Editor in Windows e avvio dentro l'editor | Una persona o una macchina Windows | Differenze fra editor e player non viste |
| Pacchetto finale fuori dall'editor | Una macchina pulita | Interruttori diversi fra prova e gioco finito |
| Ascolto dell'audio | Altoparlanti o registrazione del segnale | Suoni fuori tempo o troppo forti |
| Sensazione ai comandi con una persona | Tre persone, dieci minuti ciascuna | Un gioco che passa i test ma non è piacevole |
| Rumore del caso 12 | Due avvii separati del player | Il segnale di quel caso è giudicato con un rumore troppo alto |
| Skill usate da un modello e da una persona veri | Una sessione nuova per caso e almeno un designer | Una regola che regge allo script può non essere seguita da un modello |
