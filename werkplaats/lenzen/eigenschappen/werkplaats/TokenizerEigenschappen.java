package werkplaats;

import net.jqwik.api.*;
import net.jqwik.api.constraints.*;
import org.modelingvalue.nelumbo.syntax.Token;
import org.modelingvalue.nelumbo.syntax.Tokenizer;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Eigenschappen van de tokenizer, getoetst op invoer die niemand bedacht heeft.
 * <p>
 * De drie vragen uit {@code meta/testing/philosophy.md} §Drie vragen per
 * functie (dotfiles), op de tokenizer toegepast:
 * <ol>
 * <li><b>Wat mag er nooit uit komen?</b> Helemaal geen uitzondering.
 * {@code tokenize()} declareert er geen en meldt een onbekend teken via het
 * tokentype {@code NOT_MATCHED} — een lexer die alles accepteert en het
 * oordeel aan de parser laat. Elke uitzondering die er toch uit komt is dus
 * per definitie een fout. (De eerste versie van dit bestand nam aan dat
 * {@code ParseException} het bedoelde gedrag was; dat bleek onjuist, de
 * methode declareert hem niet eens.)</li>
 * <li><b>Wat moet er altijd gelden?</b> De tekst van de tokens achter elkaar
 * is weer exact de invoer. Dat is een rondreis-orakel: het kent het juiste
 * antwoord niet, maar wel een gelijkheid die hoe dan ook moet gelden.</li>
 * <li><b>Wat zijn de grenzen?</b> Lege invoer, alleen witruimte, unicode,
 * losse aanhalingstekens, een niet-afgesloten commentaar.</li>
 * </ol>
 * <p>
 * Deze eigenschappen leven in de werkplaats en niet in {@code src/test}: het
 * is ons meetinstrument op andermans code.
 */
class TokenizerEigenschappen {

    /**
     * Een tokenizer-aanroep die een andere uitzondering geeft dan
     * ParseException; anders null.
     */
    private static Throwable onverwachteFout(String invoer) {
        try {
            new Tokenizer(invoer, "eigenschap.nl").tokenize();
            return null;
        } catch (Throwable t) {
            return t;
        }
    }

    @Property(tries = 2000)
    @Label("tokenize geeft op willekeurige tekst hoogstens een ParseException")
    void geenOnverwachteFoutOpWillekeurigeTekst(@ForAll @StringLength(max = 200) String invoer) {
        Throwable t = onverwachteFout(invoer);
        assertNull(t, () -> "onverwachte fout op invoer " + zichtbaar(invoer) + "\n      " + stack(t));
    }

    @Property(tries = 2000)
    @Label("idem, op tekst uit tekens die in .nl-bestanden voorkomen")
    void geenOnverwachteFoutOpNelumboTekens(
            @ForAll @StringLength(max = 120) @Chars({'a', 'b', 'x', '0', '1', '9', ' ', '\n', '\t',
                    '(', ')', '[', ']', '{', '}', '<', '>', '=', '?', ':', ',', '.', '"', '\'',
                    '/', '*', '+', '-', '#', '@', '|', '&', '!', '_', '$', '\\'}) String invoer) {
        Throwable t = onverwachteFout(invoer);
        assertNull(t, () -> "onverwachte fout op invoer " + zichtbaar(invoer) + "\n      " + stack(t));
    }

    @Property(tries = 1000)
    @Label("de tokens achter elkaar zijn weer de invoer (rondreis)")
    void rondreisOverTokens(@ForAll @StringLength(max = 200) String invoer) {
        Tokenizer.TokenizerResult resultaat;
        try {
            resultaat = new Tokenizer(invoer, "eigenschap.nl").tokenize();
        } catch (Throwable t) {
            return; // gedekt door de eigenschap hierboven
        }
        StringBuilder terug = new StringBuilder();
        for (Token token : resultaat.listAll()) {
            terug.append(token.text());
        }
        assertEquals(invoer, terug.toString(),
                () -> "rondreis verandert de invoer " + zichtbaar(invoer));
    }

    @Example
    @Label("de grenzen: leeg, witruimte, unicode, losse aanhalingstekens, open commentaar")
    void grenzen() {
        for (String grensgeval : new String[] {"", " ", "\n", "\t\r\n", "éü中",
                "\"", "\"onafgesloten", "'", "/*", "/* open", "//", "\u0000", "\\", "$"}) {
            Throwable t = onverwachteFout(grensgeval);
            assertNull(t, () -> "onverwachte fout op grensgeval " + zichtbaar(grensgeval)
                    + "\n      " + stack(t));
        }
    }

    static String stack(Throwable t) {
        StringBuilder sb = new StringBuilder(t.toString());
        for (StackTraceElement e : t.getStackTrace()) {
            sb.append("\n        at ").append(e);
            if (e.getClassName().startsWith("org.modelingvalue") && sb.length() > 200) {
                break;
            }
        }
        return sb.toString();
    }

    private static String zichtbaar(String s) {
        StringBuilder sb = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            sb.append(c < 32 || c > 126 ? String.format("\\u%04x", (int) c) : c);
        }
        return sb.append('"').toString();
    }
}
