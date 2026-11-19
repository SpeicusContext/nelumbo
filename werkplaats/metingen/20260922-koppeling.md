# Koppeling- en dekking-lens — de met de hand bijgehouden lijsten

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `python3 werkplaats/lenzen/koppeling.py` |
| Declaratie | `werkplaats/lenzen/koppeling.toml` — welke leemtes bewust zijn, elk met de plek waar het project dat zelf zegt |
| Code | `develop` `34b11881` |
| Instrument getoetst | 16 tests in `test_koppeling.py`, elk met één ingevoerde schending op een nagebouwde projectboom |

Als verwijzing telt een aanroep van `exampleResource("…")`, `testResource("…")`
of `bugResource("…")` in een testklasse, buiten commentaar; voor de catalogus
een tekenreeks `"examples/….nl"`. Een aanroep in een methode onder `@Disabled`
telt als verwijzing, niet als uitvoering.

## Uitkomst

| eigenschap | op schijf | voldoet |
|---|---|---|
| K1 — elk voorbeeld wordt door een test uitgevoerd | 29 | 16 |
| K2 — elk voorbeeld staat in de MCP-catalogus | 29 | 24 |
| K3 — elke bug-repro wordt door een test uitgevoerd | 25 | 25 |
| K4 — elk bestand in `tests/` wordt door een test uitgevoerd | 10 | 10 |
| K5 — elke verwijzing wijst naar een bestaand bestand | 79 verwijzingen | 79 |
| D1 — elke stdlib-module heeft `.nl`, documentatiepagina en testbestand | 7 | 7 |

Exit-status 1: één ongedeclareerde leemte.

### Gedeclareerde leemtes (17, conform)

| bestanden | K1 | K2 | waar het project het zegt |
|---|---|---|---|
| `sudoku-9x9`, `sudoku-9x9-smart`, `sudoku-4x4`, `sudoku-4x4-smart` | ✗ | ✗ | `CLAUDE.md` §Testing: "NONE is registered in ExampleCatalog/ExamplesTest". `SudokuExamplesTest` verwijst er wel naar, elke methode onder `@Disabled`. |
| `sudoku-4x4-csp` | ✗ | ✗ | de kop van het bestand: "CLI-only", "STATUS (2026-09-11): BLOCKED" |
| `evenAssignment`, `familyAssignment`, `maxAssignment`, `maxFibAssignment`, `powerAssignment`, `ternaryAssignment`, `transformationAssignment` | ✗ | ✓ | `ExampleCatalog.java:58-64`: "exercise template for … rules left for the student" |

De zeven oefensjablonen zijn met de CLI gedraaid
(`-DPARALLEL_COLLECTIONS=false`, `-q`): alle zeven exit-status 1, tussen 1 en 6
niet gehaalde verwachtingen per bestand, elke met `found [..][..]`.

### Ongedeclareerde leemte (1)

`examples/koningsdag.nl` staat in de MCP-catalogus (regel 53: "calendar decision
rule: Dutch King's Day date shifts from Apr-27 to Apr-26 if it falls on
Sunday") en wordt door geen enkele test uitgevoerd. Met de CLI gedraaid:
exit-status 0, geen niet gehaalde verwachtingen.

## Los opgemerkt

De `CLAUDE.md` van het project noemt vier sudoku-voorbeelden; op schijf staan
er vijf (`sudoku-4x4-csp.nl` is de vijfde).

## Grenzen van deze meting

- De controle herkent de drie helper-aanroepen die het project nu gebruikt.
  Een test die een `.nl`-bestand op een andere manier laadt, ziet hij niet; dat
  bestand zou ten onrechte als ongetest gemeld worden.
- "Uitgevoerd door een test" zegt niet dat de test iets zinnigs controleert.
- De TypeScript-tests (Playwright) en de tests van `cli`, `lsp`, `mcp` en
  `website` zijn niet doorzocht op verwijzingen naar voorbeelden.
- D1 toetst alleen het bestaan van de drie bestanden, niet hun inhoud.
