# Gelijkheid over samengestelde termen — wat een proef met de CLI liet zien

Aanleiding: bevinding B-003 (`20260921-overlevenden-logic.md`) vermoedde dat
gelijkheid over geneste termen met een variabele erin door geen test gedekt
wordt. Om dat te toetsen is op 2026-09-21 een proef gedaan. De proef
beantwoordde B-003 en bracht twee dingen aan het licht waar niet naar gezocht
werd.

## De proef

Drie `.nl`-bestanden in `werkplaats/bevindingen/proeven/`. Ze stellen dezelfde
soort vragen — twee gelijke termen, twee ongelijke termen, en een term met een
variabele erin — over drie soorten declaratie. De queries hebben bewust géén
verwachting: het doel was zien wat de engine antwoordt.

Gedraaid met de CLI uit de al gebouwde klassen van `develop` `34b11881`
(`java -ea -cp <klassen en jars> org.modelingvalue.nelumbo.cli.NelumboCli
<bestand>`), Temurin 21.0.12.1+1, Linux aarch64. Eén run per bestand.

**Gemeten uitvoer:**

| query | `Wrap`/`Deep :: Object` | `Wrap`/`Deep :: Struct` | generiek `Box<T> :: Struct` |
|---|---|---|---|
| twee gelijke termen, één niveau | `w(red)=w(red)` → `[][()]` | `[()][]` | `box(red)=box(red)` → `[()][]` |
| twee ongelijke termen, één niveau | `[][()]` | `[][()]` | — |
| twee gelijke termen, twee niveaus | `d(w(red))=d(w(red))` → `[][()]` | `[()][]` | `box(box(red))=box(box(red))` → `[()][]` |
| twee ongelijke termen, twee niveaus | `[][()]` | `[][()]` | `[][()]` |
| variabele in de term, één niveau | `w(c)=w(red)` → `[..][..]` | `[(c=red)][..]` | `box(c)=box(red)` → `[][..]` |
| variabele in de term, twee niveaus | `d(w(c))=d(w(red))` → `[..][..]` | `[(c=red)][..]` | `box(box(c))=box(box(red))` → `[][..]` |

Leeswijzer: `[feiten][onwaarheden]`. `[()][]` is "waar", `[][()]` is
"onwaar", `[(c=red)][..]` is "waar voor c=red, de rest open", `[..][..]` is
"niets bekend".

Alles onder deze streep is duiding.

---

## B-003 — bijgewerkt: gelijkheid over geneste termen met een variabele

**Status: getoetst** (2026-09-21, met de proef hierboven)

Voor een niet-generieke `Struct` werkt het zoals unificatie voorschrijft:
`d(w(c))=d(w(red))` geeft `[(c=red)][..]`. Het gedrag is dus goed; wat
ontbreekt is een test. `tests/langTest.nl` (sectie 8) toetst alleen gelijkheid
tussen termen *zonder* variabele.

**Nog te doen om dit af te ronden:** de twee queries met variabele (één en twee
niveaus, op een niet-generieke `Struct`) aan een test toevoegen en met PIT op
`logic.Equal` nagaan dat de drie overlevende mutanten op regel 98-99 dan gedood
worden. Pas dan is aangetoond dat de test het gat dicht dat de mutanten
aanwezen.

---

## B-005 — samengestelde termen op een `Object`-type zijn nooit gelijk, ook niet aan zichzelf

**Status: getoetst** dat het gebeurt; **vermoeden** over wat het betekent

**Gemeten:** met `Wrap :: Object` en `Wrap ::= w(<Color>)` geeft
`w(red)=w(red)` het antwoord `[][()]` — onwaar. Hetzelfde met `:: Struct` geeft
`[()][]` — waar. Het enige verschil tussen de twee bestanden is dat ene woord.

