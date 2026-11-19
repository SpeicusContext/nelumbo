# Overlevende mutanten in `logic` — wat erachter zit

Aanleiding: de diepte-meting op het pakket `logic`
(`werkplaats/metingen/20260921-diepte-logic.md`) gaf 96 overlevende mutanten.
Een overlevende mutant is een wijziging in de code die geen enkele test
opmerkt. Dat kan een gat in de tests zijn, maar ook een wijziging die het
gedrag niet verandert (een *equivalente* mutant). Geen instrument kan dat
onderscheid maken; het vraagt lezen. Dit bestand legt vast wat dat lezen
opleverde voor de twee methoden die het eerst bekeken zijn.

Gelezen op 2026-09-21 tegen `develop` `34b11881`. Alles hieronder is duiding,
tenzij er uitdrukkelijk "gemeten" bij staat.

---

## B-001 — `BinaryPredicate.order`: de overlevenden zijn geen gat

**Status: vermoeden** (gelezen, niet getoetst)

**Gemeten:** 15 van de 18 mutanten in `BinaryPredicate.order`
(`logic/BinaryPredicate.java:105-117`) overleven; de overige 3 hebben geen
dekking. Het is de methode met de meeste overlevenden van het pakket.

**Wat de methode doet.** Zij bepaalt in welke volgorde de twee helften van een
`And`, `Or` of `When` worden uitgerekend: een `NBoolean` eerst, anders
omgekeerd als `REVERSE_NELUMBO` aanstaat, anders willekeurig als
`RANDOM_NELUMBO` aanstaat.

**Duiding.** Voor een `And` en een `Or` hoort de volgorde de uitkomst niet te
veranderen. Dat is precies de eigenschap die de suite van het project bewaakt
door tests tien keer in willekeurige volgorde te draaien. Een mutant die de
volgorde omdraait overleeft dus *terecht*: zou hij gedood worden, dan hing een
uitkomst van de volgorde af, en dat zou juist een fout zijn. De elf
"negated conditional"-overlevenden vallen hieronder.

De vier overlevenden van het soort "geef `true` terug in plaats van `false`"
zijn equivalent om een eenvoudiger reden: de enige aanroep van `order`
(`BinaryPredicate.java:47`) gebruikt de teruggegeven waarde niet.

**Wat dit niet dekt.** `When` overschrijft `order` (`logic/When.java:89`). Een
`When` is niet symmetrisch; of de redenering hierboven daar ook geldt is niet
bekeken.

**Gevolg voor het lezen van de score.** Deze 15 drukken de mutatiescore van
`BinaryPredicate` (59%) zonder dat er iets aan de tests schort. Wie de score
van `logic` als geheel leest, moet ze wegdenken.

---

## B-002 — `predDecl` in `BinaryPredicate.infer` lijkt een restant

**Status: vermoeden** (gelezen, niet getoetst)

In `BinaryPredicate.infer` wordt `predDecl` aangemaakt (regel 43), aan `order`
doorgegeven (regel 47) en daar mogelijk omgedraaid (`flip(decl)`), maar daarna
nergens gelezen. **Gemeten** met `rg 'predDecl' src/main/java`: de naam komt
alleen op die twee regels voor.

**Duiding.** Dode code, vermoedelijk overgebleven van een eerdere versie waarin
de declaraties wél gebruikt werden. Onschuldig voor het gedrag. Niet nagegaan:
of `When.order` de tweede parameter gebruikt, en wat de git-geschiedenis erover
zegt.

**Gewicht:** klein. Een opruimpunt, geen fout.

---

## B-003 — gelijkheid over geneste termen met een variabele is mogelijk ongetest

**Status: getoetst** op 2026-09-21 — was *vermoeden*. De proef en de uitkomst
staan in `20260921-gelijkheid-over-termen.md`: voor een niet-generieke `Struct`
is het gedrag juist en ontbreekt alleen de test. De proef bracht daarnaast
B-005 en B-006 aan het licht. De tekst hieronder is de oorspronkelijke
vastlegging en blijft staan.

