# Wat de oracle-lens opleverde

Aanleiding: `werkplaats/metingen/20260922-oracle-buurman.md`. Alles hieronder
is duiding, tenzij er "gemeten" bij staat.

---

## B-042 — `1/0` in de speeltuin geeft geen foutmelding maar een crash

**Status: getoetst** (2026-09-22, aan de servicelaag) — *de meest concrete
bevinding van deze sessie*

**Gemeten:** `EvalService.eval(...)` — de klasse die zowel de website
(`nelumbo.nl`) als `cli --server` gebruikt voor `/eval` — geeft op een gezond
bestand HTTP 200, en laat op deze drie regels een `ArithmeticException`
ontsnappen:

```
import nelumbo.integers
Integer x
1/0=x ?
```

Hetzelfde voor `1/(1-1)=x ?` en voor vier van de bekende bug-repro's
(`ClassCastException`, `IllegalArgumentException`).

**Wat het project er zelf over zegt.** De repro
`bugs/integers-div-zero.nl` beschrijft de oorzaak nauwkeurig: "Integers.mult
(Integers.java:74/77) divides by zero when a factor is 0. Correct: falsehood
(6/0 has no solution) resp. unknown (0*x=0 holds for any x). Actual: uncaught
ArithmeticException kills the whole evaluation." De fout is dus bekend.

**Wat er níét vastligt, en dat is het nieuwe.** De gevolgen aan de rand:

1. De **speeltuin op nelumbo.nl** neemt willekeurige invoer van een
   onbekende bezoeker aan. `1/0` is geen exotische invoer maar het eerste wat
   iemand probeert die de grenzen van een rekentaal aftast. In plaats van een
   diagnostiek krijgt die bezoeker een mislukt verzoek.
2. De **MCP-server** roept `NelumboEvaluator.evaluate` rechtstreeks aan
   (`NelumboTools.java:54`) zonder de aanroep af te schermen. Het gereedschap
   `eval_nl` bestaat om een taalmodel te laten zien wát er mis is met zijn
   model; bij deze klasse fouten krijgt het model geen diagnostiek maar een
   mislukte tool-aanroep, en dus geen aanwijzing om het te herstellen.
3. `EvalService` vangt wél `EvalTimeoutException` en malformed JSON af, maar
   gooit elke andere `RuntimeException` door (regel 259).

**Wat ik NIET gemeten heb, en dus niet beweer.** Of de webserver er een 500
van maakt, en of het verzoek de server verder ongemoeid laat. De opzet — een
eigen kennisbank en een eigen thread per verzoek — doet vermoeden dat alleen
dat ene verzoek sneuvelt en de server blijft draaien. Dit is dus een
robuustheidsprobleem, geen aantoonbaar veiligheidsprobleem, en ik heb geen
aanwijzing dat het een server plat krijgt.

**Waarom dit een goede kandidaat is om voor te leggen.** Het is in één minuut
na te lopen, het raakt de publieke kant van het project, en de oplossing is
klein en los van de onderliggende fout: `EvalService` en `NelumboTools` een
`catch (RuntimeException)` geven die er een diagnostiek van maakt. Dat de
rekenfout zelf blijft bestaan is dan een aparte, bekende kwestie.

---

## B-043 — buur-afhankelijkheid komt in de testverzameling maar op één plek voor, en alleen met parallelle collecties

**Status: getoetst** (2026-09-22)

**Gemeten:** over 314 queries in de `tests/`-map, 71 in `examples/` en 21 in
`bugs/` is er precies één antwoord dat verandert door de buren:
`[1,2,2,3] map [i](i+1) = l` in `collectionsTest.nl` geeft `[(l=[3])]` met
buren en het juiste `[(l=[2,3,3,4])]` zonder. Met
`-DPARALLEL_COLLECTIONS=false` verdwijnt de afwijking.

**Duiding.** Drie dingen tegelijk:

1. **Het is dezelfde query als B-015**, en daarmee de derde manier waarop
   dezelfde fout zich toont: onder `PARALLEL_COLLECTIONS=true` in de suite
   (B-015), in de standaardinstelling van de evaluator (hier), en als
   wisselend oordeel onder een mutant (B-007). De `map`-fout is dus geen
   randgeval maar het centrale defect van dit moment.
2. **De standaardinstelling is de kapotte.** De testklassen zetten
   `PARALLEL_COLLECTIONS=false` in een `static`-blok; de evaluator, de
   MCP-server en de website doen dat niet. Wat een gebruiker langs die weg
   krijgt is dus de instelling waaronder `map` fout rekent. De
   sudoku-voorbeelden dragen niet voor niets de instructie om de vlag uit te
   zetten, maar die instructie staat in een commentaarregel van één bestand.
3. **Verder is de buur-onafhankelijkheid gezond.** 405 van de 406 gesplitste
   queries geven hetzelfde antwoord met en zonder buren. De open bug die het
   project noemt, is met deze verzameling dus niet breed aantoonbaar — hij zit
   in de collectie-operaties.

**Wat dit niet dekt:** 7 bestanden met een scope-blok en 6 repro's die
crashen, samen 13 van de 46.

---

## B-044 — zes van de 25 bug-repro's crashen de evaluator-ingang

**Status: getoetst** dat het gebeurt (2026-09-22); **vermoeden** over het
gevolg

**Gemeten:** `empty-set-branch-in-map-lambda.nl`,
`neighbor-query-changes-result.nl`, `nondeterministic-inference.nl`,
`integers-div-zero.nl`, `rational-zero-factor.nl`,
`speculative-guard-index-crash.nl` en `where-filter-npe-in-recursion.nl` laten
`NelumboEvaluator.evaluate` een onafgevangen uitzondering gooien.

**Duiding.** In `KnownBugsTest` verschijnen deze bestanden als "overgeslagen"
(grijs, build groen), want `@KnownBug` vangt een falende test af. Dat verbergt
een verschil dat ertoe doet: een repro die een *verkeerd antwoord* geeft is
iets anders dan een repro die het hele evaluatieproces onderuithaalt. Voor de
eerste groep is de ingang bruikbaar, voor de tweede niet. Wie de suite leest
ziet 25 keer hetzelfde grijs.

**Voorstel, klein:** de status in het kopcommentaar van elke repro laten
vermelden of het een fout antwoord of een crash betreft. Dan is aan de
verzameling zelf te zien welke bugs de publieke ingangen raken (B-042) en
welke niet.

---

## Wat de oracle-lens als instrument waard is

Hij vond in één run een publiek raakbare crash en bevestigde de `map`-fout
langs een derde, onafhankelijke weg. Hij vond ook één vals alarm — en dat is
even belangrijk: de eerste versie meldde `examples/max.nl` omdat mijn eigen
splitsing de ternaire operator voor een query aanzag. Zonder de controle
"telt de engine evenveel queries als ik?" was dat als bevinding over het
project blijven staan.

---

**Hertoets 2026-11-19** (develop 125c2976, CLI, zie
`20261119-hertoets-develop.md`): **B-042 weerlegd voor deze trigger** —
`1/0=x ?` geeft nu de diagnostiek "BigInteger divide by zero" in plaats van
een onafgevangen `ArithmeticException`. De algemene opmerking over het
doorgeven van `RuntimeException` in `EvalService` blijft een code-lezing,
geen repro. B-043/B-044 niet hertoetst (daarvoor moet de oracle-lens zelf
opnieuw draaien).
