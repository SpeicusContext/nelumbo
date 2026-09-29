// Oracle-lens: hangt het antwoord op een query af van zijn buren?
//
// DE EIGENSCHAP, IN ÉÉN ZIN
//   Het antwoord op een query hangt af van de declaraties, feiten en regels in
//   het bestand — niet van welke ándere queries eronder of erboven staan.
//
// WAAROM DIT EEN ORAKEL IS (meta/testing/philosophy.md §Oracle, dotfiles)
//   Een testsuite kan niet uit zichzelf weten of een verwacht antwoord juist
//   is. Dit is een *metamorf* orakel: het kent het juiste antwoord niet, maar
//   het kent een relatie die hoe dan ook moet gelden. Twee runs van dezelfde
//   vraag, in een andere context, moeten hetzelfde zeggen. Wijken ze af, dan
//   is minstens één van beide fout — zonder dat iemand hoeft te weten welke.
//   Dat is precies wat een verwachting die uit een eerdere run is overgenomen
//   NIET kan: die bevestigt stabiliteit, geen juistheid.
//
// WAAROM JUIST DEZE EIGENSCHAP
//   De CLAUDE.md van het project noemt als open bug: "query results depending
//   on NEIGHBORING queries (undecided vs decided, and closed [(x)] vs open
//   [(x),..] forms)". Er is een repro voor
//   (bugs/neighbor-query-changes-result.nl), maar geen bewaker die de hele
//   testverzameling erop naloopt. Dit programma is die bewaker.
//
// HOE
//   Per bestand: alle regels die een query zijn worden eruit gelicht. Run A is
//   het hele bestand. Run B is, per query, alleen de niet-query-regels plus
//   die ene query. Beide keren wordt het FEITELIJKE antwoord genoteerd (niet
//   of het aan de verwachting voldeed). Verschillen die antwoorden, dan hangt
//   het antwoord van de buren af.
//
// GEBRUIK (vanuit de wortel, tegen de gebouwde klassen)
//   CP=build/classes/java/main:build/resources/main:<immutable-collections.jar>
//   java -cp "$CP" werkplaats/lenzen/OracleBuurman.java <bestand.nl> ...
//   java -cp "$CP" werkplaats/lenzen/OracleBuurman.java --map src/main/resources/.../tests
//
// WAT HET NIET VANGT
//   Een fout die in beide runs hetzelfde verkeerde antwoord geeft. Een
//   metamorf orakel toetst een relatie, geen waarheid.
//   En: het splitsen is regelgebaseerd. Een query die over meerdere regels
//   loopt of binnen een scope-blok `{ }` staat, wordt overgeslagen — zo'n
//   bestand wordt gemeld als "niet te splitsen" en niet stilzwijgend gunstig
//   beoordeeld.

import org.modelingvalue.nelumbo.tools.NelumboEvaluator;
import org.modelingvalue.nelumbo.tools.NelumboEvaluator.EvalResult;
import org.modelingvalue.nelumbo.tools.NelumboEvaluator.QueryOutcome;

import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.stream.Stream;

public class OracleBuurman {

    private static final long DEADLINE_MS = 60_000;

    record Afwijking(String bestand, String query, String samen, String alleen) {
    }

    private final List<Afwijking> afwijkingen = new ArrayList<>();
    private final List<String> nietTeSplitsen = new ArrayList<>();
    private int bestanden, queries;

    public static void main(String[] args) throws IOException {
        List<Path> paden = new ArrayList<>();
        for (int i = 0; i < args.length; i++) {
            if (args[i].equals("--map")) {
                try (Stream<Path> s = Files.list(Path.of(args[++i]))) {
                    s.filter(p -> p.toString().endsWith(".nl")).sorted().forEach(paden::add);
                }
            } else {
                paden.add(Path.of(args[i]));
            }
        }
        if (paden.isEmpty()) {
            System.err.println("gebruik: java OracleBuurman.java [--map <map>] <bestand.nl> ...");
            System.exit(2);
        }
        OracleBuurman lens = new OracleBuurman();
        for (Path p : paden) {
            lens.onderzoek(p);
        }
        System.exit(lens.rapporteer() ? 1 : 0);
    }

