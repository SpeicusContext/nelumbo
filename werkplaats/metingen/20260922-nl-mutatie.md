# Diepte-lens voor Nelumbo zelf — mutatie op de standaardbibliotheek

Dit bestand legt vast wat gemeten is, zonder duiding.

> **HERZIEN 2026-09-22, na een audit op de lens zelf.** De eerste versie van dit
> bestand telde verkeerd. Wat er stond en waarom het onjuist was staat onderaan
> in §Wat hier eerst stond; de tabel hieronder is de tweede meting, met een
> gerepareerd instrument. Kernverschil: **54% werd 59%**, en `integers` blijkt
> niet 10 maar **12 van de 12** te doden.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 (tweede meting, na herstel van de lens) |
| Commando | `python3 werkplaats/lenzen/nl_mutatie.py --toon-overlevenden` |
| Onderwerp | de stdlib-modules onder `src/main/resources/org/modelingvalue/nelumbo/<module>/<module>.nl` |
| Orakel | de tien testbestanden van het project onder `.../tests/*.nl`, met hun verwachte uitkomsten |
| Methode | een gemuteerde kopie van één stdlib-bestand vóór het origineel op het classpath; de CLI draait daarmee alle testbestanden |
| Vlaggen | `-ea`, `-DPARALLEL_COLLECTIONS=false` |
| Code | `develop` `34b11881`; de boom van het project ongewijzigd, alles in een tijdelijke map |
| Eigen toetsing | 27 unit-tests op de lens (`test_nl_mutatie.py`), groen |

Dit is de eerste lens in deze werkplaats die géén Java meet. JaCoCo meet de
interpreter, PIT muteert bytecode; de 398 regels stdlib-productiecode die in
Nelumbo zelf geschreven zijn, bleven tot nu toe buiten elke meting.

## Waaraan een uitslag wordt afgelezen

Aan de **exit-status**, niet aan de tekst van de uitvoer. Bij een val zonder
mismatch volgt één extra meting: dezelfde mutant met een bron die niets doet
dan de module importeren.

| uitslag | betekenis |
|---|---|
| `GEDOOD` | minstens één verwachting brak |
| `GEDOOD-CRASH` | de run viel om, maar de mutant laadt los schoon: de testbestanden veroorzaakten de val |
| `OVERLEEFD` | exit 0 en geen mismatch |
| `VERWORPEN` | de mutant valt ook zonder orakel om — meestal een typefout bij het laden; geen programma, telt niet mee |

## Werkt het instrument

- **De schaduw werkt.** Gemeten: `a>b <=> gt(a,b)` omgedraaid naar `gt(b,a)`
  geeft met de gemuteerde kopie vooraan negen mismatches en exit 1; zonder die
  kopie nul mismatches en exit 0.
- **Controle-run vooraf.** Zonder mutant moeten de tien testbestanden schoon
  zijn, exit 0 én nul mismatches. Zijn ze dat niet, dan stopt de lens met
  exit 2.
- **Levensvatbaarheidstoets per crash-mutant**, zie hierboven.
- **Zes fouten in het instrument, alle gevonden en hersteld.** De eerste drie
  vóór de eerste meting, de laatste drie erna — en juist die drie vervalsten
  de uitslag:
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
  4. **De uitslag werd aan de tekst van de uitvoer afgelezen.** `"Expected
     result"` erin was GEDOOD, anders OVERLEEFD. Een mutant die de CLI laat
     crashen geeft exit 1 met nul mismatches en heette daarmee "overleefd".
     Drie vastgelegde overlevenden waren er zo geen.
  5. **Dezelfde fout als 1, op een andere operator.** `<=>` was uitgesloten,
     `<->` niet: `p1<->p2` werd `p1>->p2`. `logic` had daardoor één
     onzin-mutant naast zijn ene echte.
  6. **Generieke typeargumenten werden gemuteerd.** `Lambda1<E,Boolean> leb`
     is een variabeledeclaratie zonder `::=`; zes van de achttien
     `collections`-mutanten waren onzin als `Lambda1<E,Boolean<`.

  Fout 4, 5 en 6 zijn door een audit gevonden, niet door de lens zelf. Een
  zevende fout is tijdens het herstel ontstaan en meteen gevangen: de
  levensvatbaarheidstoets draaide eerst met een LEEG bronbestand, waardoor de
  stdlib de module lui — dus niet — laadde en de toets altijd slaagde. Die run
  meldde nul verworpen mutanten en 65%. Het enige signaal was dat het getal te
  mooi was.

