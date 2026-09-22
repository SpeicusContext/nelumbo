# Diepte-lens voor Nelumbo zelf — mutatie op de standaardbibliotheek

Dit bestand legt vast wat gemeten is, zonder duiding.

> **DERDE METING, 2026-09-22.** Dit bestand is twee keer herzien op één dag.
> Eerst omdat de lens verkeerd telde (audit), daarna omdat het mutatiemenu te
> smal was. Wat er stond staat onderaan in §Wat hier eerst stond.
>
> | meting | mutanten | gedood | score | aanleiding |
> |---|---|---|---|---|
> | 1 | 78 | 33 | 54% | — |
> | 2 | 71 | 36 | 59% | audit: uitslag werd aan tekst afgelezen |
> | 3 | **137** | **61** | **57%** | menu uitgebreid: `-`, `/`, `&`, `\|`, en argumentwisseling voorbij twee plaatsen |
>
> **57% is geen achteruitgang op 59%.** De twee getallen gaan over verschillende
> verzamelingen mutanten: de derde meting stelt bijna twee keer zoveel vragen,
> en juist de nieuwe vragen raken minder getoetste hoeken. Alleen de derde
> kolom is met zichzelf te vergelijken.

## Wat er gedraaid is

| | |
|---|---|
| Datum | 2026-09-22 (derde meting: hersteld instrument, verbreed menu) |
| Commando | `python3 werkplaats/lenzen/nl_mutatie.py --toon-overlevenden` |
| Onderwerp | de stdlib-modules onder `src/main/resources/org/modelingvalue/nelumbo/<module>/<module>.nl` |
| Orakel | de tien testbestanden van het project onder `.../tests/*.nl`, met hun verwachte uitkomsten |
| Methode | een gemuteerde kopie van één stdlib-bestand vóór het origineel op het classpath; de CLI draait daarmee alle testbestanden |
| Vlaggen | `-ea`, `-DPARALLEL_COLLECTIONS=false` |
| Code | `develop` `34b11881`; de boom van het project ongewijzigd, alles in een tijdelijke map |
| Eigen toetsing | 37 unit-tests op de lens (`test_nl_mutatie.py`), groen |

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
| `datetime` | 58 | 14 | 1 | 28 | 16 |
| `collections` | 26 | 8 | 1 | 8 | 10 |
| `integers` | 21 | 17 | 3 | 4 | 0 |
| `rationals` | 23 | 19 | 0 | 4 | 0 |
| `strings` | 5 | 1 | 0 | 0 | 4 |
| `logic` | 4 | 2 | 0 | 2 | 0 |
| `lang` | 0 | 0 | 0 | 0 | 0 |
| **totaal** | **137** | **61** | **5** | **46** | **30** |

Van de 107 mutanten die een programma opleveren is **57% gedood**.

`lang` levert geen mutanten: dat bestand bevat alleen declaraties en geen
regels.

### Twaalf overlevenden zijn kandidaat voor equivalentie

Van de 46 overlevenden zijn er **twaalf** een argumentwisseling op een
operatie die op taalniveau commutatief is: `add` (4×), `mult` (4×),
`intersection`, `union` en `period_add` (2×). `a+b=c` en `b+a=c` horen
hetzelfde te betekenen, en dan kán geen test ze onderscheiden.

**Niet afgetrokken, en met opzet niet.** Juist `B-047` laat zien waarom: ook
`eq(l1,l2)` → `eq(l2,l1)` ziet er equivalent uit, terwijl de Java-kant links
en rechts aantoonbaar verschillend behandelt. Of `add` in deze taal werkelijk
symmetrisch is, is een vraag en geen aanname — de regel wordt immers óók
omgekeerd gebruikt (`a-b=c <=> add(c,b,a)`), en dan verschilt welke variabele
waar gebonden wordt.

De uitkomst ligt dus tussen twee grenzen:

| aanname | score |
|---|---|
| alle twaalf zijn echte gaten | **57%** |
| alle twaalf zijn equivalent | **64%** (61 van 95) |

