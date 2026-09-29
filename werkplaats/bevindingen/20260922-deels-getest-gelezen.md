# De 38 deels geteste methoden, gelezen

Aanleiding: `werkplaats/metingen/20260922-oracle-descartes.md`. Een methode is
*deels getest* als de tests het merken wanneer haar inhoud door de ene vaste
waarde wordt vervangen, maar niet door de andere — bijvoorbeeld "geef altijd
`true` terug" valt op, "geef altijd `false` terug" niet. Dat is een scherper
signaal dan pseudo-getest: het zegt welke kant van de methode niemand
controleert.

Alle 38 zijn gelezen (de broncode van elke methode, met erbij welke varianten
overleven en welke mutanten van de gewone PIT-run in dezelfde methode
overleven). Alles hieronder is duiding, tenzij er "gemeten" bij staat. De
groepen tellen op tot 38 (11 + 9 + 8 + 7 + 3).

---

## B-022 — de afkortingen van `And`, `Or` en `When` zijn ongetest, en dat hoort deels zo

**Status: vermoeden** (gelezen, redenering niet getoetst)

**Gemeten:** in negen methoden overleeft "geef altijd `false` terug" en wordt
"geef altijd `true` terug" opgemerkt: `And.isTrue`, `.isLeft`, `.isRight`;
`Or.isLeft`, `.isRight`; `When.isTrue`, `.isFalse`, `.isLeft`, `.isRight`.

**Duiding.** `BinaryPredicate.infer` (regel 62-73) probeert na het uitrekenen
van beide helften een reeks afkortingen: is het geheel waar, is het onwaar, mag
ik alleen de linker- of de rechterhelft teruggeven. Lukt geen ervan, dan geeft
het de samengestelde uitdrukking terug als "nog onbekend". Zegt een
afkorting altijd `false`, dan wordt hij overgeslagen en komt het antwoord langs
de volgende tak of langs de algemene weg — trager en minder ver vereenvoudigd,
maar met dezelfde inhoud. Voor `And.isTrue` is dat direct te zien: zijn beide
helften waar, dan is `isLeft` dat ook en geeft die de linkerhelft terug, die
waar is. De takken overlappen elkaar.

Dit zijn dus grotendeels equivalente mutanten, om dezelfde reden als B-001: het
ontwerp maakt de uitkomst onafhankelijk van de weg ernaartoe.

**Maar niet helemaal.** `Or.isLeft` die altijd `false` zegt is precies de
mutant van **B-007**: de ene run gedood door `collectionsTest`, de andere niet.
Dat betekent dat de algemene weg — die zonder afkorting — níét altijd dezelfde
uitkomst geeft als de afgekorte. De afkortingen verbergen in de gewone suite
een pad waarop de volgorde van deelresultaten ertoe doet. Dit is de tweede
aanwijzing, naast B-007 en B-015, over wáár de niet-deterministische inferentie
zit: in het samenvoegen van deelresultaten wanneer niet afgekort wordt.

---

## B-023 — acht beslissers in de inferentie die naar één kant nooit gecontroleerd worden

**Status: vermoeden** (gelezen, niet getoetst) — *de groep die het meest een
tweede blik verdient*

| methode | overleeft | wat dat betekent |
|---|---|---|
| `InferResult.hasCycleWith` | altijd `true` | "zit er een cyclus met dit predicaat?" mag altijd ja zeggen |
| `InferResult.isTrueCI` | altijd `true` | "waar, met volledige feiten en onvolledige onwaarheden" mag altijd ja zeggen |
| `InferResult$13.isResolved` | altijd `true` | een samengesteld resultaat mag altijd "opgelost" heten |
| `Lambda.isComplete` | altijd `true` | |
| `Lambda.doSetBinding` | altijd `true` | ook drie gewone mutanten overleven op die regel |
| `InferContext.hasIncompleteResult` | altijd `false` | |
| `Predicate.hasIncompleteResult` | altijd `false` | roept de vorige aan |
| `InferResult.lambda$trueBindings$0` | altijd `false` | het filter dat bindingen aan een variabele of een type weggooit doet er in geen test toe |

**Duiding.** Dit zijn geen weergave-methoden; ze sturen de inferentie. Dat
`hasCycleWith` altijd "ja" mag zeggen zonder dat een test faalt, betekent óf
dat het antwoord in de geteste gevallen toevallig altijd ja is, óf dat de code
die erop reageert in beide gevallen hetzelfde doet, óf dat geen test een geval
bevat waarin het verschil telt. Welke van de drie is per methode niet
uitgezocht; dat vraagt het lezen van de aanroepers.

