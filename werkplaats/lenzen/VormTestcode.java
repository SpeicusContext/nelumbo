// Vorm-lens, testcode-kant: is de TEST zelf correct geschreven?
//
// WAAROM DIT BESTAAT
//   SpotBugs en Error Prone kijken naar productiecode. De vorm-lens uit
//   meta/testing/philosophy.md (dotfiles) vraagt iets anders: "Is de test zelf
//   correct geschreven?" — een groene suite heeft alleen informatiewaarde als
//   de tests structureel deugen. Daar staat een tabel met elf invarianten; dit
//   programma toetst er zeven van (zie §NIET GETOETST).
//
// WAAROM JAVA EN NIET PYTHON
//   philosophy.md §native testen: test elke taal met haar eigen gereedschap,
//   want de compiler van die taal is het vangnet. De JDK draagt javac's Tree
//   API (com.sun.source) — de parser die het project zelf compileert. Een
//   analyse met reguliere expressies zou de tekenreeks meten in plaats van de
//   eigenschap (philosophy.md §Wat een bewaker meet).
//
// GEBRUIK (vanuit de wortel; Java 21+, enkel bestand, geen build nodig)
//   java werkplaats/lenzen/VormTestcode.java src/test/java lsp/server/src/test/java
//   java werkplaats/lenzen/VormTestcode.java --streng src/test/java
//
// UITGANG
//   0  geen bevindingen, of bevindingen zonder --streng
//   1  bevindingen met --streng
//   2  een pad bestaat niet, of er is geen enkel testbestand gevonden
//
// HELPERS TELLEN ALS VERIFICATIE
//   De tests van dit project asserteren meestal indirect: testResource("x.nl")
//   doet het werk in NelumboTestBase. Een controle die alleen naar assert* in
//   de testmethode zelf kijkt, zou elke test als "zonder verificatie" melden —
//   een bewaker die het verkeerde meet. Daarom worden eerst alle methoden
//   verzameld die (direct of via elkaar) asserteren, en telt een aanroep
//   daarvan als verificatie.
//
// NIET GETOETST, EN WAAROM (declaratie-discipline: een leemte hoort uitgesproken)
//   - "Geen tautologische mock assertions": dit project mockt niet.
//   - "Geen magic numbers (>2 per assert)": te veel oordeel; een getal in een
//     assertie is in een taal-testsuite vaak juist de specificatie.
//   - "Geen runtime source-inspectie": hier niet van toepassing.
//   - "Test-class docstrings verplicht" wordt WEL geteld maar als aparte,
//     lichtere categorie (javadoc op de klasse), omdat het geen fout is maar
//     een leesbaarheidseis.

import com.sun.source.tree.*;
import com.sun.source.util.*;
import javax.tools.*;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import java.util.stream.*;

public class VormTestcode {

    /** Een bevinding: bestand, regel, invariant, uitleg. */
    record Bevinding(String bestand, long regel, String invariant, String wat) {
        @Override
        public String toString() {
            return String.format("%-28s %-26s %s:%d", invariant, wat, bestand, regel);
        }
    }

    private static final Set<String> TEST_ANNOTATIES = Set.of(
            "Test", "RepeatedTest", "ParameterizedTest", "TestFactory", "TestTemplate", "KnownBug");
    private static final Set<String> BREDE_EXCEPTIES = Set.of("Exception", "Throwable", "RuntimeException");
    private static final int ASSERTION_ROULETTE = 10;

    private final List<Bevinding> bevindingen = new ArrayList<>();
    private int testklassen, testmethoden;

    public static void main(String[] args) throws IOException {
        List<String> paden = new ArrayList<>();
        boolean streng = false;
        for (String a : args) {
            if (a.equals("--streng")) {
                streng = true;
            } else {
                paden.add(a);
            }
        }
        if (paden.isEmpty()) {
            System.err.println("gebruik: java VormTestcode.java [--streng] <map met testcode> ...");
            System.exit(2);
        }
        List<Path> bestanden = new ArrayList<>();
        for (String p : paden) {
            Path pad = Path.of(p);
            if (!Files.isDirectory(pad)) {
                System.err.println("FOUT: " + pad + " is geen map.");
                System.exit(2);
            }
            try (Stream<Path> s = Files.walk(pad)) {
                s.filter(f -> f.toString().endsWith(".java")).forEach(bestanden::add);
            }
        }
        if (bestanden.isEmpty()) {
            // Nul bestanden geeft nul bevindingen, en dat ziet er hetzelfde uit
            // als een schone suite. Luid falen (philosophy.md §Een controle die
            // overslaat, controleert niet).
            System.err.println("FOUT: geen enkel .java-bestand gevonden onder " + paden + ".");
            System.exit(2);
        }
        VormTestcode lens = new VormTestcode();
        lens.analyseer(bestanden);
        System.exit(lens.rapporteer(streng) && streng ? 1 : 0);
    }

