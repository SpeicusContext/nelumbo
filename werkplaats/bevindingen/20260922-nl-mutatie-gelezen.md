# Wat de mutaties op de standaardbibliotheek betekenen

Aanleiding: `werkplaats/metingen/20260922-nl-mutatie.md`. Alles hieronder is
duiding, tenzij er "gemeten" bij staat.

---

## B-046 — de vergelijkingsoperatoren van `datetime` zijn vrijwel ongetoetst

**Status: getoetst** dat het gebeurt (2026-09-22); **vermoeden** over het
gewicht

**Gemeten:** van de 28 parseerbare mutanten in `datetime.nl` overleven er 20.
Het patroon is overal hetzelfde, voor alle vier de typen (`NDateTime`, `NDate`,
`NTime`, `NPeriod`):

```
a<b   <=>  b>a          ->  a<b   <=>  b<a        overleeft
a<=b  <=>  a<b | a=b    ->  a>=b  <=>  a<b | a=b  overleeft
a>=b  <=>  a>b | a=b    ->  a<=b  <=>  a>b | a=b  overleeft
```

**Duiding.** De richting van elke vergelijking kan om, en de grenzen `<=` en
`>=` kunnen verwisseld worden, zonder dat één van de tien testbestanden het
merkt. Dat betekent dat `datetimeTest.nl` wel *of* twee datums vergeleken
kunnen worden toetst, maar niet *welke kant op*.

Dit sluit aan bij twee eerdere bevindingen langs andere wegen. **B-026**:
`NTime.nanosOf` kan altijd 0 teruggeven omdat geen test een tijd met een
fractie van een seconde controleert. **B-020**: `NPeriod.checkOrder` heeft zijn
enige test in commentaar staan. Drie lenzen, drie routes, hetzelfde pakket.

**Hoe te repareren, en het is klein.** Per type één query met een bekende
uitkomst in beide richtingen: `d1 < d2 ? [()][]` én `d2 < d1 ? [][()]`. Acht
regels in `datetimeTest.nl` doden vermoedelijk het merendeel van de twintig.

---

## B-047 — de argumentvolgorde van `eq` is ongetoetst

**Status: vermoeden** (gelezen, niet apart getoetst)

**Gemeten:** `logic.nl:40` luidt `l1=l2 <=> eq(l1, l2)`. Draai de argumenten om
naar `eq(l2,l1)` en geen test merkt het.

**Duiding.** Gelijkheid hoort symmetrisch te zijn, dus op het eerste gezicht is
dit een equivalente mutant: `eq(a,b)` en `eq(b,a)` moeten hetzelfde antwoord
geven. Maar de Java-kant is níét symmetrisch. `Equal.eq` behandelt links en
rechts verschillend — er zijn aparte takken voor "rechts is een variabele" en
"links is een variabele", en de tak voor geneste termen zit alleen op de ene
volgorde.

Daarmee raakt deze overlevende precies de plek die vier eerdere bevindingen al
aanwezen: **B-003** (geneste gelijkheid met een variabele), **B-006** (een
generieke `Struct` bindt niet), **B-020** (`Equal.eq` pseudo-getest) en
**B-039** (`Node.getBinding` wijst een tegenstrijdige binding af zonder dat
iemand het merkt).

Dit is nu de vijfde lens die naar variabelebinding in samengestelde termen
wijst, en de eerste die het vanuit de taal zelf doet in plaats van vanuit de
Java-implementatie.

**Hoe te toetsen:** de queries uit `werkplaats/bevindingen/proeven/` met de
argumenten omgedraaid, en kijken of het antwoord verandert. Verandert het, dan
is gelijkheid in Nelumbo niet symmetrisch en is dat een fout, geen
equivalente mutant.

---

## B-048 — `collections` toetst de richting van deelverzameling niet

**Status: vermoeden** · **herzien 2026-09-22** na de audit op de lens; de
oorspronkelijke formulering stond op een verkeerde telling, zie onderaan.

**Gemeten:** vier van de twaalf mutanten in `collections` overleven:

