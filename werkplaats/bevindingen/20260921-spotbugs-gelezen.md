# Wat de SpotBugs-uitkomst betekent

Aanleiding: `werkplaats/metingen/20260921-vorm-spotbugs.md` geeft 238
bevindingen. Een bevinding van SpotBugs is een herkend patroon, geen
vastgestelde fout; of het ertoe doet volgt uit de code eromheen. Dit bestand
legt vast wat het lezen van de opvallendste opleverde. Alles hieronder is
duiding, tenzij er "gemeten" bij staat.

---

## B-008 — 160 van de 238 zijn één ontwerpkeuze, geen 160 problemen

**Status: vermoeden** (patroon herkend, niet per geval nagelopen)

**Gemeten:** `EI_EXPOSE_REP` (110) en `EI_EXPOSE_REP2` (50) vormen samen 67%
van alle bevindingen. SpotBugs meldt daarmee dat een object een verwijzing naar
een intern, wijzigbaar object teruggeeft of opslaat.

**Duiding.** Nelumbo is gebouwd op MVG's bibliotheek immutable-collections:
`List`, `Set` en `Map` uit die bibliotheek zijn onveranderlijk. SpotBugs kent
die typen niet en gaat ervan uit dat een collectie wijzigbaar is. De
waarschuwing "je geeft je interne lijst weg" is onschuldig als die lijst niet
te wijzigen valt. Vermoedelijk valt het grootste deel van deze 160 daaronder.
Niet nagelopen: welke van de 160 wél een gewone, wijzigbare Java-collectie of
array betreffen. De eerste vindplaats, `server.EvalService$Response:73`, is een
kandidaat: volgens de `CLAUDE.md` van het project draagt `Response` een
JSON-map van mvg-json, en die bibliotheek werkt met gewone `Map`/`List`. De
code zelf is daarvoor niet gelezen.

**Gevolg.** Wie deze lens vaker wil draaien, heeft een uitsluitfilter nodig
voor deze twee patronen op immutable-collections-typen; anders verdrinkt de
rest erin.

---

## B-009 — de ene bevinding met hoge prioriteit is een overbodige controle

**Status: getoetst** (code gelezen, 2026-09-21)

**Gemeten:** `NP_GUARANTEED_DEREF` in `lsp.U.DEBUG_NODE`
(`lsp/server/.../lsp/U.java:469-481`), de enige bevinding met prioriteit 1 en
de enige in de categorie `CORRECTNESS`.

**Duiding.** Geen fout. De code luidt `Node declaration = l;` gevolgd door
`declaration == null ? "<none>" : …`, binnen een `case NList l ->`. Een
waarde uit een `switch`-patroon is nooit `null`, dus die controle kan niet
waar zijn. SpotBugs leest de controle als aanwijzing dat `null` mogelijk is en
concludeert dan dat de latere aanroep zou ontploffen. De toekenning
`declaration = l` ziet eruit als een restant: vermoedelijk stond daar ooit een
opzoeking van de declaratie, en is die vervangen door de node zelf. Het stuk
draait alleen bij debuggen.

**Gewicht:** klein. Een opruimpunt (twee keer hetzelfde blok, regel 469 en 478).

---

## B-010 — SpotBugs wijst niet naar de niet-deterministische inferentie

**Status: getoetst** (de zeven bevindingen gelezen, 2026-09-21) — *een
negatieve uitkomst, bewust vastgelegd*

**Aanleiding.** Het project heeft een open bug waarbij de uitkomst van
inferentie van run tot run verschilt, en B-007 laat zien dat die zichtbaar
wordt onder een mutant in `Or`. De vraag was of een statische analyse op
threading-fouten daar een aanknopingspunt geeft.

**Gemeten:** zeven bevindingen in `MT_CORRECTNESS`. Geen ervan ligt in de
inferentie:

- `KnowledgeBase.deadlineNanos` en `.worldScopedVariables`, `lsp.Workspace
  .evalDeadlineMs` en `.embedded`: instelvelden die vóór het rekenen gezet
  worden.
- `lsp.Main$WsEmbedded.server`: luie initialisatie van de WebSocket-server.
- `tools.EditorWindow` (twee keer): de Swing-editor.

**Duiding.** De velden in `KnowledgeBase` zijn technisch terecht gemeld (een
`long` die zonder `volatile` tussen threads gedeeld wordt), maar ze verklaren
geen wisselende rekenuitkomst: ze regelen een tijdslimiet en een
REPL-instelling. SpotBugs vindt in `logic`, `InferResult` of de parallelle
pool niets. Dat is geen bewijs dat daar niets zit — SpotBugs herkent alleen
bekende patronen rond `synchronized` en gedeelde velden, en ziet geen
volgorde-afhankelijkheid in hoe resultaten worden samengevoegd. Voor de
niet-deterministische inferentie is deze lens dus het verkeerde instrument;
B-007 is de betere ingang.

---

## Wat hier nog niet bekeken is

- `NP_NULL_ON_SOME_PATH_FROM_RETURN_VALUE` (12): een mogelijk `null` die
  zonder controle gebruikt wordt. Van de resterende patronen het meest waard om
  per geval te lezen; ze liggen vooral in de Eclipse-plugin.
- `EQ_DOESNT_OVERRIDE_EQUALS` (7), onder meer `lang.Functor`: een subklasse die
  velden toevoegt maar `equals` van de ouder erft. In een taal waar gelijkheid
  van termen de kern is (zie B-005, B-006) verdient dit een blik.
- `SE_BAD_FIELD` (10), `NP_BOOLEAN_RETURN_NULL` (2, in `logic.NBoolean`).
- De testcode gaf bijna niets (3 bevindingen over 5 modules); de twee in
  `NelumboServerTest:129` gaan over een stream die niet gesloten wordt.
