# De overige overlevenden in `logic`, gelezen

Vervolg op `20260921-overlevenden-logic.md` (dat twee methoden las). Dit
bestand dekt de **54 overlevende mutanten in 27 methoden** van het pakket
`logic` die niet al als pseudo- of deels getest gelezen waren. Bron: de
PIT-run van de kern (`werkplaats/metingen/20260921-diepte-kern.md`). Elke
methode is gelezen met de overlevende mutanten per regel gemarkeerd. Alles
hieronder is duiding, tenzij er "gemeten" bij staat.

Daarmee is van `logic` alles gelezen wat overleefde.

---

## B-027 — de afbreekvoorwaarde van de fixpoint-lus kan omgedraaid worden

**Status: vermoeden** (gelezen, niet getoetst) — *de zwaarste van dit bestand*

**Gemeten:** in `Predicate.fixpoint` (`logic/Predicate.java:382-392`)
overleven vier van de elf mutanten:

- regel 382: `if (!nextResult.equals(previousResult))` — de voorwaarde
  omgedraaid;
- regel 385 en 390: de aanroep `memoization(this, cycleResult)` weggehaald;
- regel 392: `if (nextResult.hasStackOverflow())` omgedraaid.

**Duiding.** `fixpoint` is de lus die een predicaat dat via een cyclus van
zichzelf afhangt (zoals `voorouder` via `voorouder`) blijft herberekenen tot de
uitkomst niet meer verandert. Regel 382 ís die stopvoorwaarde. Draai je hem om,
dan stopt de lus zodra de uitkomst wél verandert en loopt hij door zolang ze
gelijk blijft. Dat laatste zou een oneindige lus geven, en PIT zou die als
`TIMED_OUT` tellen. Dat gebeurt niet: de mutant overleeft gewoon. Dus komt in
de hele suite geen geval voor waarin de uitkomst van de tweede ronde gelijk is
aan die van de eerste *en* dat ertoe doet — anders gezegd: geen test heeft een
cyclische afleiding die meer dan één ronde nodig heeft om tot rust te komen en
waarvan het eindantwoord van die rondes afhangt.

Voor een logische taal is convergentie van recursieve regels de kern. Dat de
bewaking ervan weg kan zonder gevolg, betekent niet dat ze stuk is, maar wel
dat niemand het zou merken als ze stuk ging.

**Hoe te toetsen.** Schrijf een `.nl` met een transitieve relatie over een
keten van minstens vier schakels plus een lus (a→b→c→d→a) en vraag de volledige
afsluiting op. Controleer met PIT op `logic.Predicate` of de mutant op regel 382
dan gedood wordt. Gebeurt dat niet, dan is de voorwaarde mogelijk werkelijk
overbodig (de memoïsatie vangt het al af) — en dat is dan zelf een bevinding.

---

## B-028 — het opsporen van tegenstrijdigheid is ongetest

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** in `Rule.biimply` overleeft op regel 217 het omdraaien van een
voorwaarde in
`if (falsehoods.contains(fact) || (completeFacts && biimply(…).isFalseCC())) throw new InconsistencyException(…)`.
In de kern-meting hadden de twee mutanten van de klasse
`InconsistencyException` zelf géén dekking.

**Duiding.** Nelumbo houdt feiten en onwaarheden als gelijken bij; iets dat
tegelijk waar en onwaar blijkt is een tegenstrijdigheid, en dit is de plek waar
die gemeld wordt. Geen test bereikt de uitzondering, en de voorwaarde ervoor
kan worden omgedraaid. Het gedrag bij een tegenstrijdige kennisbank is dus
nergens vastgelegd. Een test hiervoor is klein: twee regels die samen `p(a)`
zowel waar als onwaar maken.

---

## B-029 — de algemene weg van `BinaryPredicate` geeft ongecontroleerde inhoud terug

**Status: vermoeden**, sluit aan op B-022

**Gemeten:** in `Predicate.setPredicates` (regel 218) kan de aanroep
`System.arraycopy(…)` worden weggehaald; in `When.resolvedOnly` (regel 97 en
99) kunnen twee voorwaarden worden omgedraaid.

