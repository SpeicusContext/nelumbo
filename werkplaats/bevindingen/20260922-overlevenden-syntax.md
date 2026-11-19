# De overlevenden in `syntax`, gelezen

De 104 overlevende mutanten in 43 methoden van het pakket `syntax` die niet al
als pseudo- of deels getest gelezen waren. Bron: de PIT-run van de kern
(`werkplaats/metingen/20260921-diepte-kern.md`). Alles hieronder is duiding,
tenzij er "gemeten" bij staat.

`syntax` is met 733 mutanten het grootste pakket van de kern en met 59% het
laagst scorende. Na lezen valt dat grotendeels uiteen in twee dingen die géén
gat zijn — zie B-035.

---

## B-032 — de positieberekening van een token is vrijwel ongecontroleerd

**Status: vermoeden** (gelezen, niet getoetst) — *de zwaarste van dit bestand*

**Gemeten:** in `Token.<init>` (`syntax/Token.java:67-83`) overleven 9 van de
12 mutanten. Het gaat om vrijwel elke rekenregel:

| regel | mutatie die overleeft |
|---|---|
| 77 | `lineEnd = line + numLines` → aftrekken |
| 78 | `lastLine = numLines == 0 ? lineEnd : lineEnd - 1` — het rekenen én de voorwaarde |
| 80 | `positionEnd`, de hele uitdrukking: drie rekenmutanten en twee omgedraaide voorwaarden |
| 81 | `lastPosition = positionEnd - 1` → optellen |

**Duiding.** Dit zijn de velden waarmee een token zegt waar het staat: op welke
regel het eindigt, op welke kolom, hoeveel tekens het beslaat. Ze bepalen waar
een foutmelding wijst (`file:line:col`), waar de editor een markering zet, en
welk bereik de LSP terugstuurt voor kleuring, hover en go-to-definition.

Dat bijna elke rekenregel omgekeerd mag worden zonder dat één test faalt,
betekent dat geen kern-test de *positie* van iets controleert — alleen de
inhoud. De tak `numLines == 0` tegenover meer dan nul is de scheiding tussen
een token binnen één regel en een token dat over regels heen loopt (een
blok-commentaar, een meerregelige tekenreeks). Die tak kan worden omgedraaid.

**Verband.** `TokenizerTest` bestaat wel degelijk, en de drie `assert`-regels in
`Tokenizer.checkToken` controleren precies dit — maar die gaan nooit af
(B-018, groep C) omdat ze de posities vergelijken met de bron zoals de
tokenizer die zelf berekende. Het is een controle die met de code meedraait in
plaats van ertegenin.

**Hoe te toetsen.** Een JUnit-test die een bron met een blok-commentaar over
drie regels tokeniseert en per token `line()`, `position()`, `lineEnd()` en
`positionEnd()` tegen met de hand getelde waarden legt. Dat is een orakel: de
verwachte waarden komen uit het tellen, niet uit de code.

---

## B-033 — de foutmelding bij een onverwacht token is ongecontroleerd

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** drie plekken samen:

- `ParseException.lastToken` en `.firstToken` (3 van 7 en 3 van 6): de
  grensvoorwaarde `elements.length > 0`, de null-controle, en de lus die
  layout-tokens (witruimte, commentaar) overslaat — alle omkeerbaar.
- `ParseException.<init>` (5 van 7): `line`, `position`, `index`, de berekende
  `length` (twee rekenmutanten) en `fileName` — de velden die samen
  `file:line:col` vormen.
- `ParseState.parse:333`: de aanroep `result.addException(new ParseException(
  "Unexpected token " + token + ", expected " + …))` kan helemaal weg; en op
  regel 322 mag `return false` een `true` worden.

**Duiding.** De diagnostiek van de parser — wáár de fout zit en wat er verwacht
werd — wordt door geen kern-test nagelopen. Dat past bij B-018 groep B
(`expectedTokens` is pseudo-getest) en bij wat het project zelf als open punt
noemt: de `CLAUDE.md` vermeldt "misleading undeclared-variable diagnostics" als
een van de acht bugs die bij het schrijven van de sudoku-oplosser bovenkwamen.

Een `.nl`-testbestand kan geen verwachte parseerfout uitdrukken — dezelfde
beperking die `NPeriod.checkOrder` ongetest laat (B-020). De
`ParseException`-velden zijn wel vanuit JUnit te toetsen.

---

## B-034 — twee plekken waar een tak nooit geraakt wordt

**Status: vermoeden**

