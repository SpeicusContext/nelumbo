# Wat de 80 pseudo-geteste methoden betekenen

Aanleiding: `werkplaats/metingen/20260922-oracle-descartes.md`. Een methode is
pseudo-getest als de tests haar wel uitvoeren maar niet merken dat haar hele
inhoud is weggehaald. Alles hieronder is duiding, tenzij er "gemeten" bij
staat.

## Hoe dit bestand tot stand kwam — en wat er eerst misging

De eerste versie van dit bestand deelde de 80 methoden in op **naam**, na het
lezen van vier ervan, en gaf per groep een oordeel ("onschuldig", "hier zit het
werk"). De eigenaar vroeg of dat wel kon. Het kon niet: `Node.toString` stond
onder "afdrukken, onschuldig", terwijl elders in de code (`Predicate.java:423`)
de tekst van een knoop als *sleutel* in een map gebruikt wordt.

Daarna zijn alle 80 gelezen (de broncode van elke methode, uit het rapport
gehaald op klasse en regelnummer). De indeling hieronder is daarop gebaseerd.
Ze verschilt wezenlijk van de eerste: de grootste groep bleek geen gat in de
tests te zijn maar een eigenschap van het instrument, en die was op naam niet
te zien.

Onderweg is ook een tweede aanname gesneuveld. Het vermoeden was dat de
zelfcontroles alleen pseudo-getest leken doordat PIT zonder assertions
draaide. Gemeten: met `-ea` aan blijven ze pseudo-getest. De instelling is
gecorrigeerd omdat ze hoort te kloppen, niet omdat ze het oordeel veranderde.

---

## B-018 — de 80 gelezen: zes groepen

**Status: getoetst** dat elke methode in de genoemde groep hoort (gelezen,
2026-09-22); de *verklaring* per groep is een **vermoeden** tenzij anders
vermeld.

| groep | aantal | oordeel |
|---|---|---|
| A. Uitvoer achter een vlag | 5 | geen gat |
| B. Tekst opbouwen | 15 | deels een gat; zie B-019 |
| C. Zelfcontroles | 3 | geen gat |
| D. Eén keer per JVM | 24 | vermoedelijk een artefact van PIT; zie B-021 |
| E. Bedient een andere module | 9 | artefact van deze meting |
| F. Semantiek van de kern | 24 | hier zit het werk; zie B-020 |

**A. Uitvoer achter een vlag (5).** `U.printTokens`, `U.printResults`,
`U.printNode`, `ParseState.printLookahead` (twee overloads). Elk begint met
`if (Boolean.getBoolean("VERBOSE_TESTS"))` of `if (TRACE_LOOK_AHEAD)`. De vlag
staat in de tests uit; de inhoud weghalen verandert dus niets. Geen gat.

**B. Tekst opbouwen (15).** `Node.toString(int, RenderOptions)`,
`Node.deparse`, `Token.deparse`, `When.toString`, de `string`-methoden van vijf
patroonklassen (`Alternation`, `NodeType`, `Optional`, `Repetition`,
`Sequence`), `Type.lambda$rawName$5`, `Variable.baseName`,
`ParseState.expectedTokens` met twee lambda's en `U.numLines`. Niet alles
hiervan is weergave: `Variable.baseName` knipt een naam af bij `$` en
`Type.rawName` bouwt een typenaam — dat zijn identificerende teksten. En
`expectedTokens` is de tekst "verwacht: …" van een parseerfout, die een
gebruiker ziet.

**C. Zelfcontroles (3).** `TokenizerResult.checkAssertions`, `.checkToken`,
`U.calcAreAssertsEnabled`. `checkToken` bestaat uit drie `assert`-regels die
nagaan dat elk token op de plek staat waar het zegt te staan. De tokenizer
doet dat goed, dus de controle gaat nooit af, dus weghalen verandert niets.
**Gemeten:** ook met assertions aan in de PIT-JVM's blijven alle drie
pseudo-getest. Geen gat in de tests; het zegt alleen dat deze controle in de
suite nooit iets vangt.

**D. Eén keer per JVM (24).** De zes `Finder.find`-methoden
(`NelumboConstructor`, `NelumboFunctorField`, `NelumboMethod`; elk met een
statische `CACHE`), `ResourceImportResolver.resolve`, `.lambda$resolve$0`,
`.canHandle`, `.getResourcePath`, `KnowledgeBase.lambda$knowledgeBase$27` (de
`IMPORT_MAP`-cache), `KnowledgeBase.register` (twee overloads), `.getType`,
`Type.predefined`, `Type.group`, `Functor.of` (de verkorte vorm), en de zeven
verkorte fabrieksmethoden `Pattern.a`, `.n`, `.o`, `.s`, `.c`, `.k`, `.t`.
Zie B-021.

**E. Bedient een andere module (9).** `ParserResult.evaluate`,
`Token.setPrevious`, `.setPreviousAll`, `.setStateContext`, `.setTextMatch`,
`.isLitteralNode`, `PatternResult.setNodes`, `TokenTextPattern.isKeyword`,
`ParseExceptionHandler.nrOfExceptions`. De token-navigatie, de koppeling van
een token aan zijn knoop en het onderscheid keyword/literal dienen de editor en
de LSP-server (kleuring, aanvullen, hover). **Gemeten:** `ParserResult.evaluate`
wordt aangeroepen vanuit tests in `cli` en `lsp/server`; die modules draaiden
in deze meting niet mee. Voor de andere acht is dat niet per methode nagegaan.
Dit is een grens van de meting, geen bevinding over het project.

**F. Semantiek van de kern (24).** Zie B-020.

---

## B-019 — alles wat een boom terugschrijft naar tekst is ongecontroleerd

**Status: vermoeden**, gesteund door drie onafhankelijke metingen

**Gemeten, op drie manieren:**

1. Descartes: `Node.deparse`, `Token.deparse` en de `string`-methoden van vijf
   patroonklassen zijn pseudo-getest.
2. PIT met de gewone engine: `NodeTypePattern.string` (13 van 20 mutanten
   overleven), `RepetitionPattern.string` (10 van 17) en
   `TokenTextPattern.string` (6 van 14) staan bovenaan de lijst met
   overlevenden (`20260921-diepte-kern.md`).
3. Error Prone: `ParserResult.checkAssertions` — de controle die ontleden en
   terugschrijven zou vergelijken — begint met `if (false && …)` (B-012).

**Duiding.** Drie lenzen wijzen dezelfde code aan, en de derde verklaart
mogelijk de eerste twee: er wás een orakel voor deze code, en het staat uit.
`Node.deparse` en `Token.deparse` zijn elk drie regels; ze zijn alleen
"getest" als iets het resultaat vergelijkt met de oorspronkelijke tekst.

**Waarom dit een goede kandidaat is om voor te leggen.** De vraag aan het
project is er één, en hij is niet beschuldigend: *waarom staat de
rondreis-controle uit, en mag hij weer aan?* Faalt hij dan, dan heeft het
project een lijst concrete gevallen. Slaagt hij, dan is deze groep in één keer
gedekt.

---

## B-020 — de 24 in de semantiek van de kern

**Status: vermoeden** per methode (gelezen, niet getoetst), tenzij anders
vermeld

*Gelijkheid en waarheid*

- **`Equal.eq(Object, Object, …)`** [null] — tweede, onafhankelijke bevestiging
  van **B-003** (status daar: getoetst). Gelijke termen zonder variabele worden
  één regel eerder afgevangen door `left.equals(right)`; deze methode doet er
  alleen toe als er een variabele ín een term zit, en dat komt in geen test
  voor.
- **`NBoolean.isUnknown`** [false,true] — **gemeten** met `rg`: aangeroepen op
  drie plekken, waarvan één voor weergave (`NBoolean:108`), één in
  `NBoolean:124` en één in `CompoundPredicate:64`. `InferResult` heeft een
  eigen `isUnknown`. Of het echte werk via die andere loopt is niet uitgezocht.
  In een taal die zich onderscheidt door een derde waarheidswaarde is dit de
  moeite van uitzoeken waard.
- **`BinaryPredicate.order`, `.flip`** [false,true] — zie **B-001**: de
  teruggegeven waarde wordt door de enige aanroeper niet gebruikt.
- **`BinaryPredicate.predicate1`, `.predicate2`** [null] — **gemeten:** alleen
  gebruikt in `When.toString`. Horen dus eigenlijk bij groep B.

*Queries en binding*

- **`Query.args`** [null] — bouwt de argumentenlijst van een query op, inclusief
  de verwachte feiten en onwaarheden. Dertig regels; `null` teruggeven wordt
  niet gemerkt. Niet uitgezocht waar `args()` voor dient; mogelijk alleen voor
  weergave of serialisatie.
- **`Query.lambda$setBinding$0`**, **`Lambda.doGetBinding`** [false,true],
  **`Functor.setOriginal`**, **`Functor.constructedType`**,
  **`ParseContext.type`**, **`NodeTypePattern.variable`**,
  **`RepetitionPattern.setTypes`**, **`Type.typeVariables`**,
  **`Type.lambda$typeMatcher$3`** — alle rond typen, typevariabelen en het
  binden van variabelen. Dit is het gebied van **B-006** (een generieke
  `Struct` bindt een variabele niet). Dat negen methoden in juist dit gebied
  pseudo-getest zijn en dat daar een zichtbare fout zit, hangt mogelijk samen.

*De parser*

- **`ParseState.lambda$setLeftPrecedence$3`**, **`.max`** [0,1],
  **`.notVisibility`**, **`PatternResult.startRepetition`** — voorrang,
  vooruitkijken, zichtbaarheid en herhaling. Niet per stuk uitgezocht.

*Onderhoud van de kennisbank*

- **`KnowledgeBase.cleanup`** [void] en **`Inference.keep`** [false,true] —
  het opruimen van de memoïsatie, dat pas begint boven `MAX_LOGIC_MEMOIZ`
  ingangen. Geen test komt daar kennelijk aan toe. Weghalen verandert geen
  uitkomst, alleen het geheugengebruik; daarmee is het een **ongeteste
  voorziening**, geen fout.
- **`KnowledgeBase.endParsing`** [void] — zet één veld op `null`.

*Datum en tijd*

- **`NPeriod.checkOrder`** [0,1] — weigert een periode met een dubbele eenheid
  of eenheden in de verkeerde volgorde (`throw new DateTimeException`).
  **Gemeten:** de enige test hiervoor staat in commentaar —
  `tests/datetimeTest.nl:65`: `// P1D1Y T1M = x ? // units out of order (D
  before Y) -> parse error`. De weigering is dus bedoeld, beschreven, en niet
  getoetst. Vermoedelijk omdat een `.nl`-test geen verwachte parseerfout kan
  uitdrukken. **Dit is de concreetste van de groep**: een JUnit-test van vijf
  regels die `P1D1Y` aanbiedt en een fout verwacht.

---

## B-021 — 24 methoden lijken ongetest doordat PIT een JVM hergebruikt

**Status: vermoeden** (de verklaring); dat deze 24 aan het patroon voldoen is
gelezen

**Wat ze gemeen hebben.** Elke methode in groep D wordt uitgevoerd tijdens het
opbouwen van de basis-kennisbank of het laden van een import, en het resultaat
wordt daarna in een statisch veld bewaard: `CACHE`, `CACHE1`, `CACHE2`,
`IMPORT_MAP`, of `KnowledgeBase.BASE` zelf. **Gemeten** met `rg`: de verkorte
fabrieksmethoden `Pattern.a/n/o/s/c/k/t` worden aangeroepen in
`KnowledgeBase.java:147-192` (het opbouwen van de basis) en in `Rule.java:54`.

**Duiding.** PIT start niet voor elke mutant een nieuwe JVM. Een test-JVM
handelt een reeks mutanten af en wisselt de gemuteerde klasse in terwijl de
statische toestand van de vorige mutant blijft staan. Code die alleen bij de
eerste keer loopt — en daarna uit een cache komt — draait dus in de
dekkingsmeting wél (de methode telt als gedekt) maar met de mutant erin níét
meer. De mutant kan dan niet gedood worden, wat de tests ook controleren.

Als dit klopt, zijn deze 24 geen uitspraak over de tests maar over het
instrument, en geldt hetzelfde voor een onbekend deel van de 501 overlevenden
van de gewone PIT-run. Dat `ResourceImportResolver.resolve` `null` kan
teruggeven zonder dat iets faalt is hiervoor het sterkste argument: zonder
werkende import slaagt geen enkele test.

**Hoe te toetsen.** Draai Descartes op één van deze klassen met één draad en
een doel dat zo klein is dat de mutant de eerste is in een verse JVM; wordt hij
dan wél gedood, dan is het vermoeden bevestigd. Of zoek in de documentatie van
PIT naar het hergebruik van test-JVM's ("minions") en de omgang met statische
initialisatie.

---

## Wat deze lens naast PIT toevoegt, na het lezen

Descartes gaf een lijst die een mens kan lezen: 80 methoden in plaats van 501
mutanten. Maar de lijst sorteert zichzelf níét op naam, zoals de eerste versie
van dit bestand beweerde. Van de 80 zijn er na lezen 24 over die de semantiek
raken, en één daarvan (`NPeriod.checkOrder`) heeft een test die klaarstaat in
commentaar. De rest is instrument (24), meetgrens (9), ontwerp (8) of weergave
(15).
