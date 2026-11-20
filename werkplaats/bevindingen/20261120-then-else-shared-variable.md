# B-058 — een gedeelde variabele in een conditionele expressie veroorzaakt een NPE

**Status: getoetst en opgelost.**

## De fout

De repro is:

```nl
Integer a
(a<0 then a else 2)=-1 ? [(a=-1)][..]
```

De oorspronkelijke uitvoer was geen antwoord maar:

```text
NullPointerException: getBinding(...) is null
  at org.modelingvalue.nelumbo.logic.InferResult.falseBindings
```

De queryvariabele `a` komt zowel in de conditie `a<0` als in de tak `a` voor.

## Oorzaak

De regel voor een conditionele expressie splitst de queryvariabele in interne
variabelen. Bij het matchen wordt een latere variabele hernoemd, bijvoorbeeld van
`a` naar `n1`.

`Node.getBinding` past die hernoeming alleen toe op noden die daarna worden
verwerkt. `Rule.infer` gebruikt de binding daarna zonder die hernoeming ook op de
eerder gebonden subtermen toe te passen.

Daardoor bestaan `a` en `n1` in de conditie verkeerdelijk naast elkaar. De inferentie
kan dan wel `n1=-1` afleiden, maar verliest het verband met `a`. Zo ontstaat een
onmogelijke falsehood waarin `a` zowel `0` als `-1` zou moeten zijn:

```text
0<0 then -1 else 2=-1
```

`InferResult.falseBindings()` probeert die falsehood met de query te unificeren.
Dat kan niet, dus `getBinding()` geeft terecht `null`. De NPE is dus een laat
symptoom en niet de hoofdoorzaak.

## Fix

In `Node.getBinding` worden bij een nieuwe variabelehernoeming ook de al bestaande
bindings in `vars` bijgewerkt. Zo volgt een eerdere binding als `p1 -> a` de nieuwe
hernoeming `a -> n1` meteen. Daardoor gebruiken conditie en consequentie weer dezelfde
variabele-identiteit.

Een eerdere proef met het achteraf normaliseren van `consequence` en `condition` in
`Rule.infer` is verworpen: die veranderde recursieve regels zoals Fibonacci. De
uiteindelijke wijziging zit alleen in de matching zelf en laat de regeluitvoering
ongemoeid.

Er zijn geen filters toegevoegd die onverenigbare feiten of falsehoods gewoon
verwijderen. Die zouden het symptoom verbergen en geldige inferentie kunnen
weglaten.

## Aangescherpte verwachting

De fix levert voor de oorspronkelijke query:

```text
[(a=-1)][(a=0),..]
```

De falsehood `a=0` is hier correct: `0<0` is onwaar en dan is `2=-1` eveneens
onwaar. De oude verwachting liet die geldige falsehood weg en is daarom
aangescherpt.

## Regressietests

De repro is verplaatst van `bugs/` naar `tests/` en dekt nu vijf gevallen:

- gedeelde variabele in de `then`-tak: `a=-1`;
- variabele in de `else`-tak: `a=3`;
- omgekeerde vergelijking: `a=1`;
- grondgeval waar: `()`;
- grondgeval onwaar: geen feiten en geen falsehoods.

De test bevat tevens de correcte `a=0`-falsehood bij alle drie variabele
conditionelen. `KnownBugsTest.thenElseSharedVariableNpe` is vervangen door
`RegressionTest.thenElseSharedVariable`.

## Verificatie

- De volledige JUnit-suite is na de single-hole-terugdraaiing **BUILD SUCCESSFUL
  in 15 min**: 1.312 tests, 0 mislukt, 0 fouten en 23 overgeslagen.
- De gerichte regressietest is groen.
- Het volledige CLI-harnas telt **20 bekende bugs** nadat de aparte
  single-hole-validatie is teruggedraaid.
- SpotBugs blijft op **302 bevindingen in 13 rapporten**, zonder extra null- of
  resource-waarschuwingen.
- De tijdelijke diagnose- en filterexperimenten zijn niet in de fix achtergebleven.

De expliciete semantische afweging voor de makers staat in
`werkplaats/bevindingen/20261120-semantische-impact-fixes.md`.