- **Het splitsen van tokens.** In `ParseState.tokenTextNext` overleven 9 van de
  40 mutanten, waaronder de grenzen van drie lussen: `i > 0` bij het afsplitsen
  van een operator (regel 599), `text.length() > 1` (614) en
  `conn.length() < text.length()` (616). Dit is het mechanisme waarmee `a+b`
  zonder spaties uiteenvalt en waarmee aaneengesloten groepen werken. De
  grenzen ervan — een operator van één teken, een naam van één teken, een
  voorvoegsel even lang als de naam — komen in geen test voor. Sluit aan op
  B-024.
- **Herstel na een fout.** `ParseState.parse:307-322`: het pad dat na een
  parseerfout binnen een herhaling naar het eind van de regel doorschuift om
  verder te kunnen. Drie omgedraaide voorwaarden overleven. Dat pad bestaat om
  ná een fout nog zinnige meldingen te kunnen geven; geen test komt er.

---

## B-035 — 60 van de 104 overlevenden zeggen niets

**Status: getoetst** (gelezen, 2026-09-22) — vastgelegd zodat niemand ze
opnieuw najaagt, en omdat ze de lage score van `syntax` verklaren.

**Twee patronen, samen het merendeel:**

1. **Een `void`-aanroep die een veld vult dat de kern niet uitleest (± 25).**
   `token.setStateContext(...)`, `pre.setTextMatch(...)`,
   `result.addSplit(...)`, `printLookahead(...)`, `tokenTypeStates(...)`,
   `PatternResult.clear` deels, `Token.connect`, `PatternResult.setNodes`,
   `TokenizerResult.<init>`. Deze schrijven de koppeling token↔knoop en de
   ontleedtoestand weg. De kern gebruikt die niet; de editor en de LSP wel.
   Dit is dezelfde groep als B-018 groep E, nu vanuit de gewone engine gezien:
   **het is een grens van de meting, geen gat in het project.** De tests van
   `lsp/server` draaiden niet mee.

2. **Een getter die zijn veld teruggeeft (± 16).** `ParseState.isKeyword`,
   `.visibility`, `Token.isTextMatch`, `.isKeyword`, `.hashCode`,
   `TokenType.isLayout`, `.isVariableContent`, `.isNotMatched`,
   `ParseException.line`, `.position`, `.length`, `ParseContext$2.precedence`,
   `ParseContext$3.token`. PIT vervangt de teruggeefwaarde door een vaste
   waarde; wordt de getter alleen aangeroepen in code die de uitkomst niet
   controleert, dan overleeft dat. `TokenType.isLayout` is de uitzondering die
   opvalt: layout-tokens zijn witruimte en commentaar, en of iets layout is
   bepaalt of het bij het ontleden wordt overgeslagen. Dat "altijd waar" én
   "altijd onwaar" beide overleven is moeilijk te rijmen met werkende
   tokenisatie — mogelijk valt dit onder B-021 (eenmalig, statisch
   geïnitialiseerd).

**Resteert (± 19):** `ParseContext.preParse`, `.register`, `.finish`, `.clear`,
`ParseState.<init>`, `.lookahead` (de diepte-grens van het vooruitkijken:
`depth++ < LOOK_AHEAD` en `max(next) <= max`), `.merge`, `.checkForConflict`
(het opsporen van twee functors die elkaar in de weg zitten),
`.tokenTypeNext`, `Parser.parse` (twee), `.parseEvaluate`, `.parseNode`,
`ParserResult.roots`, `PatternResult.postParse` (de controle op "circulaire
objectconstructie"), `.addException`, `Token.toString`, `TokenType.findGroup`,
`Tokenizer.tokenize` (het bijhouden van verticale witruimte).

Twee daarvan verdienen bij gelegenheid een blik: `checkForConflict` meldt een
botsing tussen twee functors, en `postParse:177-179` weigert een circulaire
constructie. Beide zijn foutmeldingen die niemand uitlokt — hetzelfde patroon
als B-028 en B-033.

---

## Wat `syntax` als geheel laat zien

De laagste score van de kern (59% opgemerkt) is voor een groot deel geen
zwakte van de tests maar een eigenschap van de meting: het pakket bedient twee
afnemers, en de tests van de tweede (de editor, de LSP) draaiden niet mee. Wat
overblijft is scherper en kleiner dan het getal suggereert, en het valt samen
in één zin: **`syntax` is getest op wat het oplevert, niet op waar het staat en
niet op wat het weigert.**
