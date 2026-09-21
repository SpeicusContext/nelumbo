# Eén mutant, twee oordelen — de niet-deterministische inferentie wordt zichtbaar

Aanleiding: het pakket `logic` is op 2026-09-21 twee keer gemuteerd. Van de 760
mutanten kreeg er één een ander oordeel. De meting staat in
`werkplaats/metingen/20260921-diepte-kern.md`, §Herhaalbaarheid. Alles hieronder
is duiding.

---

## B-007 — `collectionsTest` geeft onder een mutant in `Or.isLeft` wisselende uitkomsten

**Status: vermoeden** over de oorzaak; dat het oordeel wisselde is **gemeten**

**Gemeten:** de mutant "`Or.isLeft` geeft altijd `false` terug"
(`logic/Or.java:74`) werd in de eerste run gedood door
`NelumboTest.collectionsTest()`, herhaling #10. In de tweede run draaiden alle
101 tests die deze mutant raken, waaronder alle tien herhalingen van
`collectionsTest()`, en geen ervan faalde. De gemuteerde code was beide keren
exact dezelfde.

**Duiding.** Dezelfde test, dezelfde code, een andere uitslag: de test is met
deze mutant erin niet deterministisch. Dat past bij wat de `CLAUDE.md` van het
project beschrijft — inferentie draait op een eigen parallelle pool, en onder
parallelle collecties is de uitkomst van `map` van run tot run verschillend
("unfixed engine bug"). `Or.isLeft` beslist wanneer een `Or` zijn linkerhelft
als antwoord teruggeeft. Schakel je dat uit, dan hangt het vermoedelijk van de
volgorde af waarin deelresultaten binnenkomen of de uitkomst nog klopt. In de
ene run kwam het slecht uit en faalde de test; in de andere kwam het toevallig
goed uit.

De herhaalmeting van dezelfde avond (20 runs, alle groen) spreekt dit niet
tegen: die mat de *ongewijzigde* code. De wisselvalligheid zit er kennelijk
wel, maar wordt door de ongewijzigde code gemaskeerd en pas zichtbaar als een
beslispunt in `Or` wordt uitgeschakeld.

**Waarom dit ertoe doet.**

1. *Voor het lezen van de scores.* 1 op 760 is 0,13%. De mutatiescore van
   `logic` verschuift er niet door (68% in beide runs). De scores zijn dus
   bruikbaar, maar een enkele overlevende is geen hard gegeven: hij kan in een
   volgende run gedood worden, en omgekeerd.
2. *Voor het project.* Dit is mogelijk een kleine, scherpe ingang tot de
   niet-deterministische inferentie die het project zelf als open bug heeft
   staan. De bekende repro's daarvoor zijn groot (de sudoku-voorbeelden). Hier
   is het teruggebracht tot: één regel in `Or.java` wijzigen, en
   `collectionsTest` wisselt. Dat zegt iets over wáár de volgorde-
   afhankelijkheid zit: in hoe `Or` deelresultaten samenvoegt.

**Hoe te toetsen** (nog niet gedaan):

1. Breng de mutatie met de hand aan op een werkbranch (`isLeft` geeft `false`).
2. Draai `NelumboTest.collectionsTest` een groot aantal keer, bijvoorbeeld met
   `herhaalmeting.sh` en een `--tests`-filter, en tel hoe vaak hij faalt.
3. Herhaal met `-DPARALLELISM=1` of `2`. Verdwijnt het wisselen, dan is de
   parallelle pool de oorzaak.

Faalt hij nooit, dan was de eerste run de uitzondering en ligt de oorzaak
elders (bijvoorbeeld geheugendruk tijdens PIT); dan is dit vermoeden
**weerlegd**.

**Wat hier niet bekeken is:** welke query binnen `collectionsTest` het verschil
maakte, en of andere mutanten in `Or`, `And` of `InferResult` hetzelfde doen
(de herhaalbaarheid is alleen voor `logic` gemeten, over twee runs).
