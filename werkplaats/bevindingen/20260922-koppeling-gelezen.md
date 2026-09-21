# Wat de koppelingscontrole betekent

Aanleiding: `werkplaats/metingen/20260922-koppeling.md`. Alles hieronder is
duiding, tenzij er "gemeten" bij staat.

---

## B-016 — `koningsdag.nl` wordt aan LLM-auteurs uitgeserveerd maar door geen test bewaakt

**Status: getoetst** (de controle en een CLI-run, 2026-09-22)

**Gemeten:** `examples/koningsdag.nl` staat in `ExampleCatalog` en niet in
`ExamplesTest`. Het slaagt nu (CLI, exit-status 0). Geen andere test in de kern
verwijst ernaar.

**Duiding.** Een vergeten registratie, van precies het soort waarvoor de
`CLAUDE.md` van het project waarschuwt ("requires registering it in two
explicit lists … neither auto-discovers files"). Nu onschuldig, want het
voorbeeld werkt. Het risico zit in later: breekt een wijziging in `datetime`
dit voorbeeld, dan merkt geen test het, en blijft de MCP-tool `get_example` het
als werkend voorbeeld aanbieden aan een LLM dat er een beslismodel op baseert.

**Gewicht:** klein, maar het is de kleinste en veiligste bijdrage die er ligt:
vier regels in `ExamplesTest`, door een mens in een oogopslag te controleren,
zonder enige discussie over ontwerp. Als eerste bijdrage aan een project is
dat een goede maat.

---

## B-017 — de twee lijsten kunnen één lijst zijn

**Status: vermoeden** (een ontwerpsuggestie, geen fout)

**Gemeten:** het project houdt drie dingen met de hand in de pas — de bestanden
in `examples/`, de methoden in `ExamplesTest`, en de entries in
`ExampleCatalog` — en zegt zelf dat dat handwerk is.

**Duiding.** De catalogus weet al van elk voorbeeld of het een oefensjabloon
is (het staat in de beschrijving). Een test die over de catalogus loopt en
alles uitvoert wat geen sjabloon is, maakt `ExamplesTest` overbodig als lijst
en sluit de klasse van fout uit waar B-016 er één van is. `ExampleCatalogTest`
loopt nu al over alle entries, maar controleert alleen dat de inhoud niet leeg
is. De prijs: de kern zou dan van de `mcp`-module afhangen, of de catalogus
zou naar de kern moeten verhuizen. Dat is een keuze voor het project, niet
voor ons.

---

## Wat deze lens voor de werkplaats oplevert

De controle is herbruikbaar na elke merge van hun werk: komt er een voorbeeld
bij dat ze vergeten te registreren, of verdwijnt er een bestand waar nog een
test naar wijst, dan meldt hij het. Drie van de zes eigenschappen (K3, K4, D1)
zijn nu al volledig in orde — dat is ook een uitkomst: het project is hier
zorgvuldig, en de controle bevestigt dat.
