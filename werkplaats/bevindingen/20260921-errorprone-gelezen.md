# Wat de Error Prone-uitkomst betekent

Aanleiding: `werkplaats/metingen/20260921-vorm-errorprone.md` geeft 178
bevindingen. Het merendeel is stijl en modernisering. Dit bestand legt vast wat
het lezen van de inhoudelijk ogende opleverde. Alles hieronder is duiding,
tenzij er "gemeten" bij staat.

---

## B-011 — de dubbelklik-detectie leunt op gedrag dat vanaf JDK 22 mogelijk niet meer geldt

**Status: weerlegd voor JDK 25** op 2026-09-21 — was *vermoeden*. Open voor
JDK 22–24.

**De toets.** Temurin 25.0.4.1+1 is naast 21 geïnstalleerd (`~/.local/jdk-25`)
en op beide is een programma van tien regels gedraaid dat `System.console()`
afdrukt, in drie situaties:

| situatie | JDK 21 | JDK 25 |
|---|---|---|
| geen terminal (stdin en stdout omgeleid) | `null` | `null` |
| alleen stdin omgeleid | `null` | `null` |
| wél een terminal (pseudo-tty via `script`) | een `Console` | een `Console`, `isTerminal()` = `true` |

Op JDK 25 geeft `System.console()` zonder terminal dus `null`, net als op 21.
De dubbelklik-detectie van het project werkt daar zoals bedoeld. De
waarschuwing van Error Prone beschrijft het gedrag dat met JDK 22 kwam; op 25
is het kennelijk teruggedraaid. **Niet gemeten:** JDK 22, 23 en 24. Dat zijn
geen LTS-versies en ze worden niet meer onderhouden, maar wie er een draait kan
het probleem hebben.

**Les.** Dit was de bevinding die het meest beloofde, en hij klopte niet voor
de JDK die ertoe doet. De bron was één melding van een gereedschap, niet een
waarneming. De tekst hieronder is de oorspronkelijke vastlegging en blijft
staan.

**Gemeten:** Error Prone meldt vier keer `SystemConsoleNull`: "System.console()
no longer returns null in JDK 22 and newer versions". De vier plekken, met `rg`
bevestigd:

| plek | wat de code ermee doet |
|---|---|
| `cli/NelumboCli.java:95` | geen argumenten + `System.console() == null` + een beeldscherm → open het venster (het jar is dubbel aangeklikt) |
| `cli/NelumboCli.java:275` | `System.console() != null` → kies de JLine-terminal voor de REPL, anders een gewone lezer |
| `server/ServerGui.java:54` | `System.console() == null` → toon het statusvenster van de server |
| `mcp/Main.java:116` | `System.console() == null` → toon de registratie-instructies |

**Duiding.** De `CLAUDE.md` van het project beschrijft dit als ontwerp: "shown
when `System.console()==null && !GraphicsEnvironment.isHeadless()` - i.e.
double-clicked jars". Het project vraagt Java 21 of hoger. Als
`System.console()` op een nieuwere JDK ook zonder terminal een `Console`
teruggeeft, dan:

- opent een dubbel aangeklikt jar geen venster meer, en gebeurt er voor de
  gebruiker niets;
- kiest de REPL ook bij doorgesluisde invoer de JLine-terminal, terwijl die
  invoer volgens de documentatie juist scriptbaar moet blijven.

**Wat onzeker is.** Het gedrag van `System.console()` is tussen JDK 22 en 25
meer dan eens gewijzigd, en er bestaat een systeemeigenschap (`jdk.console`)
die het stuurt. Wat een bepaalde JDK-versie precies doet is hier niet gemeten
en niet opgezocht; de bron is alleen de melding van Error Prone. Sinds JDK 22
bestaat `Console.isTerminal()`, dat de vraag "zit er een mens aan een terminal"
rechtstreeks beantwoordt.

**Hoe te toetsen.** Dit is precies het werk van de getrouwheid-lens: installeer
een tweede JDK (22 of nieuwer; de Java-toolchain van de dotfiles noemt dat apt
25 levert) en vraag op beide JDK's, met de invoer omgeleid zodat er geen
terminal is, wat `System.console()` teruggeeft:

