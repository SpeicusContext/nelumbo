# Vorm-lens, testcode-kant — zijn de tests zelf correct geschreven?

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `java werkplaats/lenzen/VormTestcode.java src/test/java lsp/server/src/test/java cli/src/test/java mcp/src/test/java website/src/test/java` |
| Instrument | eigen programma op javac's Tree API (`com.sun.source`), enkel bestand, geen build en geen afhankelijkheden |
| Bereik | de testcode van alle vijf modules met tests |
| Code | `develop` `34b11881` |

Deze lens is de aanvulling op `20260921-vorm-spotbugs.md` en
`20260921-vorm-errorprone.md`: die twee kijken naar productiecode, deze naar de
tests. De invarianten komen uit `meta/testing/philosophy.md` §Test quality
invarianten (dotfiles).

## Werkt het instrument — falsificatie

Een testbestand met één opzettelijke schending per invariant is door de lens
gehaald. **Eerste poging: zeven van de acht gevangen.** "Assertion roulette"
vuurde niet. Twee fouten in het instrument, beide gecorrigeerd:

1. De teller van kale asserties stond in `scan()`, die bij elke recursiestap
   draait, en werd daar telkens op nul gezet. De controle staat nu één keer
   per testmethode.
2. "Heeft deze assertie een boodschap?" werd gemeten als "er staat ergens een
   tekenreeks tussen de argumenten". Daardoor gold `assertNotNull("")` als
   voorzien van een boodschap terwijl die tekenreeks de geteste waarde is. Nu
   via een tabel met de ariteit van elke JUnit-assertie zonder boodschap;
   meer argumenten dan dat betekent een boodschap.

**Na correctie: alle acht gevangen**, en het geval dat níét gemeld mag worden —
een test die via een helper asserteert — bleef terecht buiten de lijst.

## Uitkomst

| | |
|---|---|
| testklassen | 27 |
| testmethoden | 239 |
| bevindingen | 26 |

| invariant | bevindingen |
|---|---|
| elke test heeft verificatie | **0** |
| geen lege testmethode | **0** |
| geen altijd-ware assertie | **0** |
| geen stille skip (`if (…) return;`) | **0** |
| geen brede catch (`Exception`, `Throwable`) | **0** |
| geen assertion roulette (>10 kale asserties) | **0** |
| geen `Thread.sleep` in een test | 2 |
| klasse-javadoc aanwezig | 24 |

De twee `Thread.sleep`: `website/…/LspWebSocketTest.java` regel 129 (500 ms) en
166 (250 ms), beide in een lus die op een WebSocket-antwoord wacht.

De 24 zonder klasse-javadoc zijn alle testklassen op drie na.

## Grenzen van deze meting

- Drie invarianten uit de tabel worden niet getoetst, en dat staat ook in de
  uitvoer van het programma: mock-tautologie (dit project mockt niet), magic
  numbers (te veel oordeel; een getal in een assertie is in een taal-testsuite
  vaak de specificatie zelf) en runtime source-inspectie.
- De lens leest de broncode zonder typen op te lossen (`parse`, geen
  `analyze`). "Is dit een assertie" gaat op de naam van de aanroep; een eigen
  methode die `assertIets` heet telt mee.
- Verificatie via een helper wordt herkend door de aanroepgraaf te volgen tot
  een vast punt. Een helper die via een lambda of reflectie asserteert wordt
  niet gevonden.
- Alleen Java-testcode. De e2e-tests in TypeScript (Playwright) vallen
  erbuiten.