| plek | wat er overleeft |
|---|---|
| `collections.nl:58` | `subset(s2, s1)` → `subset(s1,s2)` — de argumenten mogen om |
| `collections.nl:66` | `s1 <= s2 <=> s1 < s2 \| s1 = s2` → `… s1 > s2 \| …` |
| `collections.nl:67` | `s1 >= s2 <=> …` → `s1 <= s2 <=> …` |
| `collections.nl:67` | idem → `… s1 < s2 \| s1 = s2` |

**Duiding.** `>` op verzamelingen betekent "is een echte superverzameling van".
Dat de argumenten omgedraaid mogen worden betekent dat geen test twee
verzamelingen vergelijkt waarvan de ene werkelijk in de andere zit — of dat de
tests alleen gelijke verzamelingen vergelijken, waar de richting niet uitmaakt.

Vier van de twaalf mutanten worden door het typesysteem verworpen en tellen
niet mee, dus over die module zegt de meting minder dan over `integers` en
`rationals`.

**Wat hier eerst stond, en waarom het onjuist was.** De eerste formulering zei
dat `s1 > s2 <=> subset(s2, s1)` "zowel het omdraaien van de operator als het
omdraaien van de argumenten" overleeft. Dat eerste klopt niet: de
richtingsmutatie op regel 58 wordt wél gedood. Zij stond als overlevende
vastgelegd doordat de lens crashes als "overleefd" telde. Ook "tien van de
achttien mutanten parseren niet" was fout: zes van die achttien waren onzin uit
een variabeledeclaratie en hadden nooit gegenereerd mogen worden.

---

## B-049 — twee modules zijn wél waterdicht

**Status: getoetst** (2026-09-22) · **herzien 2026-09-22**, en de herziening
maakt deze bevinding STERKER

`rationals` doodt 12 van de 12 mutanten en `integers` óók 12 van de 12. Dat is
een positieve uitkomst en het is de moeite van het vastleggen waard: het laat
zien dat de testverzameling van dit project een stdlib-module wél volledig kan
afdekken, en dus dat de zwakte in `datetime` en `collections` geen eigenschap
van de opzet is maar van die twee bestanden.

**Wat hier eerst stond, en waarom het onjuist was.** De eerste versie meldde
`integers` op 10 van de 12, met `a>b <=> gt(a,b)` en `a<b <=> gt(b,a)` als
overlevenden, en noemde dat "opvallend" — want op dezelfde regels sneuvelden
wel negen andere mutanten. Dat ongemak was het signaal en ik heb het als
merkwaardigheid opgeschreven in plaats van als tegenspraak onderzocht.

Beide "overlevenden" laten de CLI met een `IllegalArgumentException` afbreken:
exit 1, nul mismatches. De lens las alleen de tekst van de uitvoer en zag geen
mismatch, dus heette dat overleven. Nagemeten: de gemuteerde stdlib laadt op
zichzelf schoon (exit 0), en valt alleen om mét de testbestanden. Het is dus
`integersTest.nl` die hem velt. Twee kills, geen gaten.

**De les hoort bij de bevinding.** Een positieve uitkomst wordt minder
gecontroleerd dan een negatieve. `rationals` op 12/12 nam ik aan; `integers` op
10/12 vond ik opvallend en liet ik staan. Geen van beide is nagerekend tot een
audit erom vroeg.

---

## Wat deze lens toevoegt

De blinde vlek die in elke meting van deze werkplaats als voorbehoud stond —
"JaCoCo ziet de `.nl`-regels niet" — is hiermee voor het eerst gemeten. Het
antwoord is 59% en het is ongelijk verdeeld: twee modules zijn dicht, twee
staan wijd open.

En er is een tweede uitkomst, die niet over Nelumbo gaat maar over deze
werkplaats: **van de vier bevindingen hierboven waren er twee fout, en beide
fouten wezen dezelfde kant op** — ze maakten de testverzameling van het project
zwakker dan zij is. Een lens die scheef staat, staat niet willekeurig scheef.

En de lens bevestigt langs een vijfde, onafhankelijke weg waar het zwaartepunt
van het project ligt: variabelebinding in samengestelde termen. Die conclusie
stond al in `20260922-overlevenden-rest.md` op grond van vier Java-lenzen;
deze komt uit de taal zelf.