```sh
echo 'System.out.println(System.console());' | jshell -s - < /dev/null
echo ':quit' | java -jar cli/build/libs/nelumbo-cli-*.jar -i
```

Geeft de nieuwere JDK een `Console` waar JDK 21 `null` geeft, dan is het
vermoeden bevestigd. (De commando's zijn nog niet gedraaid.)

---

## B-012 — een ingebouwde zelfcontrole van de parser staat uit

**Status: getoetst** dat hij uit staat (code gelezen, 2026-09-21); **vermoeden**
over het waarom

**Gemeten:** `ParserResult.checkAssertions()`
(`syntax/ParserResult.java:97-98`) begint met
`if (false && tokenizerResult != null && root != null && U.areAssertsEnabled())`.
Error Prone meldt: deze uitdrukking is altijd `false`. De body zet de
ontlede boom terug om in tekst (`root.deparse(sb)`).

**Duiding.** Dit is een rondreis-controle: ontleed de tekst, zet de boom terug
om in tekst, en vergelijk. In de termen van de testfilosofie in de dotfiles is
dat een *metamorfe orakel* — een van de weinige manieren om een parser te
toetsen zonder voor elke invoer het juiste antwoord te kennen. Hij is met de
hand uitgeschakeld. Waarom is niet nagegaan; de git-geschiedenis van die regel
zegt het vermoedelijk. Mogelijke redenen: te traag, of hij faalde en is
uitgezet in afwachting van een reparatie.

**Waarom dit ertoe doet.** De diepte-meting wees `syntax` aan als het zwakste
pakket van de kern (59% opgemerkt, 135 overlevenden), en de `string`- en
deparse-methoden van de patronen staan bovenaan de lijst van overlevenden. Een
werkende rondreis-controle zou precies die code toetsen. Dat hij uit staat en
dat díe code zwak getest is, hangt mogelijk samen.

---

## B-013 — twee meldingen die op een fout lijken en het niet zijn

**Status: getoetst** (code gelezen, 2026-09-21) — vastgelegd zodat niemand ze
opnieuw najaagt

- `JavaPeriodGetDays` in `datetime/GreaterThan.java:72`. Error Prone
  waarschuwt dat `Period.getDays()` alleen het dagen-deel geeft. De code doet
  het goed: `toTotalMonths() * 30L + getDays()`, met in het commentaar erboven
  dat dit een uitdrukkelijke conventie is en geen exacte ordening.
- `BadInstanceof` in `logic/Predicate.java:423`. Een `instanceof Node` op iets
  dat al een `Variable` (dus een `Node`) is. Het dient hier als null-controle
  met een patroonvariabele; overbodig streng getypeerd, niet fout.

---

## Wat hier nog niet bekeken is

- `ReferenceEquality` (27): vergelijken met `==` in plaats van `equals`. In een
  systeem met onveranderlijke, mogelijk gedeelde knopen kan dat opzet zijn
  (sneller, en juist als gelijke knopen hetzelfde object zijn). Maar het raakt
  aan B-005 en B-006, waar gelijkheid van termen niet doet wat je verwacht.
  Van alles wat nog ligt is dit het meest waard om te lezen.
- `EqualsGetClass` (3, `Node.java:153`): `equals` vergelijkt op exacte klasse.
  Zelfde reden.
- `FutureReturnValueIgnored` (8, `lsp/server`): een `Future` waarvan de
  uitkomst nooit bekeken wordt; een fout daarin verdwijnt stil.
- `EmptyCatch` (3), `DefaultCharset` (2, `syntax/Parser.java:46` — de parser
  leest met de tekenset van het platform, dus een `.nl`-bestand met niet-ASCII
  tekens kan op Windows anders ontleed worden dan op Linux).
- `WaitNotInLoop` (1, de Swing-editor).

## Wat de twee vorm-instrumenten naast elkaar laten zien

SpotBugs (238) en Error Prone (178) overlappen nauwelijks: SpotBugs vond vooral
"je geeft je interne toestand weg", Error Prone vooral verouderde en
verwarrende constructies. De testcode is bij beide vrijwel schoon (3 en 11
bevindingen). Geen van beide vond iets in de inferentie dat B-007 verklaart.