## Uitkomst

| module | mutanten | gedood | w.v. crash | overleefd | verworpen |
|---|---|---|---|---|---|
| `datetime` | 30 | 8 | 0 | 20 | 2 |
| `collections` | 12 | 4 | 1 | 4 | 4 |
| `integers` | 12 | 12 | 2 | 0 | 0 |
| `rationals` | 12 | 12 | 0 | 0 | 0 |
| `strings` | 4 | 0 | 0 | 0 | 4 |
| `logic` | 1 | 0 | 0 | 1 | 0 |
| `lang` | 0 | 0 | 0 | 0 | 0 |
| **totaal** | **71** | **36** | **3** | **25** | **10** |

Van de 61 mutanten die een programma opleveren is **59% gedood**.

`lang` levert geen mutanten: dat bestand bevat alleen declaraties en geen
regels.

### Overlevenden buiten `datetime`

| plek | mutatie |
|---|---|
| `logic.nl:40` | `l1=l2 <=> eq(l1, l2)` → `eq(l2,l1)` |
| `collections.nl:58` | `s1 > s2 <=> subset(s2, s1)` → `subset(s1,s2)` |
| `collections.nl:66` | `s1 <= s2 <=> s1 < s2 \| s1 = s2` → `… s1 > s2 \| …` |
| `collections.nl:67` | `s1 >= s2 <=> s1 > s2 \| s1 = s2` → `s1 <= s2 <=> …` |
| `collections.nl:67` | idem → `… s1 < s2 \| s1 = s2` |

De twintig overlevenden in `datetime` zijn van dezelfde soort: de
vergelijkingsoperatoren van `NDateTime`, `NDate`, `NTime` en `NPeriod` zijn
vrijwel alle om te draaien zonder dat een test het merkt.

## Grenzen van deze meting

- Eén run per mutant.
- Tien mutanten zijn verworpen en tellen nergens in mee. Bij `strings` zijn dat
  er vier van de vier, dus over die module zegt deze meting niets — behalve
  dat het typesysteem daar elke mutatie vangt die deze lens kan maken.
- Alleen de tien testbestanden onder `tests/` dienen als orakel. De
  `examples/` en de JUnit-tests in Java draaien niet mee; een mutant die daar
  wel zou opvallen heet hier "overleefd".
- **Ondergeneratie, gemeten.** De mutaties gaan één kant op (`+`→`-`, niet
  andersom) en raken per regel alleen de eerste plek van elk soort. 28 van de
  76 semantiekdragende regels leveren daardoor nul mutanten op. De score gaat
  over de mutanten die gemaakt zijn, niet over alle denkbare.
- De mutaties raken alleen vergelijkingen, rekentekens en argumentvolgorde.
  Precedenties, patroondeclaraties en `@`-bindingen naar Java-klassen worden
  niet gemuteerd.
- Een overlevende mutant kan equivalent zijn; dat is hier niet per geval
  onderzocht. 59% kan dus zowel te hoog als te laag zijn.
- Drie kills zijn crashes, geen gebroken verwachtingen. De testverzameling
  merkt die mutant wel op, maar niet doordat een assertie afgaat.

## Wat hier eerst stond

De eerste meting van 2026-09-22 luidde: 78 mutanten, 33 gedood, 28 overleefd,
17 "parseert niet", **54%**. Die telling had drie gebreken:

| wat er stond | wat het werkelijk was |
|---|---|
| `integers` 10 van de 12 gedood, met twee overlevenden op `a>b` en `a<b` | **12 van de 12**; beide "overlevenden" laten de CLI crashen |
| `collections` 18 mutanten, 10 parseren niet | 12 mutanten; zes waren onzin uit een variabeledeclaratie |
| `logic` 2 mutanten | 1; de ander verminkte `<->` |

De bevindingen `B-048` en `B-049` leunden op die getallen en zijn samen met dit
bestand herzien. `B-046` (`datetime`) en `B-047` (`eq`-argumentvolgorde) staan
ongewijzigd: hun getallen zijn in de tweede meting identiek.