**Wat de documentatie zegt.** `docs/reference/stdlib/logic.md` regel 28-31: elke
operand van `=` is een `Literal`, een `Function` of een variabele, en de drie
gelijkheidsregels dekken die gevallen. Een functor op een kaal `Object`-type is
geen van drieën. `Struct` staat in `logic.nl` (regel 7) maar komt in `logic.md`
niet voor; de typen-tabel op regel 171 noemt het niet.

**Duiding.** Er zijn twee lezingen, en welke juist is kan alleen het project
zeggen:

1. *Zo bedoeld.* Wie structurele gelijkheid wil, declareert een `Struct`; een
   kaal `Object` heeft die niet. Dan is dit een **documentatiegat**: `Struct`
   is het sleutelwoord waar het om draait en het staat nergens uitgelegd.
2. *Niet zo bedoeld.* Dan is het een fout in de engine.

In beide lezingen is er iets dat een gebruiker op het verkeerde been zet: de
engine antwoordt op `w(red)=w(red)` niet "onbekend" en geeft geen melding, maar
een stellig **onwaar**. Een term die niet gelijk is aan zichzelf is een
uitspraak die in geen van beide lezingen klopt. Nelumbo onderscheidt juist
onwaarheid van onbekendheid; hier zou "onbekend" (`[..][..]`) of een
diagnostiek het eerlijke antwoord zijn.

**Gewicht:** dit is de bevinding waar een nieuwe gebruiker het eerst tegenaan
loopt — de proef zelf liep ertegenaan bij de eerste poging.

---

## B-006 — een generieke `Struct` bindt de variabele niet, een gewone wel

**Status: getoetst** dat het gebeurt; **vermoeden** over de oorzaak

**Gemeten:** `w(c)=w(red)` op de niet-generieke `Wrap :: Struct` geeft
`[(c=red)][..]`. `box(c)=box(red)` op de generieke `Box<T> :: Struct` uit
`tests/langTest.nl` geeft `[][..]`: geen binding. Op twee niveaus hetzelfde.
Gelijkheid tussen termen zónder variabele werkt op de generieke `Box` wel.

**Duiding.** Twee declaraties die alleen verschillen in generiek of niet geven
een ander antwoord op dezelfde vraag. Dat lijkt een fout in hoe een variabele
binnen een generieke functor wordt gebonden — mogelijk omdat het type van `T`
voor een variabele op dat moment niet vastligt. De recente commits op `develop`
gaan over generics (`bba88fc8` "rename generic types…", de branch
`uniqueGenericArgumentsFunctors` upstream); het kan zijn dat dit daar al
bekend is of geraakt wordt. **Niet nagegaan:** of het op die branches anders
is, en of een van de 25 bekende bugs dit al beschrijft (gezocht op
bestandsnaam en op `generic`/`Box<`: geen treffer die dit geval dekt).

**Gewicht:** als het een fout is, is het een kleine en scherpe repro — twee
regels declaratie en één query — van de soort die in hun known-bug-suite past.

---

## Wat deze proef niet zegt

- Eén run per bestand, op één machine. De CLAUDE.md van het project beschrijft
  uitkomsten die van naburige queries afhangen; de drie bestanden bevatten elk
  zes of vijf queries bij elkaar. Of een query los gedraaid hetzelfde antwoord
  geeft is niet getoetst.
- De proef draaide met de CLI. Het project documenteert dat dezelfde fout zich
  in de CLI en in de test-JVM anders kan tonen.
- Er is niet gekeken naar `master` of naar de werkbranches upstream.

---

**Hertoets 2026-11-19** (develop 125c2976, CLI, Temurin 21.0.12.1, zie
`20261119-hertoets-develop.md`): B-003 onveranderd correct. **B-005 weerlegd
als fout**: Object-termen geven nu `[..][..]` (onbekend) in plaats van een
stellig onwaar. **B-006 deels opgelost**: één niveau bindt nu; twee niveaus
nog steeds niet — daarvoor staat een repro in het format van het project op
branch `aiworkbench/hertoets-20261119`
(`bugs/generic-struct-nested-equality-binding.nl`).