    private void onderzoek(Path pad) throws IOException {
        String bron = Files.readString(pad);
        String naam = pad.getFileName().toString();
        List<String> regels = List.of(bron.split("\n", -1));

        // Een scope-blok verandert wat een regel betekent; dan is regelgewijs
        // splitsen niet geldig. Luid overslaan in plaats van stil goedkeuren.
        if (regels.stream().anyMatch(r -> r.strip().equals("{") || r.strip().equals("}"))) {
            nietTeSplitsen.add(naam + " (bevat een scope-blok)");
            return;
        }
        List<Integer> queryRegels = new ArrayList<>();
        for (int i = 0; i < regels.size(); i++) {
            if (isQuery(regels.get(i))) {
                queryRegels.add(i);
            }
        }
        if (queryRegels.size() < 2) {
            return; // zonder buren valt er niets te vergelijken
        }
        bestanden++;

        EvalResult samen;
        try {
            samen = NelumboEvaluator.evaluate(bron, naam, DEADLINE_MS);
        } catch (Throwable t) {
            // Een uitzondering uit de engine is geen diagnostiek maar een crash.
            // Die hoort gemeld, niet doorgegeven: het bestand vertelt dan iets
            // over de ingang, en de andere bestanden moeten nog gedraaid worden.
            nietTeSplitsen.add(naam + " (de hele run crasht: " + kort(t) + ")");
            return;
        }
        if (!samen.diagnostics().isEmpty() && samen.queries().isEmpty()) {
            nietTeSplitsen.add(naam + " (evalueert niet: " + samen.diagnostics().get(0).message() + ")");
            return;
        }
        // De bewaker op de bewaker: de engine weet hoeveel queries het bestand
        // heeft. Wijkt mijn regelgewijze telling daarvan af, dan klopt de
        // splitsing niet en is elke uitkomst voor dit bestand verdacht. Dan
        // overslaan met de reden erbij, niet doorrekenen.
        if (samen.queries().size() != queryRegels.size()) {
            nietTeSplitsen.add(naam + " (de engine telt " + samen.queries().size()
                    + " queries, deze splitsing " + queryRegels.size() + ")");
            return;
        }
        Map<String, String> samenPerQuery = new LinkedHashMap<>();
        for (QueryOutcome q : samen.queries()) {
            samenPerQuery.put(q.query(), q.result());
        }

        for (int regelnr : queryRegels) {
            // Het bestand zonder de andere queries.
            StringBuilder alleen = new StringBuilder();
            for (int i = 0; i < regels.size(); i++) {
                if (!queryRegels.contains(i) || i == regelnr) {
                    alleen.append(regels.get(i)).append('\n');
                }
            }
            EvalResult los;
            try {
                los = NelumboEvaluator.evaluate(alleen.toString(), naam, DEADLINE_MS);
            } catch (Throwable t) {
                // Samen wél, alleen niet: dat is een afwijking en geen overslag.
                afwijkingen.add(new Afwijking(naam, regels.get(regelnr).strip(),
                        "(evalueert)", "CRASH: " + kort(t)));
                continue;
            }
            if (los.queries().size() != 1) {
                nietTeSplitsen.add(naam + ":" + (regelnr + 1) + " (los geeft "
                        + los.queries().size() + " queries)");
                continue;
            }
            queries++;
            QueryOutcome q = los.queries().get(0);
            String samenResultaat = samenPerQuery.get(q.query());
            if (samenResultaat == null) {
                nietTeSplitsen.add(naam + ":" + (regelnr + 1) + " (query niet terug te vinden in de hele run)");
            } else if (!Objects.equals(samenResultaat, q.result())) {
                afwijkingen.add(new Afwijking(naam, q.query(), samenResultaat, q.result()));
            }
        }
    }

    /** De diepste oorzaak, in één regel. */
    private static String kort(Throwable t) {
        Throwable oorzaak = t;
        while (oorzaak.getCause() != null && oorzaak.getCause() != oorzaak) {
            oorzaak = oorzaak.getCause();
        }
        String bericht = oorzaak.getMessage();
        return oorzaak.getClass().getSimpleName() + (bericht == null ? "" : ": " + bericht);
    }

    /**
     * Is deze regel een query?
     * <p>
     * Niet "er staat een '?' in": Nelumbo gebruikt datzelfde teken voor de
     * ternaire operator die een gebruiker zelf kan declareren
     * ({@code T ::= <Boolean> ? <T> : <T>}) en in regels die daarvan gebruik
     * maken. Een eerdere versie van dit programma telde die als query, gooide
     * ze bij het isoleren weg, en meldde vervolgens een afwijking die door die
     * verminking zelf kwam ({@code examples/max.nl}, gevonden 2026-09-22).
     * <p>
     * De vorm van een query staat in {@code logic.nl}:
     * {@code <Boolean#0> ? <(> <BINDING> <BINDING> <)?>} — het vraagteken komt
     * áchteraan, hooguit gevolgd door de verwachte bindingen. Een declaratie
     * ({@code ::=}) of een regel ({@code <=>}) is nooit een query.
     */
    private static boolean isQuery(String regel) {
        String zonderCommentaar = stripCommentaar(regel).strip();
        if (zonderCommentaar.contains("::=") || zonderCommentaar.contains("<=>")) {
            return false;
        }
        int vraag = laatsteVraagteken(zonderCommentaar);
        if (vraag < 0) {
            return false;
        }
        // Na het vraagteken hooguit de verwachting, bijvoorbeeld [(z=16)][..].
        return zonderCommentaar.substring(vraag + 1).strip().matches("(\\[.*\\])?");
    }

    private static String stripCommentaar(String regel) {
        boolean inTekst = false;
        for (int i = 0; i < regel.length(); i++) {
            char c = regel.charAt(i);
            if (c == '"') {
                inTekst = !inTekst;
            } else if (!inTekst && c == '/' && i + 1 < regel.length() && regel.charAt(i + 1) == '/') {
                return regel.substring(0, i);
            }
        }
        return regel;
    }

    private static int laatsteVraagteken(String regel) {
        boolean inTekst = false;
        int laatste = -1;
        for (int i = 0; i < regel.length(); i++) {
            char c = regel.charAt(i);
            if (c == '"') {
                inTekst = !inTekst;
            } else if (!inTekst && c == '?') {
                laatste = i;
            }
        }
        return laatste;
    }

    private boolean rapporteer() {
        System.out.printf("Oracle-lens (buur-onafhankelijkheid): %d bestand(en), %d quer(y)(ies) los herhaald%n",
                bestanden, queries);
        System.out.printf("%nAfwijkingen: %d%n", afwijkingen.size());
        for (Afwijking a : afwijkingen) {
            System.out.printf("  %s%n    query:      %s%n    met buren:  %s%n    alleen:     %s%n",
                    a.bestand(), a.query(), a.samen(), a.alleen());
        }
        if (afwijkingen.isEmpty()) {
            System.out.println("  (elk antwoord was gelijk met en zonder buren)");
        }
        System.out.printf("%nOvergeslagen: %d%n", nietTeSplitsen.size());
        nietTeSplitsen.forEach(s -> System.out.println("  " + s));
        return !afwijkingen.isEmpty();
    }
}
