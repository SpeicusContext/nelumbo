import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.modelingvalue.nelumbo.syntax.Token;
import org.modelingvalue.nelumbo.syntax.Tokenizer;

/**
 * Fuzz-doel voor de tokenizer.
 * <p>
 * Twee contracten in één doel, zodat de fuzzer met één corpus beide bewaakt:
 * <ol>
 * <li>{@code tokenize()} declareert geen enkele uitzondering en meldt een
 * onbekend teken via het tokentype {@code NOT_MATCHED}. Elke uitzondering die
 * er toch uit komt, is dus per definitie een fout — Jazzer vangt die zelf af.</li>
 * <li>De tekst van de tokens achter elkaar is weer exact de invoer. Dat is een
 * rondreis-orakel: het kent het juiste antwoord niet, maar wel een gelijkheid
 * die hoe dan ook moet gelden.</li>
 * </ol>
 * <p>
 * Geen pakket en geen JUnit: dit doel wordt door Jazzers eigen driver geladen.
 * Waarom niet via {@code @FuzzTest} staat in de kop van
 * {@code fuzzing.init.gradle.kts}.
 * <p>
 * <b>Een vondst is pas een bevinding na herhaling.</b> Speel de bewaarde invoer
 * los na, mét dezelfde vlaggen — {@code -ea} bepaalt hier of de fout zich toont
 * (zie {@code werkplaats/GEREEDSCHAP.md}).
 */
public class TokenizerDoel {

    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        String invoer = data.consumeRemainingAsString();
        Tokenizer.TokenizerResult resultaat = new Tokenizer(invoer, "fuzz.nl").tokenize();
        StringBuilder terug = new StringBuilder();
        for (Token token : resultaat.listAll()) {
            terug.append(token.text());
        }
        if (!invoer.contentEquals(terug)) {
            throw new AssertionError("rondreis verandert de invoer");
        }
    }
}