    private void analyseer(List<Path> bestanden) throws IOException {
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        try (StandardJavaFileManager fm = compiler.getStandardFileManager(null, null, null)) {
            Iterable<? extends JavaFileObject> units =
                    fm.getJavaFileObjectsFromPaths(bestanden.stream().map(Path::toAbsolutePath).toList());
            JavacTask task = (JavacTask) compiler.getTask(null, fm, d -> {
            }, List.of("-proc:none"), null, units);
            List<CompilationUnitTree> bomen = new ArrayList<>();
            task.parse().forEach(bomen::add);

            // Ronde 1: welke methoden asserteren? Fixpunt, want een helper kan
            // een andere helper aanroepen (testResource -> testString -> assert).
            Map<String, Set<String>> aanroepen = new HashMap<>();
            Set<String> asserteert = new HashSet<>();
            for (CompilationUnitTree cu : bomen) {
                new AssertieScanner(aanroepen, asserteert).scan(cu, null);
            }
            for (boolean veranderd = true; veranderd; ) {
                veranderd = false;
                for (var e : aanroepen.entrySet()) {
                    if (!asserteert.contains(e.getKey()) && e.getValue().stream().anyMatch(asserteert::contains)) {
                        asserteert.add(e.getKey());
                        veranderd = true;
                    }
                }
            }

            // Ronde 2: de invarianten.
            for (CompilationUnitTree cu : bomen) {
                new InvariantScanner(cu, task, asserteert).scan(cu, null);
            }
        }
    }

    /** Verzamelt per methode welke methoden zij aanroept, en welke zelf asserteren. */
    private class AssertieScanner extends TreeScanner<Void, Void> {
        private final Map<String, Set<String>> aanroepen;
        private final Set<String> asserteert;
        private String huidige;

        AssertieScanner(Map<String, Set<String>> aanroepen, Set<String> asserteert) {
            this.aanroepen = aanroepen;
            this.asserteert = asserteert;
        }

        @Override
        public Void visitMethod(MethodTree m, Void v) {
            String vorige = huidige;
            huidige = m.getName().toString();
            aanroepen.computeIfAbsent(huidige, k -> new HashSet<>());
            super.visitMethod(m, v);
            huidige = vorige;
            return null;
        }

        @Override
        public Void visitMethodInvocation(MethodInvocationTree n, Void v) {
            String naam = naamVan(n.getMethodSelect());
            if (huidige != null) {
                if (isAssertie(naam)) {
                    asserteert.add(huidige);
                } else {
                    aanroepen.computeIfAbsent(huidige, k -> new HashSet<>()).add(naam);
                }
            }
            return super.visitMethodInvocation(n, v);
        }

        @Override
        public Void visitAssert(AssertTree n, Void v) {
            if (huidige != null) {
                asserteert.add(huidige); // een Java-assert telt ook als verificatie
            }
            return super.visitAssert(n, v);
        }
    }

    /** Toetst de invarianten per testklasse en testmethode. */
    private class InvariantScanner extends TreeScanner<Void, Void> {
        private final CompilationUnitTree cu;
        private final SourcePositions posities;
        private final DocTrees docs;
        private final Trees trees;
        private final Set<String> asserteert;
        private String klasse;
        private boolean inTestklasse;

        InvariantScanner(CompilationUnitTree cu, JavacTask task, Set<String> asserteert) {
            this.cu = cu;
            this.trees = Trees.instance(task);
            this.posities = trees.getSourcePositions();
            this.docs = DocTrees.instance(task);
            this.asserteert = asserteert;
        }

        private long regel(Tree t) {
            return cu.getLineMap().getLineNumber(posities.getStartPosition(cu, t));
        }

        private String bestand() {
            String n = cu.getSourceFile().getName();
            int i = n.indexOf("/src/");
            return i < 0 ? n : n.substring(n.lastIndexOf('/', i - 1) + 1);
        }

