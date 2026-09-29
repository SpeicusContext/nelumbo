# Kan Nelumbo de mutatie-lens zelf uitdrukken?

Aanleiding: de eigenaar merkte op dat het onderwerp van onderzoek een
gereedschap ís om dit soort problemen op te lossen, en vroeg of de lens niet
recursief in Nelumbo geschreven kan worden. Dit bestand legt vast wat zes
proeven daarover uitwezen. De bestanden staan in `proeven/transform/`.

Alles hieronder is **gemeten** op 2026-09-22, met de verse klassen uit
`build/` (niet met een jar — de stale-jar-val van 2026-09-13 kostte een eerdere
sessie een verkeerde conclusie).

**Vier van de zeven bestanden zijn rood bij ontwerp**, net als de
known-bug-suite van het project: zij leggen een grens vast, of zijn de mutant.
Wie ze naloopt hoort dit te zien:

| bestand | verwachte exit | waarom |
|---|---|---|
| `p1-transform.nl` | 0 | een transform genereert declaratie én regel |
| `p2-operator.nl` | 1 | rood: een `NAME`-variabele kan geen bestaande functor aanroepen |
| `p3-mutatie.nl` | 1 | rood: een `OPERATOR`-variabele kan niet worden toegepast in een body |
| `p4-menu.nl` | 0 | het origineel |
| `p4-mutant.nl` | 1 | rood: de mutant, betrapt door het orakel |
| `p5-reflectie.nl` | 1 | rood: een propositie is geen term |
| `p6-ontleden.nl` | 0 | een data-term is wél te ontleden |

---

## B-051 — Nelumbo genereert programma's, het leest ze niet

**Status: getoetst** (2026-09-22, zes proeven)

### Waarom dit een echte vraag is, geen woordspel

`lang.nl` is Nelumbo's eigen grammatica, in Nelumbo:

```
Root ::= "import" <(> <QNAME> <,> , <)+>                        @nelumbo.lang.Import,
         <Root#0> ::> <RootNamespace>                           @nelumbo.lang.Transform,
         <(> "hidden" <)?> <Type#100> <(> <NAME> <,> , <)+>     @nelumbo.lang.Variable,
         ...
```

Daar staat gedeclareerd dat een toplevel-statement een import is, óf een
transform, óf een variabeledeclaratie, enzovoort. Precies de kennis die
`nl_mutatie.py` met reguliere expressies benadert — en alle vier de
generatiefouten van die lens (`<=>`, `<->`, `Lambda1<E,Boolean>`, `|a|`) waren
de vraag *is dit teken syntaxis of semantiek*.

En `integers.nl` scheidt die twee netjes:

```
Boolean ::= <Integer> ">"  <Integer> #30     // syntaxis, geen @-binding
a>b   <=>  gt(a,b)                            // betekenis, als regel
```

Een mutatie is in die opzet geen tekstwijziging maar **een andere regel**.

### Wat werkt

**1. Transforms genereren declaraties én regels** (`p1-transform.nl`, exit 0).
Een `NAME` wordt in beide geplakt:

```
dubbel n ::> {
    private Boolean ::= n(<Integer>,<Integer>)
    Integer a, b
    n(a,b) <=> b=a+a
}
dubbel twee
twee(3,r) ? [(r=6)][..]        <- klopt
```

**2. Een `OPERATOR` kan in een gegenereerd PATROON** (`p2`, `p3`).
`Boolean ::= <Integer> op <Integer> #30` levert een werkende operator op:
`3>>2` ontleedt.

**3. Een mutatie als declaratieve keuze werkt end-to-end** (`p4-menu.nl` en
`p4-mutant.nl`). Twee transforms op dezelfde syntaxis, onderscheiden door een
literal:

```
vergelijking op is oplopend ::> { … a op b <=> a > b }
vergelijking op is aflopend ::> { … a op b <=> a < b }

vergelijking >> is oplopend
3 >> 2 ? [()][]
2 >> 3 ? [][()]
```

| bestand | wijziging | uitslag |
|---|---|---|
| `p4-menu.nl` | — | **exit 0**, beide queries kloppen |
| `p4-mutant.nl` | één woord: `oplopend` → `aflopend` | **exit 1**, beide queries omgeklapt en betrapt |

Dat is het volledige mutatierondje — genereren, muteren, orakel — binnen
Nelumbo.

**4. Data-termen zijn via een variabele te ONTLEDEN** (`p6-ontleden.nl`):

