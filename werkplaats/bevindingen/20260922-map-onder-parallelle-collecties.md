# `map` verliest elementen onder parallelle collecties — een repro van één regel

Aanleiding: de getrouwheid-lens draaide de suite met `PARALLEL_COLLECTIONS=true`
(`werkplaats/metingen/20260921-getrouwheid.md`, variant 4). Alles hieronder is
duiding, tenzij er "gemeten" bij staat.

---

## B-015 — `[1,2,2,3] map [i](i+1)` geeft `[4]` in plaats van `[2,3,3,4]`

**Status: getoetst** dat het gebeurt (11 van 11 runs); **vermoeden** over de
oorzaak

**Gemeten:** met de omgevingsvariabele `PARALLEL_COLLECTIONS=true` faalt
`NelumboTest.collectionsTest()` in 11 van 11 runs, steeds op regel 52 van
`tests/collectionsTest.nl`, steeds met dezelfde uitkomst: verwacht
`[(l=[2,3,3,4])]`, gevonden `[(l=[4])]`. Steeds in de eerste van de tien
herhalingen; één keer ook in de achtste. Geen enkele andere test faalt.

**Wat het project er zelf over zegt.** De `CLAUDE.md` noemt het: "under
parallel collections `map` results are nondeterministic - unfixed engine bug,
not sudoku-specific". Het is dus **bekend**. Wat er niet is, is een repro: van
de 25 bestanden in `bugs/` gaat er geen over dit geval.
`nondeterministic-inference.nl` beschrijft iets anders — wisselende uitkomsten
terwijl de vlag juist *uit* staat.

**Duiding.**

1. *Het is minder wisselvallig dan de beschrijving doet vermoeden.* "Niet-
   deterministisch" suggereert af en toe. Gemeten is: elke run, en bijna altijd
   in de eerste herhaling. Dat wijst eerder op iets dat bij het eerste gebruik
   misgaat (opwarmen, luie initialisatie, een gedeelde verzamelaar die nog niet
   klaarstaat) dan op een zeldzame botsing tussen threads.
2. *De vorm van de fout zegt iets.* Van vier elementen blijft er één over. In
   de elf runs van de hele suite was dat steeds het laatste (`[4]`); in de
   losse run van alleen deze test (zie hieronder, 2026-09-22) het eerste
   (`[2]`). Wélk element overblijft wisselt dus; dát er één overblijft niet.
   Dat is het patroon van een resultaat dat door parallelle takken wordt
   *overschreven* in plaats van *samengevoegd*: elke tak levert een lijst van
   één element, en één ervan wint.
3. *De suite verbergt het.* Elke testklasse zet `PARALLEL_COLLECTIONS=false`.
   Dat houdt de build groen, maar het betekent ook dat de instelling waarmee
   een gebruiker de CLI standaard draait — de sudoku-voorbeelden vragen
   uitdrukkelijk om `-DPARALLEL_COLLECTIONS=false` — nergens getoetst wordt.

**Verband met B-007.** Dezelfde test, `collectionsTest`, was de test die onder
een mutant in `Or.isLeft` van uitslag wisselde. Twee onafhankelijke lenzen
(diepte en getrouwheid) wijzen dezelfde test aan als de plek waar volgorde en
parallellisme zichtbaar worden.

**Waarom dit een goede kandidaat is om voor te leggen.** Het project heeft de
gewoonte elke bevestigde fout als rood-by-design repro in `bugs/` te zetten, met
een `@KnownBug`-methode in `KnownBugsTest`. Deze past daar precies in: één
declaratie, één query, een verwachting die de *juiste* uitkomst noemt, en een
omgevingsvariabele. Het is niets nieuws beweren — het project weet dat het
stuk is — maar het maakt het grijpbaar. En het is door een mens in één minuut
na te lopen:

```sh
PARALLEL_COLLECTIONS=true ./gradlew :test --tests '*NelumboTest.collectionsTest' --rerun-tasks
```

**Dit commando is gedraaid** (2026-09-22, zonder het init-script van de
werkplaats, dus op de onaangeraakte build van het project): `BUILD FAILED in
6s`, 10 tests, 1 gefaald, herhaling 1 van 10, op dezelfde regel 52 — nu met
`found [(l=[2])]`. De repro hangt dus niet af van iets uit de werkplaats.

**Niet nagegaan:** of het ook met de CLI optreedt (de knop bereikt de CLI via
`-D`, niet via de omgeving), waar `map` in de Java-code zit, en of het op de
werkbranches upstream anders is. De oorzaak ligt mogelijk in
immutable-collections en niet in Nelumbo.

---

**Hertoets 2026-11-19** (develop 125c2976, CLI, zie
`20261119-hertoets-develop.md`): **B-015 niet meer reproduceerbaar via de
engine** — 5 van 5 runs correct met `PARALLEL_COLLECTIONS=true`. Klopt met
de CLAUDE.md-notitie dat `KnowledgeBase` sinds 2026-10-06 sequentieel werkt.
