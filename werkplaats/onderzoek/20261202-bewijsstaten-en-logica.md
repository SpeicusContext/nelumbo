# Bewijsstaten, refutations en de plaats van logica

Datum: 2026-12-02
Status: eigen ontwerpnotitie voor overleg, geen besluit van de makers en geen API-wijziging.

## Aanleiding

In `plans.md` staat de open vraag voor een beter woord dan **falsehood**. Een
queryresultaat heeft nu de vorm `[facts][falsehoods]`. Het woord falsehood kan
ook “leugen” betekenen en legt daardoor de verkeerde nadruk.

De recente set-builderdiscussie maakte het verschil opnieuw belangrijk: een
afwijkende gesloten set is geen leugen en geen fout in het model. De gelijkheid
is aantoonbaar onwaar. Bij een open set kan geen van beide worden aangetoond en
blijft de uitkomst onbekend.

## De vier bewijsstaten

Per binding zijn vier toestanden mogelijk:

| Toestand | Betekenis | Voorbeeld |
|---|---|---|
| **fact** | De binding is bewezen waar | `{1,2,3}={1,2,3}` |
| **refutation** | De binding is bewezen onwaar | `{1,2,3}={4}` |
| **beide** | Er is bewijs voor waar én onwaar; de kennis is inconsistent | dezelfde propositie volgt uit twee tegenstrijdige regels |
| **geen van beide** | Er is geen beslissend bewijs; de uitkomst is onbekend | `{1,2,3}={1,2,..}` |

Het gaat dus niet alleen om drie waarden. Naast waar, onwaar en onbekend bestaat
ook de inconsistente toestand. Dit sluit aan bij de vierwaardige logica van
Belnap en Dunn [1][2], zonder daarmee de volledige Nelumbo-semantiek tot die logica
te verklaren.

## Waarom `refutations`

Mijn voorstel voor de praktische resultaatnotatie is:

```text
[facts][refutations]
```

- **facts:** bindingen waarvan is aangetoond dat ze gelden;
- **refutations:** bindingen waarvan is aangetoond dat ze niet gelden;
- **unknown:** geen van beide is aangetoond.

Een refutation is geen mogelijk tegenargument en geen aanwijzing dat iets
misschien onwaar is. Het is een aantoonbare weerlegging. De term beschrijft de
bewijshandeling, niet een nieuwe waarheidswaarde.

### Voordelen

- bestaand meervoud met een duidelijke betekenis;
- geen suggestie van leugen of bedrog;
- geen verwarring met JavaScript `truthy`/`falsy`;
- benadrukt dat bewijs nodig is en dat onbekend een andere toestand is;
- leesbaar naast `facts` en bij open en gesloten Nelumbo-resultaten.

### Nadelen en grenzen

- Een refutation is in de logica een bewijshandeling, geen technische naam voor
  de waarde false. Wie alleen de formele waarheidswaarde bedoelt, gebruikt
  beter `false`.
- De opgeslagen binding is geen volledig bewijsobject met een bewijsboom. De
  term zegt daarom iets over de bewezen uitkomst, niet over een bewaarde
  bewijsvoering.
- Een hernoeming van `falsehoods` raakt code, JSON, `/eval`, MCP en documentatie.
  Dat is een aparte compatibiliteitsbeslissing, geen redactiewijziging.

## Alternatieven

**Negative facts** is de beste bestaande tegenhanger. De term heeft een
logische traditie en benoemt het object in plaats van de bewijshandeling. Hij is
minder direct begrijpelijk voor een nieuwe lezer dan refutations.

**Falsifiers** past bij verifiers en kan bij negatie van kant wisselen. Het is
technisch bruikbaar maar minder begrijpelijk en kan ook “vervalser” betekenen.

Niet geschikt zijn `contradictions` voor de onwaar-zijde alleen, `counterfact`
wegens counterfactual, en nieuwe woorden zoals `disfact` die geen duidelijke
verbetering boven een bestaand woord opleveren.

## Meerwaardige en temporele logica

Er bestaan drie-, vier-, meer- en oneindigwaardige logica’s. Dat betekent niet
dat Nelumbo er meer nodig heeft. De vier bewijsstaten beschrijven onvolledige en
inconsistente kennis zonder een numerieke waarheidsgraad te geven.

Temporele logica voegt een andere dimensie toe: tijd. Voorbeelden zijn `next p`,
`eventually p`, `always p` en `p until q`. Die uitspraken zouden in Nelumbo
dezelfde vier bewijsstaten kunnen krijgen. Er is dus niet automatisch een vijfde
of zesde waarde nodig.

Wel vereist temporele ondersteuning een eigen semantiek: wat is een moment, hoe
verloopt tijd, wanneer is een toekomstige uitspraak bewezen en hoe blijft
evaluatie beslisbaar? Dat is een aparte taaluitbreiding en geen gevolg van de
woordkeuze voor falsehoods.

## Conclusie

Gebruik voor de praktische discussie over resultaatvelden **refutations** als
kandidaatnaam, met de definitie “bewezen onwaar”. Houd **negative facts** als
bestaand alternatief. Neem de keuze voor een API-hernoeming pas na een aparte
beslissing van de makers; deze notitie verandert die API niet.

## Primaire bronnen

1. Nuel D. Belnap (1977), “A Useful Four-Valued Logic”, in J. Michael Dunn en
   George Epstein (red.), *Modern Uses of Multiple-Valued Logic*, D. Reidel,
   Dordrecht, pp. 5–37. [doi:10.1007/978-94-010-1161-7_2](https://doi.org/10.1007/978-94-010-1161-7_2).
2. J. Michael Dunn (1976), “Intuitive Semantics for First-Degree Entailments
   and ‘Coupled Trees’”, *Philosophical Studies* 29(3), pp. 149–168.
   [doi:10.1007/BF00373152](https://doi.org/10.1007/BF00373152).