        @Override
        public Void visitClass(ClassTree c, Void v) {
            String vorige = klasse;
            boolean vorigeIn = inTestklasse;
            klasse = c.getSimpleName().toString();
            boolean heeftTests = c.getMembers().stream()
                    .anyMatch(m -> m instanceof MethodTree mt && isTestmethode(mt));
            if (heeftTests) {
                testklassen++;
                inTestklasse = true;
                TreePath pad = TreePath.getPath(cu, c);
                if (pad != null && docs.getDocCommentTree(pad) == null) {
                    meld(c, "geen klasse-javadoc", klasse);
                }
            }
            super.visitClass(c, v);
            klasse = vorige;
            inTestklasse = vorigeIn;
            return null;
        }

        @Override
        public Void visitMethod(MethodTree m, Void v) {
            if (!isTestmethode(m)) {
                return super.visitMethod(m, v);
            }
            testmethoden++;
            String naam = klasse + "." + m.getName();
            BlockTree body = m.getBody();
            if (body == null || body.getStatements().isEmpty()) {
                meld(m, "lege testmethode", naam);
                return super.visitMethod(m, v);
            }
            if (!asserteert.contains(m.getName().toString())
                    && !new HeeftVerificatie(asserteert).scan(body, false)) {
                meld(m, "geen verificatie", naam);
            }
            BodyScanner scanner = new BodyScanner(naam);
            scanner.scan(body, null);
            if (scanner.kaleAsserts > ASSERTION_ROULETTE) {
                meld(m, "assertion roulette", naam + " (" + scanner.kaleAsserts + " kaal)");
            }
            return super.visitMethod(m, v);
        }

        private void meld(Tree t, String invariant, String wat) {
            bevindingen.add(new Bevinding(bestand(), regel(t), invariant, wat));
        }

        /** Loopt door één testmethode heen voor de overige invarianten. */
        private class BodyScanner extends TreeScanner<Void, Void> {
            private final String naam;
            // Geteld over de HELE methode; de controle staat bij de aanroeper.
            // Stond hier eerst in scan(), die bij elke recursiestap draait en de
            // teller weer op nul zette — de bewaker vuurde daardoor nooit
            // (gevonden bij de falsificatie, 2026-09-22).
            int kaleAsserts;

            BodyScanner(String naam) {
                this.naam = naam;
            }

            @Override
            public Void visitMethodInvocation(MethodInvocationTree n, Void v) {
                String naamVanAanroep = naamVan(n.getMethodSelect());
                if (naamVanAanroep.equals("sleep")) {
                    meld(n, "Thread.sleep in test", naam);
                }
                if (isAssertie(naamVanAanroep)) {
                    // Een assertie zonder boodschap: bij falen zegt hij niet waarom.
                    // Niet "bevat ergens een tekenreeks" — dan telt assertNotNull("")
                    // als voorzien van een boodschap terwijl die tekenreeks de
                    // geteste waarde is (gevonden bij de falsificatie, 2026-09-22).
                    // JUnit zet de boodschap achteraan, dus: meer argumenten dan de
                    // vorm zonder boodschap heeft.
                    if (!heeftBoodschap(naamVanAanroep, n.getArguments().size())) {
                        kaleAsserts++;
                    }
                    if (isAltijdWaar(n)) {
                        meld(n, "altijd-ware assertie", naam);
                    }
                }
                return super.visitMethodInvocation(n, v);
            }

            @Override
            public Void visitCatch(CatchTree n, Void v) {
                String type = n.getParameter().getType().toString();
                if (BREDE_EXCEPTIES.contains(type.substring(type.lastIndexOf('.') + 1))) {
                    meld(n, "brede catch in test", naam + " (" + type + ")");
                }
                return super.visitCatch(n, v);
            }

            @Override
            public Void visitIf(IfTree n, Void v) {
                // Stilzwijgend overslaan: `if (...) return;` zonder Assumptions.
                if (n.getElseStatement() == null && bevatKaleReturn(n.getThenStatement())) {
                    meld(n, "stille skip", naam);
                }
                return super.visitIf(n, v);
            }
        }
    }

    /** Zoekt een assertie of een aanroep van een asserterende helper binnen een body. */
    private static class HeeftVerificatie extends TreeScanner<Boolean, Boolean> {
        private final Set<String> asserteert;

        HeeftVerificatie(Set<String> asserteert) {
            this.asserteert = asserteert;
        }

        @Override
        public Boolean reduce(Boolean a, Boolean b) {
            return Boolean.TRUE.equals(a) || Boolean.TRUE.equals(b);
        }