Opvallend is dat `isTrueCI` — een van de vier combinaties van volledig en
onvolledig waar de notatie `[feiten][onwaarheden]` met `..` om draait — hierbij
zit. De tests gebruiken die notatie in vrijwel elke query.

---

## B-024 — "aaneengesloten tokens" worden alleen getoetst waar ze slagen

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** `ParseState.isConnectedOk` overleeft "altijd `true`";
`TokenTextPattern.isConnected` overleeft "altijd `false`";
`TokenTypePattern.isConnected` overleeft beide; `ParseState.isTokensEmpty`,
`ParseState.lambda$functor$0`, `Functor.leftPrecedence` [null] en
`NodeTypePattern.visible` [null] overleven één kant.

**Duiding.** De documentatie van het project beschrijft *connected token
groups* (`docs/reference/grammar.md`): tokens die zonder witruimte aan elkaar
moeten staan. `isConnectedOk` is de controle die een ontleding afwijst als dat
niet zo is. Dat "altijd goed" overleeft, betekent dat geen test een invoer
bevat die op deze grond **afgewezen** moet worden. De functie is getest waar
hij toelaat, niet waar hij weigert. De twee `null`-gevallen zijn vermoedelijk
onschuldig: `null` is daar een geldige waarde ("geen voorrang opgegeven").

---

## B-025 — tekst: elf methoden waar alleen `null` opvalt

**Status: vermoeden**

**Gemeten:** in elf methoden wordt `null` opgemerkt (vermoedelijk door een
`NullPointerException` verderop) maar `""` en `"A"` niet: `Functor.toString`,
`Type.name`, `Type.toString`, `Rule.toString`, `NodeTypePattern.toString`,
`SequencePattern.name`, `SequencePattern.toString` met zijn lambda,
`Token.textTraced`, `U.traceable`, `ParseState.lambda$expectedTokens$9`.

**Duiding.** Hoort bij B-019 (tekst opbouwen is ongecontroleerd), met twee
uitzonderingen die geen weergave zijn. `Type.name()` kan voor élk type `"A"`
teruggeven zonder dat een kern-test het merkt; typenamen verschijnen in
foutmeldingen en in de LSP. En `SequencePattern.name()` wordt in
`Functor.of` (regel 69) gebruikt om de Java-methode achter een functor op te
zoeken — dat valt mogelijk onder B-021 (eenmalig, daarna uit een cache).

---

## B-026 — drie losse gevallen

**Status: vermoeden**

- **`datetime.NTime.nanosOf`** — overleeft "geef altijd `0` terug", en
  daarnaast vier gewone mutanten (twee grenzen, een vermenigvuldiging, de
  teruggeefwaarde). De methode zet de breuk achter de seconden om in
  nanoseconden. Geen test controleert dus de waarde van een tijd met een
  fractie van een seconde. **Concreet en klein:** één query in
  `datetimeTest.nl` met bijvoorbeeld `12:00:00.5`, waarvan de uitkomst
  afhangt van die halve seconde.
- **`Node$RenderOptions.prefix`** — bepaalt of er een spatie tussen twee namen
  of getallen komt bij het weergeven. "Nooit" overleeft. Hoort bij B-019.
- **`Token.equals`** — overleeft "altijd `false`" (dan is een token alleen nog
  gelijk aan zichzelf) en drie omgedraaide voorwaarden. Geen test vergelijkt
  twee gelijke maar niet-identieke tokens.

---

## Wat dit deel oplevert voor het vervolg

Twee concrete, kleine gaten met een test die in een paar regels te schrijven
is (`NTime.nanosOf`, en de afwijzing bij aaneengesloten tokens), één groep die
een tweede blik verdient (B-023), en een derde aanwijzing over de plek van de
niet-deterministische inferentie (B-022).

**Nog niet gelezen:** de overlevenden van de gewone PIT-run in methoden die
hier en in `20260922-pseudo-getest-gelezen.md` niet voorkomen. Gemeten
2026-09-22: 501 overlevenden in 239 methoden, waarvan 72 methoden (175
mutanten) al als pseudo-getest gelezen zijn. De overlap met deze 38 is nog
niet afgetrokken.
