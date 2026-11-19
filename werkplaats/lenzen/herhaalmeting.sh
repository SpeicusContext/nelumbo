#!/bin/sh
# herhaalmeting — hoe vaak valt de testsuite om als er niets verandert?
#
# WAAROM DIT BESTAAT
#   De inferentie van Nelumbo draait parallel, en de CLAUDE.md van het project
#   beschrijft uitkomsten die van run tot run verschillen. Eén groene run zegt
#   dus niet dat elke run groen is. Voor mutatie-analyse (PIT) is dat getal
#   een voorwaarde: PIT draait tests honderden keren en telt elke mislukking
#   als "mutant gedood". Een test die uit zichzelf af en toe faalt, doodt
#   mutanten die hij niet ziet — de score wordt beter dan de suite is.
#
# WAT HET DOET
#   N keer `cleanTest test --continue`. `cleanTest` gooit alleen de
#   testuitslagen weg, zodat Gradle de tests werkelijk opnieuw draait zonder
#   alles opnieuw te compileren. Per run wordt vastgelegd: de exit-status van
#   Gradle (los van de uitvoer gemeten, niet achter een pipe), de tellingen uit
#   de JUnit-XML, en de naam van elke test die faalde of een fout gaf.
#
# GEBRUIK (vanuit de wortel van de repository)
#   sh werkplaats/lenzen/herhaalmeting.sh 10 build/lenzen/herhaal
#   sh werkplaats/lenzen/herhaalmeting.sh 10 build/lenzen/herhaal -DPARALLELISM=2
#   Een bestaande uitvoermap wordt aangevuld, niet overschreven: meerdere
#   aanroepen tellen op tot één meting.
#
# UITVOER
#   <map>/runs.tsv        één regel per run: nummer, exit, tests, gefaald,
#                         fouten, overgeslagen, seconden
#   <map>/mislukt.tsv     één regel per mislukte test per run
#   <map>/run-<n>.log     het Gradle-log van die run

set -eu

N="${1:-}"
DOEL="${2:-}"
if [ -z "$N" ] || [ -z "$DOEL" ]; then
    echo "gebruik: sh $0 <aantal runs> <uitvoermap> [extra gradle-argumenten]" >&2
    exit 2
fi
shift 2

if [ ! -x ./gradlew ]; then
    echo "FOUT: ./gradlew niet gevonden. Draai dit vanuit de wortel van de repository." >&2
    exit 2
fi

mkdir -p "$DOEL"
[ -f "$DOEL/runs.tsv" ] || printf 'run\texit\ttests\tgefaald\tfouten\tovergeslagen\tseconden\n' > "$DOEL/runs.tsv"
[ -f "$DOEL/mislukt.tsv" ] || printf 'run\tsoort\tklasse\ttest\n' > "$DOEL/mislukt.tsv"

# Doornummeren na wat er al staat (de kopregel telt niet mee).
AL=$(($(wc -l < "$DOEL/runs.tsv") - 1))

i=1
while [ "$i" -le "$N" ]; do
    RUN=$((AL + i))
    BEGIN=$(date +%s)
    RC=0
    ./gradlew cleanTest test --continue --console=plain "$@" > "$DOEL/run-$RUN.log" 2>&1 || RC=$?
    DUUR=$(($(date +%s) - BEGIN))

    # De XML lezen is geen shell-werk; de standaardbibliotheek van Python volstaat.
    python3 - "$RUN" "$RC" "$DUUR" "$DOEL" <<'PY'
import glob, sys, xml.etree.ElementTree as ET
run, rc, duur, doel = sys.argv[1:5]
tests = gefaald = fouten = overgeslagen = 0
mislukt = []
bestanden = glob.glob("**/build/test-results/test/*.xml", recursive=True)
for pad in bestanden:
    wortel = ET.parse(pad).getroot()
    tests += int(wortel.get("tests", 0)); gefaald += int(wortel.get("failures", 0))
    fouten += int(wortel.get("errors", 0)); overgeslagen += int(wortel.get("skipped", 0))
    for geval in wortel.iter("testcase"):
        for soort in ("failure", "error"):
            if geval.find(soort) is not None:
                mislukt.append((soort, geval.get("classname", "?"), geval.get("name", "?")))
if not bestanden:
    # Geen uitslagen is een andere uitspraak dan nul mislukkingen.
    tests = gefaald = fouten = overgeslagen = "GEEN-XML"
with open(f"{doel}/runs.tsv", "a", encoding="utf-8") as f:
    f.write(f"{run}\t{rc}\t{tests}\t{gefaald}\t{fouten}\t{overgeslagen}\t{duur}\n")
with open(f"{doel}/mislukt.tsv", "a", encoding="utf-8") as f:
    for soort, klasse, naam in mislukt:
        f.write(f"{run}\t{soort}\t{klasse}\t{naam}\n")
print(f"run {run}: exit {rc}, {tests} tests, {gefaald} gefaald, {fouten} fouten, {overgeslagen} overgeslagen, {duur}s")
PY
    i=$((i + 1))
done
