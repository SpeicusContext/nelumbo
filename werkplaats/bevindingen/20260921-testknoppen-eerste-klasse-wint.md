# De testknoppen per klasse gelden per JVM — de eerste klasse wint

Aanleiding: bij het bouwen van de getrouwheid-lens moest worden uitgezocht hoe
`RANDOM_NELUMBO` en `REVERSE_NELUMBO` bij de tests van het project aan staan.
Gelezen op 2026-09-21 tegen `develop` `34b11881`. Alles hieronder is duiding,
tenzij er "gemeten" bij staat.

---

## B-014 — een testklasse die `RANDOM_NELUMBO=false` vraagt, krijgt dat mogelijk niet

**Status: vermoeden** (uit de code afgeleid; het werkelijke gedrag tijdens een
run is niet waargenomen)

**Gemeten (gelezen in de code):**

1. Elke testklasse van de kern zet de knoppen in een `static`-blok, via
   `NelumboTestBase.setProp(naam, standaardwaarde)`. Vijf klassen vragen
   `RANDOM_NELUMBO=true` (`ExamplesTest`, `NelumboTest`, `SyntaxTest`,
   `TokenizerTest`, `RegressionTest`); twee vragen `false` (`KnownBugsTest`,
   `SudokuExamplesTest`).
2. `setProp` (`NelumboTestBase.java:35-38`) zet de systeemeigenschap op: de
   omgevingsvariabele met die naam als die bestaat, anders de waarde die de
   eigenschap **al heeft**, anders de standaardwaarde. Een klasse die later
   laadt verandert een al gezette waarde dus niet.
3. De engine leest de knop één keer:
   `protected static final boolean RANDOM_NELUMBO = Boolean.getBoolean("RANDOM_NELUMBO")`
   (`logic/Predicate.java:44-45`). Een `static final` wordt gezet wanneer de
   klasse `Predicate` laadt, en daarna nooit meer.
4. De build van het project zet geen `forkEvery`; alle testklassen van een
   module draaien in één JVM.

**Duiding.** Uit 2, 3 en 4 volgt dat de instelling per *JVM* geldt en niet per
testklasse: de klasse die het eerst laadt bepaalt de waarde voor alle andere.
Uit 1 volgt dat dat ertoe doet: `KnownBugsTest` wil de willekeurige volgorde
uit hebben — vermoedelijk om de repro's van bekende fouten stabiel te houden —
maar krijgt `true` als een van de vijf andere klassen eerder laadde. Omgekeerd:
laadt `KnownBugsTest` het eerst, dan draaien de vijf andere zónder de
willekeurige volgorde die hun `@RepeatedTest(10)` zin geeft, en niets meldt dat.

De volgorde waarin Gradle testklassen laadt is niet door het project
vastgelegd. De herhaalmeting (20 runs, identieke tellingen) laat zien dat het
in de praktijk stabiel uitpakt, maar zegt niet wélke waarde gold.

**Verband met B-007.** PIT draait tests in eigen JVM's en in een eigen
volgorde. Welke testklasse daar het eerst laadt — en dus of de willekeurige
volgorde aan of uit staat — kan per run verschillen. Dat is een tweede
mogelijke verklaring voor de mutant in `Or.isLeft` die de ene keer gedood werd
en de andere keer niet, naast de niet-deterministische inferentie zelf.

**Hoe te toetsen.** Laat elke testklasse bij het laden de werkelijke waarde van
`Predicate.RANDOM_NELUMBO` afdrukken (een tijdelijke regel op een werkbranch),
draai de suite, en lees af wat `KnownBugsTest` krijgt. Of: draai de suite met
de omgevingsvariabele `RANDOM_NELUMBO=false` en vergelijk — de getrouwheid-lens
doet dat laatste (variant `2-random-uit`).

**Gewicht:** matig. Geen fout in de engine, wel een testopzet die iets anders
doet dan hij zegt. De reparatie is klein: de knop niet `static final` maken,
of de instelling per JVM vastleggen in de build in plaats van per klasse.

**Praktisch gevolg voor de werkplaats:** wie een knop van Nelumbo wil zetten
voor een testrun gebruikt een **omgevingsvariabele**. Een `-D` op de
Gradle-aanroep bereikt de test-JVM niet (het project geeft hem niet door), en
`setProp` geeft de omgevingsvariabele voorrang.
