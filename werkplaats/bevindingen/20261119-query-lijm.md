# Een query zonder verwachting lijmt de volgende query eraan

Aanleiding: de bughunt van 2026-11-19 (proevenmatrix rond structs in
collecties). Alles hieronder is getoetst met de CLI van develop, tenzij er
"vermoeden" bij staat.

---

## B-052 — `q ?` gevolgd door een query die met `[` begint, wordt één statement

**Status: getoetst** (2026-11-19, CLI op develop)

**Gemeten.** Dit bestand bevat twee afzonderlijk geldige queries:

```
import nelumbo.collections
Integer i
i=1 ?
[1]=[1] ?
```

De eerste query verdwijnt met de parsefout `4:2: Unexpected token '1',
expected '(',']','..'`. De tweede query antwoordt normaal. Omgedraaid, of met
een verwachting achter de eerste query, is alles goed.

**Mechanisme (in de debug-output van de parser afgelezen).** De grammatica
van een query is `<Boolean> ? <(> <BINDING> <BINDING> <)?>`: na `?` mag
optioneel een verwacht-resultaat-lijst volgen. `OptionalPattern.state`
voegt die optionele route en het statement-einde samen. Begint de volgende
regel met `[`, dan neemt de parser de optionele route: hij leest die lijst
als de BINDING van de vorige query. Een lijstliteraal `[1]` is geen geldige
BINDING (die mag alleen `..` of `(x=l)`-paren bevatten), dus de parse faalt —
en er is geen backtracking om alsnog "nieuw statement" te kiezen. De
debug-print op het foutpunt toont de samengeplakte elementen:
`[{w(c)}=sw,'?','[']`.

**Waarom het project dit zelf niet ziet.** In alle `.nl`-resources van het
project komt de situatie niet voor (gemeten met een scan op 2026-11-19: geen
enkele regel die met `[` begint volgt op een regel die op `?` eindigt). Hun
queries dragen vrijwel altijd een verwachting, en dan is de optionele groep
al verbruikt. Een gebruiker die interactief zonder verwachtingen werkt — de
REPL, de speeltuin — loopt er juist snel tegenaan.

**Fixrichtingen (niet uitgeprobeerd).**

1. *Backtracken*: faalt de optionele BINDING, herlees de `[` dan als begin
   van een nieuw statement. Dit is de algemene oplossing, maar de parser is
   een state machine zonder backtracking; invoeren daarvan is ingrijpend.
2. *Lookahead op de sluitende `]`*: na een kandidaat-BINDING mag alleen nog
   een tweede BINDING of het statement-einde volgen. Staat daar `=` (zoals in
   `[1]=[1] ?`), dan is de BINDING-lezing onmogelijk en kan de parser meteen
   voor "nieuw statement" kiezen. Dat dekt het merendeel van de gevallen
   zonder echte backtracking.
3. *Alleen-zelfde-regel*: de optionele BINDING mag niet op een nieuwe regel
   beginnen. De minst ingrijpende wijziging, maar die verandert de taal:
   of meerregelige verwachtingen bedoeld zijn, kan alleen het project zeggen.
   In de eigen resources wordt die vorm nergens gebruikt.

**Repro:** `bugs/query-without-expectation-glues-next-list.nl` met
`@KnownBug`-methode `queryWithoutExpectationGluesNextList` (branch
`aiworkbench/bughunt-2`). De eerste query moet kaal blijven: géén verwachting
is precies de trigger.

## Wat deze bughunt verder opleverde en níét werd

- **Geen bug, bewust ontwerp:** een struct-gelijkheid met twee ongebonden
  variabelen geeft "onbekend". Dat is de guard `nrOfUnbound > 1` in
  `Predicate.infer` (regel 317), gedocumenteerd in
  `docs/reference/logic/statements.md`.
- **Geen nieuwe bug:** `owns(Piet,box(box(n)))` bindt niet — de generieke
  variant van zijn bekende `nested-argument-variable-not-navigated.nl`.
- **Vermoeden, niet bevestigd:** `{w(c),w(red)}={w(red)}` geeft `[][..]`
  in plaats van `[(c=red)][..]`. Singleton- en open-set-varianten binden wél.
  Of set-unificatie met duplicaat-eliminatie dit hoort te kunnen, is niet
  nagegaan; geen repro van gemaakt.
- **De B-006-fix dekt ook diepte 3 en paren met geneste generieke structs**:
  `box(box(box(c)))` en `pair(box(c),red)` binden correct.
