# Indexvarianten: resourcegrens van 64 of 128

Datum: 2026-12-03
Koppeling: upstream issue #178 en werkboom `upstream-nested-fact-index`.
Status: eigen onderzoek en ontwerpkeuze, geen meting op een MacBook M3 en geen besluit van de makers.

## Waarom deze notitie

De fix voor #178 voegt geneste wildcardvarianten aan de feitenindex toe. Daardoor
kan een query als `owns(Piet,box(n))` direct worden gevonden. Elke onafhankelijke
literal-positie kan echter extra combinaties met `DUMMY` vereisen. Dat groeit bij
onafhankelijke siblings exponentieel.

De code heeft daarom een harde registratiegrens van **64 indexvarianten per feit**,
inclusief het originele feit. De 65e variant veroorzaakt een duidelijke fout en geen
enkele index van dat feit wordt gepubliceerd. Er is bewust geen partiële fallback.

De vraag was of 128 beter zou zijn, vooral op een MacBook M3 met 16 GB RAM en 1 TB
SSD. Dit document scheidt daarvoor drie dingen:

- **opslaggeheugen:** de behouden Java-objecten in de index;
- **registratietijd:** het werk om de varianten bij het laden te maken;
- **querytijd:** het latere opzoeken van feiten. Die is hier niet gemeten.

## Wat telt als één indexvariant?

Een feit kan op meerdere vormen in de index staan, bijvoorbeeld:

```text
owns(Piet,box(1))
owns(Piet,box(DUMMY))
```

De tweede vorm maakt `owns(Piet,box(n))` vindbaar. Een keten van diepte `D` heeft in
het huidige ontwerp `D+3` sleutels. Onafhankelijke siblings groeien daarentegen
combinatorisch: een fixture met vijf integerposities en `Piet` heeft 63 sleutels,
een met zes integerposities en `Piet` heeft er 127.

De grens zegt dus niets over de grootte van het hele model, het aantal feiten of de
logische complexiteit van een probleem. Alleen de structuur van één feit bepaalt
hoeveel indexvarianten nodig zijn.

## Wat kost geheugen?

Een variant is niet alleen één `Predicate`. De registratie maakt onder andere:

- een nieuwe root-`Predicate` en bij geneste pads nieuwe ancestor-`Node`s;
- gekloonde argumentarrays langs het gewijzigde pad;
- een `InferResult`, kandidatenset en map-entry;
- overhead van de persistente hash-map.

Gedeeld blijven onder andere `NodeInfo`, ongewijzigde subbomen, literale waarden,
`Variable.DUMMY` en het oorspronkelijke feit in kandidatensets. De diepte en vorm van
het feit bepalen daarom de echte kosten, niet alleen het aantal varianten.

## Begrensde meting

De meting is uitgevoerd op Linux-aarch64 onder Apple Virtualization met 6 vCPU's,
Temurin OpenJDK 21.0.12.1, Serial GC en een vaste heap van 256 MB. **Het is geen
meting op een MacBook M3.**

Protocol:

- synthetische fixtures met 63 en 127 sleutels;
- 512 unieke feiten per batch, vier opwarmbatches en zeven meetbatches;
- vijf expliciete GC's vóór en na registratie;
- alleen de indexdelta na GC, niet opnieuw de oorspronkelijke feitobjecten;
- geen productiegrens gewijzigd en geen grote geheugenrun.

| Registratie | Mediaan per feit | Behouden indexheap per feit |
|---|---:|---:|
| 63 sleutels, echte `KnowledgeBase.addFact` | 30,7 µs | 13,61 kB |
| 63 sleutels, meetmodel | 28,7 µs | 13,60 kB |
| 127 sleutels, meetmodel | 60,7 µs | 28,14 kB |

De 63-meting en het model verschilden minder dan 1%. Het 127-model bevat niet alle
kennisbasisboekhouding en is daarom een onderbouwde schatting, geen echte
128-capmeting.

## Doorrekening naar 64 en 128

Afgerond op de gemeten fixture, zonder schijnprecisie:

| Aantal feiten | 64 varianten | 128 varianten |
|---:|---:|---:|
| 1 | circa 14 kB | circa 28–29 kB |
| 1.000 | circa 14 MB | circa 28–29 MB |
| 100.000 | circa 1,4 GB | circa 2,8–2,9 GB |

Dit is alleen behouden indexheap. Niet inbegrepen zijn JVM-basis, classes, threads,
GC-headroom, regels, types, AST's, originele feitobjecten, memoization en andere
applicatieobjecten. Diepere geneste feiten en langdurig behouden oude
kennisbasisversies kunnen het verbruik verhogen.

Voor 16 GB fysiek geheugen is 1,4 GB ongeveer 9% en 2,8–2,9 GB ongeveer 18%, vóór
die overige kosten. Dat is niet automatisch onmogelijk, maar ook niet automatisch
comfortabel.

De 1 TB SSD verandert die berekening niet. De index bestaat uit direct
adresseerbare Java-objecten in RAM. Swap kan wel op de SSD terechtkomen, maar is geen
vervanging voor RAM en kan juist veel wachttijd veroorzaken.

## Registratietijd

De overgang van 63 naar 127 varianten betekent ongeveer twee keer zoveel
variantconstructies en map-inserts. De meetmodellen kostten ongeveer 2,12 keer zoveel
tijd; het 127-model tegenover de echte 63-registratie gaf ongeveer 1,98 keer zoveel
tijd. De exacte factor hangt af van JIT, hash-trie-diepte, kandidatensets en GC.

Dit is laadwerk, geen querybenchmark. Meer varianten kunnen een query selectiever
maken, maar dat voordeel moet afzonderlijk worden gemeten.

## Ontwerpkeuze: voorlopig 64

**Voorlopig behouden we 64**, omdat 128 in de fixture ongeveer twee keer zoveel
indexgeheugen en registratiewerk kost zonder gemeten querywinst. Bij 100.000
vergelijkbare feiten is het geschatte verschil ongeveer 1,4–1,5 GB indexheap.

De grens is een availability-beslissing, geen logische grens. Een feit boven de grens
wordt atomisch afgewezen met een duidelijke fout en herstelrichting. De gebruiker moet
onafhankelijke literal-takken verminderen of het predicaat splitsen. Er ontstaat geen
partiële index die schijnbaar correcte antwoorden geeft.

## Wanneer 128 opnieuw beoordelen?

128 is verdedigbaar wanneer een echte workload feiten met 65–128 benodigde varianten
bevat en de querywinst aantoonbaar binnen een vooraf gekozen registratie- en
geheugenbudget valt. De eerlijkere vervolgmeting op de MacBook M3 is:

1. dezelfde 63/127-fixture met de beoogde JVM en GC;
2. een representative `.nl`-corpus met feiten rond de grens;
3. registratie-p50/p95, behouden heap, proces-RSS, GC-tijd en allocatiepieken;
4. query-p50/p95 en kandidatenaantallen voor representative variabelepatronen;
5. geheugendruk en swap in Activity Monitor.

Pas dan kan een afweging tussen extra indexkosten en sneller zoeken op echte
workload worden gemaakt. Tot die tijd is 64 een conservatieve, expliciete keuze en
geen bewezen optimale waarde.