Welke van beide geldt, is per geval na te gaan en niet nagegaan.

### Overlevenden buiten `datetime`

| plek | mutatie | soort |
|---|---|---|
| `logic.nl:40` | `eq(l1, l2)` → `eq(l2,l1)` | zie `B-047` |
| `logic.nl:43` | `E[l1](f1=l1 & f2=l1)` → `… \| …` | nieuw |
| `collections.nl:58` | `subset(s2, s1)` → `subset(s1,s2)` | zie `B-048` |
| `collections.nl:59` | `intersection(s1,s2,s3)` → `(s2,s1,s3)` | equivalentiekandidaat |
| `collections.nl:60` | `union(s1,s2,s3)` → `(s2,s1,s3)` | equivalentiekandidaat |
| `collections.nl:66` | `s1 < s2 \| s1 = s2` → `s1 > s2 \| …` | zie `B-048` |
| `collections.nl:66` | idem → `s1 < s2 & s1 = s2` | nieuw |
| `collections.nl:67` | `s1 >= s2` → `s1 <= s2` | zie `B-048` |
| `collections.nl:67` | idem → `… s1 < s2 \| …` | zie `B-048` |
| `collections.nl:67` | idem → `… s1 > s2 & …` | nieuw |
| `integers.nl:31,32,33,34` | argumentwisseling op `add`/`mult` | equivalentiekandidaat |
| `rationals.nl:33,34,35,36` | idem | equivalentiekandidaat |

De 28 overlevenden in `datetime` zijn van dezelfde soort als eerder: de
vergelijkingsoperatoren van `NDateTime`, `NDate`, `NTime` en `NPeriod` zijn
vrijwel alle om te draaien zonder dat een test het merkt. Daar zijn nu acht
gevallen bij gekomen waarin `|` naar `&` gaat — `a<=b <=> a<b & a=b` maakt de
regel onvervulbaar, en geen test merkt het. In `integers` en `rationals`
wordt diezelfde mutatie wél gedood.

## Grenzen van deze meting

- Eén run per mutant.
- Tien mutanten zijn verworpen en tellen nergens in mee. Bij `strings` zijn dat
  er vier van de vier, dus over die module zegt deze meting niets — behalve
  dat het typesysteem daar elke mutatie vangt die deze lens kan maken.
- Alleen de tien testbestanden onder `tests/` dienen als orakel. De
  `examples/` en de JUnit-tests in Java draaien niet mee; een mutant die daar
  wel zou opvallen heet hier "overleefd".
- **Ondergeneratie, gemeten — en grotendeels weggewerkt.** Van de 74 regels
  met `<=>` leverden er **29 nul mutanten** op zolang `-`, `/`, `&` en `|`
  buiten het menu stonden en de argumentwisseling precies twee plaatsen eiste.
  Na de uitbreiding zijn dat er nog **4**:

  | regel | waarom niets |
  |---|---|
  | `collections.nl:68` | `e in l <=> E[i](e pos l = i)` — alleen een kwantor |
  | `logic.nl:41` | `l1=f1 <=> f1=l1` — alleen `=` |
  | `logic.nl:42` | `n1!=n2 <=> !(n1=n2)` — `!=` en `!` staan niet in het menu |
  | `rationals.nl:45` | `r(x)=a <=> iir(x,1,a)` — het tweede argument is het getal `1`, geen variabele |

  Per regel wordt nog steeds alleen de EERSTE plek van elk soort geraakt, en
  de argumentwisseling draait alleen de eerste twee plaatsen om. De score gaat
  over de mutanten die gemaakt zijn, niet over alle denkbare.
- De mutaties raken vergelijkingen, rekentekens, verzamelings- en logische
  operatoren en argumentvolgorde. Precedenties, negatie (`!`, `!=`),
  kwantoren, patroondeclaraties en `@`-bindingen naar Java-klassen worden niet
  gemuteerd.
- Een overlevende mutant kan equivalent zijn; dat is hier niet per geval
  onderzocht; zie §Twaalf overlevenden voor de bandbreedte die dat oplevert.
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