**Gemeten:** in `Equal.eq(Object, Object, boolean[])`
(`logic/Equal.java:96-125`) overleven drie mutanten rond de tak voor geneste
termen: twee keer "negated conditional" op regel 98
(`left instanceof Node && right instanceof Node`) en "replaced return value
with null" op regel 99. De regels worden wél uitgevoerd door de tests.

**Duiding.** Schakel je die tak uit, dan valt de vergelijking van twee geneste
termen door naar gewone `equals` (regel 120). Bevat de geneste term geen
variabele, dan geeft dat hetzelfde antwoord: gelijk blijft gelijk, ongelijk
blijft ongelijk. Het verschil ontstaat pas als er *in* een geneste term een
variabele staat die gebonden moet worden, bijvoorbeeld `f(g(x)) = f(g(1))` met
als verwachte binding `x=1`. Dat de mutanten overleven betekent dan: geen test
stelt een gelijkheid waarbij een variabele twee niveaus diep gebonden wordt.

**Wat er gezocht is.** Met
`rg '\w+\(\w+\([a-z]\w*\)\)\s*=\s*\w+\(\w+\('` over `tests/*.nl` en
`examples/*.nl`: geen treffers. Dat patroon is grof. De juiste formulering is
dus: *niet gevonden met deze zoekopdracht*, niet: *bestaat niet*.

**Hoe te toetsen** (nog niet gedaan):

1. Schrijf een `.nl`-bestand met een functor van twee niveaus en de query
   `f(g(x)) = f(g(1)) ?` met de verwachting `[(x=1)]`.
2. Draai het met de CLI (`./gradlew :cli:cliJar`, dan
   `java -jar cli/build/libs/nelumbo-cli-*.jar bestand.nl`).
3. Klopt het antwoord, dan is dit een **ontbrekende test**: voeg hem toe en
   controleer met PIT dat de drie mutanten nu gedood worden. Klopt het niet,
   dan is het een **fout** en hoort hij als repro in de known-bug-suite.

Beide uitkomsten zijn klein, verifieerbaar en door een mens na te lopen.

---

## B-004 — een grensmutant in `Equal.eq` overleeft, onverklaard

**Status: vermoeden** (open vraag)

**Gemeten:** in `Equal.eq(Node, Node, boolean[])` overleeft op regel 80 de
mutant `i < left.length()` → `i <= left.length()`.

**Duiding.** Met `<=` loopt de lus één stap te ver en vraagt `left.get(i)` een
element voorbij het einde op. Je verwacht een fout, en dus een gedode mutant.
Dat hij overleeft betekent dat `get` voorbij het einde kennelijk geen fout
geeft, of dat de lus altijd eerder terugkeert. `get` komt uit `StructImpl` in
de bibliotheek immutable-collections, een ander project; vanuit deze repository
is het niet na te gaan.

**Gewicht:** onbekend. Kan onschuldig zijn (een `get` die `null` teruggeeft
waarna beide kanten gelijk zijn), kan ook wijzen op een ontbrekende
grenscontrole in de bibliotheek.

---

## Wat hier nog niet bekeken is

De overige overlevenden van `logic`, in volgorde van aantal: `NBoolean.init`
(6 van 10), `InferResultImpl.hashCode` (6 van 6 — vrijwel zeker equivalent: een
andere hashcode verandert het waarneembare gedrag meestal niet), `Rule.init`
(5 van 26), `Predicate.fixpoint` (4 van 11), `Predicate.infer` (4 van 38),
`Rule.biimply` (4 van 26), `Predicate.replace`, `Query.args`,
`InferResultImpl.toString`. De laatste drie in die rij (`fixpoint`, `infer`,
`biimply`) zijn de kern van het afleiden en stonden ook in de CRAP-lezing; daar
is lezen het meest waard.

## Les voor het lezen van mutatiescores op dit project

Het aantal overlevenden zegt weinig over de ernst. `order` had er 15 en bleek
geen gat; `eq` had er 5 en daar zit er mogelijk één. Een project dat
commutativiteit en volgorde-onafhankelijkheid als ontwerpdoel heeft, levert
vanzelf equivalente mutanten op in alles wat volgorde regelt.
