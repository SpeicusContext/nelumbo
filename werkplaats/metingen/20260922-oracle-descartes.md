# Oracle-lens, eerste instrument — pseudo-geteste methoden (Descartes)

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22, 00:24:09 – 00:34:05 (+02:00) |
| Commando | `./gradlew -I werkplaats/lenzen/diepte.init.gradle.kts pitest -PlensDiepteDoel='org.modelingvalue.nelumbo.*' -PlensDiepteUitgesloten='org.modelingvalue.nelumbo.tools.*' -PlensDiepteEngine=descartes`, daarna `python3 werkplaats/lenzen/oracle_descartes.py <mutations.xml>` |
| Instrument | PIT 1.30.0 met de engine Descartes 1.3.4 (`eu.stamp-project:descartes`): vervangt de hele inhoud van een methode door een vaste teruggeefwaarde (`null`, `true`, `false`, `0`, `1`, `""`, `"A"`, leeg) of door niets bij `void` |
| Doel | de klassen van het wortelproject onder `org.modelingvalue.nelumbo`, zonder het pakket `tools` |
| Tests | **alleen de tests van de kern** (`org.modelingvalue.nelumbo.test.*`), zonder `KnownBugsTest` en `SudokuExamplesTest`. De tests van `cli`, `lsp/server`, `mcp` en `website` draaien hier niet mee. |
| Code | gelijk aan `develop` `34b11881`; build-scripts van het project ongewijzigd |

Vooraf is op één klasse (`logic.Equal`) gemeten dat Descartes 1.3.4 met PIT
1.30.0 samenwerkt: 6 mutanten, 124 testuitvoeringen, exit-status 0.

## Uitkomst

Gradle exit-status 0, `BUILD SUCCESSFUL in 9m 54s`. 1227 mutanten, 19 655
testuitvoeringen. Per status: `KILLED` 795, `TIMED_OUT` 10, `SURVIVED` 162,
`NO_COVERAGE` 260.

Indeling per methode (een overload telt als eigen methode):

| vakje | betekenis | methoden |
|---|---|---|
| getest | gedekt, elke extreme mutant wordt opgemerkt | 644 |
| deels getest | gedekt, een deel van de mutanten overleeft | 38 |
| pseudo-getest | gedekt, **alle** extreme mutanten overleven | 80 |
| niet gedekt | geen test voert de methode uit | 180 |
| **totaal** | | **942** |

Van de 762 gedekte methoden is 10,5% pseudo-getest en 5,0% deels getest.

### Per pakket

| pakket | getest | deels | pseudo | niet gedekt |
|---|---|---|---|---|
| `syntax` | 94 | 6 | 21 | 41 |
| (wortelpakket) | 112 | 2 | 24 | 35 |
| `logic` | 141 | 16 | 9 | 54 |
| `patterns` | 86 | 7 | 15 | 18 |
| `lang` | 128 | 6 | 10 | 19 |
| `datetime` | 31 | 1 | 1 | 6 |
| `collections` | 27 | 0 | 0 | 5 |
| `strings` | 7 | 0 | 0 | 1 |
| `rationals` | 10 | 0 | 0 | 1 |
| `integers` | 8 | 0 | 0 | 0 |

### De 80 pseudo-geteste methoden

Tussen haken de extreme mutanten die overleefden.

**Wortelpakket (24):** `KnowledgeBase.endParsing:405` [void], `.cleanup:465`
[void], `.register:623` [void], `.register:629` [void], `.getType:633` [null],
`.lambda$knowledgeBase$27:652` [null], `KnowledgeBase$Inference.keep:103`
[false,true], `NelumboConstructor$Finder.find:52` en `:85` [null],
`NelumboFunctorField$Finder.find:50` en `:71` [null],
`NelumboMethod$Finder.find:54` en `:79` [null], `Node.toString:309`
["","A",null], `Node.deparse:685` [void], `ResourceImportResolver.resolve:34`
[null], `.lambda$resolve$0:41` [void], `.canHandle:56` [false,true],
`.getResourcePath:60` ["","A",null], `U.calcAreAssertsEnabled:38` [false,true],
`U.numLines:44` [0,1], `U.printTokens:98`, `U.printResults:107`,
`U.printNode:117` [void]

**`syntax` (21):** `ParseContext.type:296` [null],
`ParseExceptionHandler.nrOfExceptions:28` [0,1],
`ParseState.lambda$setLeftPrecedence$3:213` [null], `.expectedTokens:355`
["","A",null], `.lambda$expectedTokens$8:356` [null],
`.lambda$expectedTokens$10:358` ["","A",null], `.printLookahead:404` en `:412`
[void], `.max:424` [0,1], `.notVisibility:728` [null],
`ParserResult.evaluate:78` [void], `PatternResult.startRepetition:132` [void],
`.setNodes:196` [void], `Token.setPrevious:100`, `.setPreviousAll:107`,
`.setStateContext:347`, `.setTextMatch:391`, `.deparse:415` [void],
`Token.isLitteralNode:387` [false,true],
`Tokenizer$TokenizerResult.checkAssertions:138`, `.checkToken:150` [void]

**`patterns` (15):** `AlternationPattern.string:123`,
`NodeTypePattern.string:126`, `OptionalPattern.string:94`,
`RepetitionPattern.string:128`, `SequencePattern.string:134` [0,1],
`NodeTypePattern.variable:65` [null], `Pattern.a:40`, `.n:44`, `.o:60`,
`.s:68`, `.c:72`, `.k:80`, `.t:92` [null], `RepetitionPattern.setTypes:86`
[null], `TokenTextPattern.isKeyword:75` [false,true]

**`lang` (10):** `Functor.of:61`, `.setOriginal:113`, `.constructedType:169`
[null], `Lambda.doGetBinding:83` [false,true], `Type.predefined:82`,
`.group:191`, `.typeVariables:271`, `.lambda$typeMatcher$3:425` [null],
`Type.lambda$rawName$5:538`, `Variable.baseName:95` ["","A",null]

**`logic` (9):** `BinaryPredicate.predicate1:33`, `.predicate2:37` [null],
`.order:106`, `.flip:120` [false,true], `Equal.eq:97` [null],
`NBoolean.isUnknown:72` [false,true], `Query.args:90` [null],
`Query.lambda$setBinding$0:123` [null], `When.toString:108` ["","A",null]

**`datetime` (1):** `NPeriod.checkOrder:149` [0,1]

## Grenzen van deze meting

- Eén run. De herhaalbaarheid is voor deze engine niet gemeten.
- **Alleen de tests van de kern.** Een methode die hier pseudo-getest is kan
  door de tests van een andere module wél gecontroleerd worden. Gemeten met
  `rg`: `ParserResult.evaluate` wordt ook aangeroepen vanuit
  `cli/.../InferenceDeadlineTest` en `lsp/.../QueryEvaluatorSeedingTest`.
- Een pseudo-geteste methode is geen vastgesteld gat: weghalen van een methode
  die alleen afdrukt, logt of een hulpwaarde berekent verandert het
  waarneembare gedrag niet.
- Descartes maakt alleen mutanten voor methoden waarvan het de teruggeefwaarde
  kan vervangen; niet elke methode van de kern zit in de 942.
- De omgekeerde vraag van de oracle-lens — is de verwachte waarde in de test
  zélf juist? — beantwoordt dit instrument niet.
- Het rapport staat onder `build/` en is niet bewaard in versiebeheer.