```
x=w(red) & x=w(c) ? [(x=w(red),c=red)][..]
```

`x` bindt aan de samengestelde term, en `c` krijgt de binnenwaarde. Dat is
precies de bewerking die een herschrijver nodig heeft. (Baseline nagelopen met
de bestaande proef `gelijkheid-struct.nl`: ook twee niveaus diep, `c=red`.)

### Wat niet werkt, en dat is de kern

**5. Een `NAME`-variabele kan geen BESTAANDE functor aanroepen** (`p2`):

```
f(a,b)   ->   Node f of unexpected type {NAME,Variable}, expected Boolean
```

Plakken **maakt** een functor; het **kiest** er geen.

**6. Een `OPERATOR`-variabele kan niet als operator worden toegepast in een
regel-body** (`p3`):

```
a basis b   ->   Node a of unexpected type {Integer,Variable}, expected Boolean
```

Wat in patroonpositie wél mag, mag in expressiepositie niet.

**7. Een propositie is geen term** (`p5-reflectie.nl`):

```
p=(3>2) & p=(a>b) ?   ->   [..][..]  (onbeslist)
```

Terwijl dezelfde vorm op `Struct`-data wél werkt (punt 4). Het verschil is dus
niet de geneste binding — die is nagelopen en werkt — maar dat een **regel of
propositie geen data is die je kunt vastpakken**.

### De conclusie

**Nelumbo reflecteert over data, niet over programma's.** De transform is een
macro: hij bouwt programma's uit declaraties. Hij neemt geen bestaand
programma als gegeven en schrijft het om.

Voor de oorspronkelijke vraag betekent dat:

| gebruik | oordeel |
|---|---|
| als lens over andermans bestaande `.nl` | **nee** — je zou hun stdlib eerst moeten herschrijven in jouw DSL, en dan meet je je eigen herschrijving |
| als manier om `.nl` zó te schrijven dat mutanten afleidbaar zijn | **ja**, aantoonbaar (`p4`) |
| als weg naar reflectie | alleen via de omweg: codeer de regels als `Struct`-data en schrijf er een evaluator bij. Punt 4 laat zien dat het ontleden dan werkt. Niet geprobeerd. |

### Wat dit over het product zegt — en het is positief

Deze werkplaats heeft veel defecten vastgelegd. Dit is een gemeten **sterkte**:

- De meta-faciliteit deed wat zij belooft. Zes proeven, geen enkele crash.
- De foutmeldingen waren precies, tot in regel én kolom, **ook binnen een
  gegenereerd transform-blok**: `p3` meldde 13:16, en regel 13 kolom 16 is
  exact `a basis b`. Dat is niet vanzelfsprekend voor gegenereerde code.
- De twee grenzen (punt 5 en 6) zijn geen crashes maar nette typefouten die
  zeggen wat er misging.

### Wat niet getoetst is

- Of de omweg via `Struct`-data werkt: regels als data coderen en er een
  evaluator bij schrijven.
- Of een transform op een `Root` kan vuren die níét door de auteur zelf
  gedeclareerd is. Alle voorbeelden in het project (`transformation.nl`,
  `deHet.nl`) transformeren eigen syntaxis. `lang.nl` declareert de
  linkerkant als `<Root#0>`, wat breder suggereert, maar dat is gelezen en
  niet gemeten.
- Wat er gebeurt bij meer dan twee transforms op dezelfde vorm.

### Waarom de lens tóch niet in Nelumbo gaat

Naast de gemeten conclusie hierboven staat een methodisch bezwaar dat ook zou
gelden als reflectie wél kon: een termherschrijvende lens leunt volledig op
variabelebinding in samengestelde termen, en dat is precies de defectklasse
waar `B-003`, `B-006`, `B-020`, `B-039` en `B-047` samen op wijzen. Het
meetinstrument zou op de scheur staan, en een rapport uit hetzelfde proces als
het antwoord is geen onafhankelijke bron.

**Wat wel te doen staat**, en dat blijft een structuurkeuze van de eigenaar:
`nl_mutatie.py` de `Tokenizer` van het project laten gebruiken in plaats van
reguliere expressies, maar níét de `Parser`. Lexen is veel minder waarschijnlijk
fout dan ontleden, en het is precies de laag die weet dat `<=>` één token is.
Alle vier de generatiefouten van deze lens waren tokenisatievragen.
