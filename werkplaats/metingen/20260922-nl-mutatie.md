# Diepte-lens voor Nelumbo zelf — mutatie op de standaardbibliotheek

Dit bestand legt vast wat gemeten is, zonder duiding.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 |
| Commando | `python3 werkplaats/lenzen/nl_mutatie.py` |
| Onderwerp | de stdlib-modules onder `src/main/resources/org/modelingvalue/nelumbo/<module>/<module>.nl` |
| Orakel | de tien testbestanden van het project onder `.../tests/*.nl`, met hun verwachte uitkomsten |
| Methode | een gemuteerde kopie van één stdlib-bestand vóór het origineel op het classpath; de CLI draait daarmee alle testbestanden |
| Vlaggen | `-ea`, `-DPARALLEL_COLLECTIONS=false` |
| Code | `develop` `34b11881`; de boom van het project ongewijzigd, alles in een tijdelijke map |

Dit is de eerste lens in deze werkplaats die géén Java meet. JaCoCo meet de
interpreter, PIT muteert bytecode; de 398 regels stdlib-productiecode die in
Nelumbo zelf geschreven zijn, bleven tot nu toe buiten elke meting.

## Werkt het instrument

- **De schaduw werkt.** Gemeten: `a>b <=> gt(a,b)` omgedraaid naar `gt(b,a)`
  geeft met de gemuteerde kopie vooraan negen mismatches en exit 1; zonder die
  kopie nul mismatches en exit 0.
- **Controle-run vooraf.** Zonder mutant moeten de tien testbestanden schoon
  zijn. Zijn ze dat niet, dan stopt de lens met exit 2 — anders meet elke
  uitslag daarna iets anders dan de mutant.
- **Drie fouten in het instrument, alle gevonden en hersteld:**
  1. De mutatie `<=` → `>=` verminkte de regeloperator `<=>` tot `>=>`. 31 van
     de 43 mutanten parseerden daardoor niet.
  2. Declaraties lopen over meerdere regels; de vervolgregels bevatten zelf
     geen `::=`, dus een filter dat alleen daarop let liet ze door en muteerde
     patroongaten als `<Integer>` tot `<Integer<`. Nu wordt het hele blok
     overgeslagen, en worden `<…>`-gaten en `"…"`-teksten gemaskeerd.
  3. De vervanging werd uitgevoerd door de regex opnieuw te laten zoeken vanaf
     het gevonden teken. De patronen dragen een lookbehind, die daar niets meer
     vindt: acht "mutanten" waren ongewijzigde kopieën die altijd overleven en
     de score drukten. Nu positioneel vervangen, met een bewaker die een
     mutant zonder verschil hard afkeurt.

## Uitkomst

| module | mutanten | gedood | overleefd | parseert niet |
|---|---|---|---|---|
| `datetime` | 30 | 8 | 20 | 2 |
| `collections` | 18 | 3 | 5 | 10 |
| `integers` | 12 | 10 | 2 | 0 |
| `rationals` | 12 | 12 | 0 | 0 |
| `strings` | 4 | 0 | 0 | 4 |
| `logic` | 2 | 0 | 1 | 1 |
| `lang` | 0 | 0 | 0 | 0 |
| **totaal** | **78** | **33** | **28** | **17** |

Van de 61 mutanten die parseerden is **54% gedood**.

`lang` levert geen mutanten: dat bestand bevat alleen declaraties en geen
regels.

### Overlevenden in `logic`, `collections` en `integers`

| plek | mutatie |
|---|---|
| `logic.nl:40` | `l1=l2 <=> eq(l1, l2)` → `eq(l2,l1)` |
| `collections.nl:58` | `s1 > s2 <=> subset(s2, s1)` → `s1 < s2 …` |
| `collections.nl:58` | idem → `subset(s1,s2)` |
| `collections.nl:66` | `s1 <= s2 <=> s1 < s2 \| s1 = s2` → `s1 > s2 \| …` |
| `collections.nl:67` | `s1 >= s2 …` → `s1 <= s2 …` |
| `collections.nl:67` | idem → `… s1 < s2 \| s1 = s2` |
| `integers.nl:26` | `a>b <=> gt(a,b)` → `a<b <=> gt(a,b)` |
| `integers.nl:27` | `a<b <=> gt(b,a)` → `a>b <=> gt(b,a)` |

De twintig overlevenden in `datetime` zijn van dezelfde soort: de
vergelijkingsoperatoren van `NDateTime`, `NDate`, `NTime` en `NPeriod` zijn
vrijwel alle om te draaien zonder dat een test het merkt.

## Grenzen van deze meting

- Eén run per mutant.
- Zeventien mutanten parseren niet en tellen nergens in mee. Bij `strings`
  zijn dat er vier van de vier, dus over die module zegt deze meting niets.
- Alleen de tien testbestanden onder `tests/` dienen als orakel. De
  `examples/` en de JUnit-tests in Java draaien niet mee; een mutant die daar
  wel zou opvallen heet hier "overleefd".
- De mutaties raken alleen vergelijkingen, rekentekens en argumentvolgorde.
  Precedenties, patroondeclaraties en `@`-bindingen naar Java-klassen worden
  niet gemuteerd.
- Een overlevende mutant kan equivalent zijn; dat is hier niet per geval
  onderzocht.
