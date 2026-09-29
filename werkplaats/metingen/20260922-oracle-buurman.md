# Oracle-lens — hangt een antwoord af van zijn buren?

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `java -cp "<klassen>" werkplaats/lenzen/OracleBuurman.java --map <map>` |
| Instrument | eigen programma, roept `NelumboEvaluator.evaluate` aan — de ingang die de MCP-server en de LSP ook gebruiken |
| Methode | per bestand: het hele bestand evalueren, en daarna per query alleen de niet-query-regels plus díe ene query. Het feitelijke antwoord wordt vergeleken, niet of het aan de verwachting voldeed. |
| Code | `develop` `34b11881`; klassen uit `build/classes/java/main` |

**De eigenschap in één zin:** het antwoord op een query hangt af van de
declaraties, feiten en regels in het bestand, niet van welke andere queries
erbij staan. Dit is een metamorf orakel: het kent het juiste antwoord niet,
maar wel een relatie die hoe dan ook moet gelden.

## Werkt het instrument — falsificatie en controle

1. **De eigen repro van het project** voor deze bug
   (`bugs/neighbor-query-changes-result.nl`) laat de evaluator in zijn geheel
   crashen; die kon dus niet als falsificatie dienen. Het programma vangt de
   crash nu en meldt hem in plaats van zelf te vallen.
2. **Vals alarm gevonden en hersteld.** De eerste versie meldde een afwijking
   in `examples/max.nl`. Die kwam van het instrument zelf: elke regel met een
   `?` gold als query, terwijl Nelumbo datzelfde teken gebruikt voor de
   ternaire operator (`T ::= <Boolean> ? <T> : <T>`) en in regels die daarvan
   gebruikmaken. Bij het isoleren werden die regels weggegooid en kon `max`
   niet meer berekend worden. Nu geldt een regel als query wanneer het
   vraagteken achteraan staat — hooguit gevolgd door de verwachte bindingen —
   en de regel geen `::=` of `<=>` bevat. Na de correctie meldt `max.nl` niets.
3. **Bewaker op de bewaker:** wijkt het aantal queries dat de engine in een
   bestand vindt af van het aantal dat deze splitsing telt, dan wordt het
   bestand overgeslagen met die reden. Zonder die controle zou een verkeerde
   splitsing stilzwijgend als uitkomst gelden.
4. **Controle in beide richtingen.** Met de standaardinstelling vindt de lens
   één afwijking; met `-DPARALLEL_COLLECTIONS=false` nul over dezelfde 314
   queries. De lens vuurt dus, en zwijgt wanneer de vermoedelijke oorzaak
   wordt weggenomen.

## Uitkomst

| verzameling | bestanden | queries los herhaald | afwijkingen | overgeslagen |
|---|---|---|---|---|
| `tests/` | 8 | 314 | **1** | 2 |
| `tests/` met `-DPARALLEL_COLLECTIONS=false` | 8 | 314 | **0** | 2 |
| `examples/` (zonder sudoku) | 14 | 71 | 0 | 5 |
| `bugs/` | 16 | 21 | 0 | 9 |

### De afwijking

Bestand `tests/collectionsTest.nl`, query `[1,2,2,3]map[i](i+1)=l`:

| context | antwoord |
|---|---|
| met de andere queries erbij | `[(l=[3])][..]` |
| alleen, zonder de andere queries | `[(l=[2,3,3,4])][..]` |

Het antwoord zonder buren is het antwoord dat het bestand zelf als verwachting
noemt.

### Overgeslagen, met reden

- 7 bestanden bevatten een scope-blok `{ }`; regelgewijs splitsen is daar niet
  geldig.
- 6 bug-repro's laten de evaluator in zijn geheel crashen:
  `empty-set-branch-in-map-lambda.nl`, `neighbor-query-changes-result.nl`,
  `nondeterministic-inference.nl` (alle drie `IllegalArgumentException:
  argument type mismatch`), `integers-div-zero.nl` en
  `rational-zero-factor.nl` (`ArithmeticException: BigInteger divide by
  zero`), `speculative-guard-index-crash.nl` en
  `where-filter-npe-in-recursion.nl` (`ClassCastException: Variable cannot be
  cast to List`).
- 2 overige: `comment-after-operator.nl` (telling wijkt af),
  `guard-on-continuation-line-dropped.nl:24`.

## Los gemeten: wat een HTTP-client krijgt

De crashes hierboven zijn nagemeten aan de echte servicelaag,
`EvalService.eval(body, "application/json", false)` — dezelfde klasse die de
website en `cli --server` gebruiken, met `KnowledgeBase.BASE` en 30 s deadline:

| invoer | uitkomst |
|---|---|
| `tests/integersTest.nl` | HTTP-status 200, met de queries in de body |
| `2/1=x ?` | HTTP-status 200 |
| `1/0=x ?` | geen antwoord: `ArithmeticException: BigInteger divide by zero` komt uit de service |
| `1/(1-1)=x ?` | idem |
| `bugs/where-filter-npe-in-recursion.nl` | geen antwoord: `IllegalArgumentException: argument type mismatch` |

De invoer voor de laatste drie is drie regels lang:
`import nelumbo.integers`, `Integer x`, `1/0=x ?`.

## Grenzen van deze meting

- Eén run per bestand.
- Het splitsen is regelgebaseerd; bestanden met een scope-blok en queries over
  meerdere regels vallen erbuiten (7 van de 46).
- Een metamorf orakel toetst een relatie, geen waarheid: een fout die in beide
  contexten hetzelfde verkeerde antwoord geeft, wordt niet gevonden.
- De HTTP-meting is aan de servicelaag gedaan, niet over een echte socket. Wat
  de webserver ervan maakt (status 500, en wat er in de body komt) is niet
  gemeten.
