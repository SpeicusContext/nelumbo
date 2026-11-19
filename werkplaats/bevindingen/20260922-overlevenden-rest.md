# De overlevenden in wortelpakket, `lang`, `patterns`, `datetime` en de datatypes

De laatste 126 overlevende mutanten in 66 methoden. Hiermee is elke overlevende
mutant van de kern-run gelezen. Alles hieronder is duiding, tenzij er "gemeten"
bij staat.

---

## B-036 — de tijdslimiet op inferentie is niet getest

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** `KnowledgeBase.isPastDeadline` (`KnowledgeBase.java:330`) heeft 3
van de 5 overlevenden: de grens `>= 0`, de aftrekking
`System.nanoTime() - deadlineNanos` en de voorwaarde `deadlineNanos != 0` mogen
alle omgedraaid worden.

**Duiding.** Dit is de klok die een inferentie afbreekt met
`NelumboTimeoutException`. De website (30 seconden per verzoek), de MCP-server
(10 seconden) en de LSP leunen erop: zonder werkende deadline kan één query een
publieke server laten hangen. Dat de hele voorwaarde omkeerbaar is, betekent
dat geen kern-test een deadline overschrijdt. **Gemeten:** in `cli` bestaat wel
`InferenceDeadlineTest`; die module draaide in deze meting niet mee, dus dit
kan de meetgrens uit B-018 groep E zijn. Het verschil met de rest van die groep
is dat het hier om een veiligheidsmechanisme gaat.

**Hoe te toetsen:** kijk of `InferenceDeadlineTest` de grens zelf raakt, en zo
niet, draai PIT met `targetTests` over de `cli`-tests erbij.

---

## B-037 — het opruimen van de memoïsatie heeft geen enkele test

**Status: vermoeden**, sluit aan op B-031

**Gemeten:** vier plekken rond hetzelfde mechanisme:

- `KnowledgeBase.memoization:459-460`: beide mutanten van de voorwaarde
  `mem[2].size() > MAX_LOGIC_MEMOIZ` overleven, en de aanroep
  `POOL.execute(this::cleanup)` mag weg (3 van 3);
- `KnowledgeBase.lambda$memoization$19:452`: de grens `>= MAX_LOGIC_MEMOIZ_D4`
  waarop de drie lagen doorschuiven;
- `KnowledgeBase.getMemoiz:412`: `memoiz.count++` mag `--` worden — de teller
  die bepaalt wat bewaard blijft;
- `Inference.keep` (pseudo-getest, B-018).

**Duiding.** De memoïsatie is een cache met drie lagen en een opruimer die op
een eigen thread draait. Het geheel — wanneer opruimen begint, wat behouden
blijft, wanneer lagen doorschuiven — wordt door geen test geraakt. Dat is geen
correctheidsfout (een cache weghalen hoort de uitkomst niet te veranderen, zie
B-031), maar wel een ongetest stuk geheugenbeheer in een systeem dat volgens
de eigen documentatie op grote invoer vastloopt.

---

## B-038 — de bootstrap van de kennisbank wordt één keer gedaan en nooit gecontroleerd

**Status: vermoeden**, sterke aanwijzing voor B-021

**Gemeten:** `KnowledgeBase.init` heeft 8 van de 17 overlevenden: in elf regels
achter elkaar mag `init != null ? init.X.get() : leeg` omgedraaid worden.
Idem `resetMemoization`, `merge:374`, `addRule:488-489`, `addFact:519`,
`Type.<init>:130` (`knowledgeBase.register(this)` mag weg), `Functor.init:372`
(`field.set(null, this)` mag weg), `Import.init:55`.

**Duiding.** Dit is het opbouwen van de basis-kennisbank: types, functors,
feiten en regels overnemen van de ouder. Draai je die keuze om, dan begint elke
kennisbank leeg — en dan zou niets meer werken. Dat het overleeft, kan
redelijkerwijs maar één ding betekenen: de code is al gedraaid voordat de
mutant erin ging, en het resultaat staat in `KnowledgeBase.BASE`. Dit is het
duidelijkste voorbeeld van **B-021** en bevestigt dat vermoeden van een tweede
kant.

**Gevolg:** een deel van de 501 overlevenden is onmeetbaar met PIT zoals het nu
draait, niet ongetest. Wie de mutatiescore van de kern leest, moet dat
meewegen.

---

## B-039 — `Node.getBinding`: het samenvoegen van bindingen

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** 5 van de 19 overlevenden in `Node.getBinding`
(`Node.java:438-461`): het filter dat een waarde weggooit als het een `Type` of
een `Variable` is (twee mutanten), de controle `thisVal != null &&
!thisVal.equals(varVal)` die een tegenstrijdige binding afwijst, en de tak voor
twee collecties van gelijke lengte (twee mutanten).

**Duiding.** `getBinding` bepaalt welke variabele aan welke waarde gebonden
wordt bij het vergelijken van een term met een declaratie. De afgewezen tak —
"deze variabele had al een andere waarde" — is de plek waar unificatie hoort te
falen. Dat die omgedraaid kan worden betekent dat geen test een binding heeft
die conflicteert. Samen met B-003 (geneste gelijkheid), B-006 (een generieke
`Struct` bindt niet) en de negen type-methoden uit B-020 is dit de vierde lens
die naar hetzelfde gebied wijst: **variabelebinding in samengestelde termen.**