**Duiding.** `setPredicates` wordt gebruikt op de algemene weg van
`BinaryPredicate.infer` — de tak die loopt als geen afkorting past (B-022).
Zonder de kopie geeft die tak de *oorspronkelijke* helften terug in plaats van
de uitgerekende. Dat niemand het merkt bevestigt B-022 van een andere kant: wat
de algemene weg oplevert wordt in de tests niet bekeken.

---

## B-030 — randen van kwantoren en van de recursiediepte

**Status: vermoeden**

- `ExistentialQuantifier.resolve:77` (`falsehood.isFullyBound()`) en
  `UniversalQuantifier.resolve:63` (`!falsehoods.contains(fact)`): omdraaien
  overleeft. Het geval van een deels gebonden onwaarheid, en van een feit dat
  ook bij de onwaarheden staat, komt in geen test voor.
- `Predicate.infer:331` en `:338`: de grens `>=` van `MAX_LOGIC_DEPTH` en de
  gelijkheid met `MAX_LOGIC_DEPTH_D2`. De afhandeling van te diepe recursie is
  getest (de meeste mutanten daar worden gedood), maar niet op de grens zelf.
- `Predicate.replace:191-195`: drie omgedraaide voorwaarden overleven,
  waaronder die van de lus. De methode hoeft in de tests dus nooit werkelijk
  iets te vervangen.
- `Rule.init:127` en `:146` (`!nonConsVars.isEmpty()`): het pad dat de melding
  "Rule has local variables … in condition" geeft. `BooleanVariable.setBinding:75`.

---

## B-031 — wat in `logic` overleeft zonder dat het iets betekent

**Status: getoetst** (gelezen, 2026-09-22) — vastgelegd zodat niemand het
opnieuw najaagt. Samen 24 van de 54.

- **Tracing (5):** `Predicate.infer:161,165`, `Rule.biimply:177,213`,
  `InferContext$1.trace`. Staat in de tests uit.
- **`hashCode`, `equals`, `toString` van `InferResultImpl` (10):** een andere
  hashcode verandert het gedrag niet; de `toString` bouwt de tekst
  `[..]`/`[,..]` en wordt alleen voor meldingen gebruikt. Hoort bij B-019.
- **`NBoolean.init` (6):** vult de drie statische waarden `TRUE`, `FALSE`,
  `UNKNOWN` één keer per JVM. Valt onder B-021.
- **Memoïsatie buiten de cyclus (1):** `Predicate.flatten:364`. Een cache
  weghalen hoort de uitkomst niet te veranderen — dat het overleeft is hier een
  goed teken.
- **`When.order` (1)** en **`Predicate.nrOfUnbound:64` (1):** de teruggegeven
  waarde wordt niet gebruikt (B-001), respectievelijk `< 0` tegenover `<= 0` bij
  een teller die nooit negatief wordt na de eerste keer.

Resteert zonder oordeel: `InferResult$11.completeFacts` en
`.completeFalsehoods` (geven vast `false`; `true` overleeft — niet uitgezocht
welk soort resultaat `$11` is), `Fact.init:68` en `Query.init:72`
(`return this` → `null` overleeft; de aanroeper gebruikt de waarde kennelijk
niet als er niets te doen was), `InferResult$13.lambda$isResolved$0`,
`Equal.eq:80` (B-004).

---

## Stand van het leeswerk

| deel | methoden | stand |
|---|---|---|
| pseudo-getest (Descartes) | 80 | gelezen — `20260922-pseudo-getest-gelezen.md` |
| deels getest (Descartes) | 38 | gelezen — `20260922-deels-getest-gelezen.md` |
| overlevenden gewone PIT, `logic` | 27 | gelezen — dit bestand |
| overlevenden gewone PIT, `syntax` | 104 mutanten | **nog niet gelezen** |
| idem, wortelpakket | 51 mutanten | **nog niet gelezen** |
| idem, `lang` | 33 mutanten | **nog niet gelezen** |
| idem, `patterns` | 26 mutanten | **nog niet gelezen** |
| idem, `datetime` en de kleine datatypes | 16 mutanten | **nog niet gelezen** |

Het hulpscript waarmee een deel wordt opgehaald staat in
`build/lenzen/lezen/extract.py` (niet in versiebeheer); het neemt de naam van
een pakket en drukt per ongelezen methode de bron af met de overlevende
mutanten per regel gemarkeerd.