        @Override
        public Boolean visitMethodInvocation(MethodInvocationTree n, Boolean v) {
            String naam = naamVan(n.getMethodSelect());
            if (isAssertie(naam) || asserteert.contains(naam)) {
                return true;
            }
            return reduce(super.visitMethodInvocation(n, v), false);
        }

        @Override
        public Boolean visitAssert(AssertTree n, Boolean v) {
            return true;
        }
    }

    private static boolean bevatKaleReturn(StatementTree s) {
        if (s instanceof ReturnTree r) {
            return r.getExpression() == null;
        }
        if (s instanceof BlockTree b) {
            return b.getStatements().size() == 1 && bevatKaleReturn(b.getStatements().get(0));
        }
        return false;
    }

    private static boolean isTestmethode(MethodTree m) {
        return m.getModifiers().getAnnotations().stream()
                .map(a -> naamVan(a.getAnnotationType()))
                .anyMatch(TEST_ANNOTATIES::contains);
    }

    private static boolean isAssertie(String naam) {
        return naam.startsWith("assert") || naam.equals("fail") || naam.startsWith("verify");
    }

    /** Het aantal argumenten van de JUnit-assertie ZONDER boodschap; de boodschap komt erachter. */
    private static final Map<String, Integer> KALE_ARITEIT = Map.ofEntries(
            Map.entry("assertTrue", 1), Map.entry("assertFalse", 1),
            Map.entry("assertNull", 1), Map.entry("assertNotNull", 1),
            Map.entry("assertEquals", 2), Map.entry("assertNotEquals", 2),
            Map.entry("assertSame", 2), Map.entry("assertNotSame", 2),
            Map.entry("assertArrayEquals", 2), Map.entry("assertIterableEquals", 2),
            Map.entry("assertLinesMatch", 2), Map.entry("assertThrows", 2),
            Map.entry("assertDoesNotThrow", 1), Map.entry("assertInstanceOf", 2),
            Map.entry("fail", 0));

    private static boolean heeftBoodschap(String naam, int aantalArgumenten) {
        Integer kaal = KALE_ARITEIT.get(naam);
        // Onbekende assertie (een eigen helper): niet gokken, dus niet als kaal tellen.
        return kaal == null || aantalArgumenten > kaal;
    }

    /** assertTrue(true), assertEquals(x, x), assertNotNull("literal"). */
    private static boolean isAltijdWaar(MethodInvocationTree n) {
        List<? extends ExpressionTree> a = n.getArguments();
        String naam = naamVan(n.getMethodSelect());
        if (a.isEmpty()) {
            return false;
        }
        if (naam.equals("assertTrue") && a.get(0).toString().equals("true")) {
            return true;
        }
        if (naam.equals("assertFalse") && a.get(0).toString().equals("false")) {
            return true;
        }
        return (naam.equals("assertEquals") || naam.equals("assertSame"))
                && a.size() >= 2 && a.get(0).toString().equals(a.get(1).toString());
    }

    private static String naamVan(Tree select) {
        String s = select.toString();
        int haak = s.indexOf('<');
        if (haak >= 0) {
            s = s.substring(0, haak);
        }
        int punt = s.lastIndexOf('.');
        return punt < 0 ? s : s.substring(punt + 1);
    }

    private boolean rapporteer(boolean streng) {
        System.out.printf("Vorm-lens (testcode): %d testklassen, %d testmethoden, %d bevinding(en)%n",
                testklassen, testmethoden, bevindingen.size());
        Map<String, List<Bevinding>> perInvariant = bevindingen.stream()
                .collect(Collectors.groupingBy(Bevinding::invariant, TreeMap::new, Collectors.toList()));
        for (var e : perInvariant.entrySet()) {
            System.out.printf("%n  %s: %d%n", e.getKey(), e.getValue().size());
            e.getValue().stream().sorted(Comparator.comparing(Bevinding::bestand).thenComparing(Bevinding::regel))
                    .forEach(b -> System.out.printf("    %s:%d  %s%n", b.bestand(), b.regel(), b.wat()));
        }
        if (bevindingen.isEmpty()) {
            System.out.println("  (alle getoetste invarianten gerespecteerd)");
        }
        System.out.printf("%nGetoetst: verificatie aanwezig, lege body, altijd-ware assertie, stille skip,%n"
                + "brede catch, assertion roulette (>%d kale asserts), Thread.sleep, klasse-javadoc.%n"
                + "Niet getoetst: mock-tautologie, magic numbers, runtime source-inspectie.%n", ASSERTION_ROULETTE);
        return !bevindingen.isEmpty();
    }
}