Dat is het gebied waar ook de enige zichtbare fout zit die ik zelf met de CLI
vond.

---

## B-040 — kleine, concrete gaten in de datatypes

**Status: vermoeden** per geval (gelezen, niet getoetst)

De vier kleine datatype-pakketten scoorden het best (97–99% sterkte). Wat er
overbleef is precies aanwijsbaar:

| plek | wat er niet getest is |
|---|---|
| `rationals.Rationals.gt:103` | de grens `> 0`: twee gelijke breuken vergelijken (`1/2 > 2/4`) |
| `rationals.Rationals.iir:108` | de grens `nrOfUnbound() > 2` |
| `integers.NInteger.toString:60` | de grens waarboven een getal in radix-36 wordt weergegeven |
| `strings.Strings.integer_string:89` | `integer != null` in de `catch` van een onparseerbaar getal |
| `collections.Collections.lambda$sort$3:203` | de vergelijkfunctie bij sorteren: `l.test(x,y)` omgedraaid |
| `datetime.GreaterThan.nominalSeconds:73` | de omrekening dagen → seconden (`* 86400` → delen) |
| `datetime.GreaterThan.infer:38` | de grens `nrOfUnbound > 1` |
| `datetime.NPeriod.build:83` | de grens `length() > 1` |
| `datetime.NTime.flatten` (3) | de recursie door `Optional` en `Iterable` |

**`Collections.sort` springt eruit.** De vergelijkfunctie mag omgedraaid worden
zonder dat een test het merkt: dan sorteert de lijst aflopend in plaats van
oplopend. Een test die `sort` op een lijst van meer dan één element aanroept
zou dit vangen. Samen met B-015 (`map` verliest elementen onder parallelle
collecties) is dit de tweede bevinding in de collectie-operaties.

---

## B-041 — wat in dit deel niets betekent

**Status: getoetst** (gelezen, 2026-09-22). Samen ± 55 van de 126.

- **Weergave (± 20):** `Node.toString` (drie), `Variable.toString` (drie),
  `Type.rawName` (twee), `Functor.string` (vier),
  `TokenTextPattern.name`/`.toString`/`.string` (acht),
  `RenderOptions.isBase`. Hoort bij B-019.
- **Eenmalig of statisch (± 12):** zie B-038, plus
  `NDateTime.literalFunctor`, `NelumboConstructor$Finder.find:71`,
  `U.areAssertsEnabled`.
- **Idempotente zetters (± 8):** `Node.setType`, `Type.setGroup`,
  `Functor.setBinding:540`, `AlternationPattern.setPresedence` en
  `.setIsConnected`, `Functor.name:189` — alle van de vorm "geef `this` terug
  als er niets verandert". Omdraaien geeft een nieuw maar gelijk object.
- **Onbereikbare foutmeldingen (± 6):** `KnowledgeBase.addType:154` ("Native
  type … is not defined in bootstrap"), `Functor.args:280`, `Type.init:698`
  ("Type argument … must be a Variable of type <Type>"),
  `TypeMatcherState.elementMerge:151` ("Non deterministic pattern merge"),
  `AlternationPattern.init:171` en `RepetitionPattern.init:207`. Hetzelfde
  patroon als B-028 en B-033: **niemand test wat het project weigert.**
- **Overig (± 9):** `Node.equals:167`, `MatchState.match:121`,
  `Functor.mostSpecific` (vier, rond lambda-typen),
  `Functor.node2literalRule:474-475` (het nummeren van hulpvariabelen),
  `Functor.createFunctor:422`, `Type.common:598`,
  `RepetitionPattern.state`/`.args`, `TokenTypePattern.*`.

---

## Het leeswerk is af

| deel | omvang | stand |
|---|---|---|
| pseudo-getest (Descartes) | 80 methoden | gelezen |
| deels getest (Descartes) | 38 methoden | gelezen |
| overlevenden `logic` | 54 mutanten | gelezen |
| overlevenden `syntax` | 104 mutanten | gelezen |
| overlevenden wortelpakket, `lang`, `patterns`, `datetime`, datatypes | 126 mutanten | gelezen (dit bestand) |

Alle 501 overlevenden en alle 118 methoden die Descartes aanwees, zijn nu
gelezen. De 12 mutanten die buiten het leesvenster van 45 regels vielen, zijn
apart opgehaald en meegenomen.

## Wat er over de kern als geheel uit komt

Eén zin per bevinding, in volgorde van gewicht:

1. **Vier lenzen wijzen naar variabelebinding in samengestelde termen**
   (B-003, B-006, B-020, B-039) — en dat is het enige gebied waar ik met de
   CLI een zichtbaar verkeerd antwoord kreeg.
2. **Niemand test wat het project weigert** — parseerfouten (B-033),
   tegenstrijdigheid (B-028), periodes in de verkeerde volgorde (B-020),
   circulaire constructie, botsende functors, "type argument moet een
   Variable zijn" (B-041). Een `.nl`-testbestand kan geen verwachte fout
   uitdrukken; dat verklaart het patroon en wijst meteen de oplossing aan.
3. **Posities worden niet gecontroleerd, alleen inhoud** (B-032) — met een
   zelfcontrole die met de code meedraait in plaats van ertegenin.
4. **Een onbekend deel van de score is onmeetbaar, niet ongetest** (B-021,
   B-038): code die één keer draait en daarna uit een cache komt.
5. **Convergentie van recursieve regels is ongetest** (B-027).
