# Bevindingen

Deze map bevat **duiding**: wat iemand in de code of in een meting meent te
zien. Dat is iets anders dan `werkplaats/metingen/`, waar alleen staat wat
gemeten is. De scheiding is opzet. Op een meting kun je bouwen; een bevinding
moet je eerst toetsen.

## Elke bevinding draagt een status

| status | betekenis |
|---|---|
| **vermoeden** | gelezen of afgeleid, niet getoetst. Kan onjuist zijn. |
| **getoetst** | er is een proef gedaan die het vermoeden kon weerleggen, en de uitkomst staat erbij. |
| **weerlegd** | getoetst en onjuist gebleken. Blijft staan, zodat niemand het opnieuw bedenkt. |
| **voorgelegd** | door de eigenaar met het project besproken; de uitkomst staat erbij. |

Een bevinding verhuist niet stil van status. Wie hem toetst, schrijft erbij
wanneer, hoe, en wat eruit kwam.

## Waarom dit ertoe doet voor een bijdrage

Wat naar het project gaat beslist de eigenaar, en het gaat onder zijn naam.
Een bijdrage moet dus iets zijn dat hij zelf heeft gezien en kan uitleggen.
Een **vermoeden** is daarvoor niet genoeg. Gemeten 2026-09-21: een maintainer
(pitest-junit5-plugin, PR #114) sloot een bijdrage omdat niemand kon bevestigen
dat een mens het probleem had gezien en de oplossing had getoetst.

## Bestanden

Eén bestand per onderwerp, met de datum van de eerste vastlegging in de naam.
Bevindingen krijgen een nummer (`B-001`, …) dat niet hergebruikt wordt.
