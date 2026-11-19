import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.modelingvalue.nelumbo.KnowledgeBase;
import org.modelingvalue.nelumbo.syntax.Parser;
import org.modelingvalue.nelumbo.syntax.Tokenizer;

/**
 * Fuzz-doel voor de parser (de tokenizer had er al een: TokenizerDoel).
 * <p>
 * Contract: willekeurige invoer mag alleen nette parsefouten opleveren
 * (die verzamelt {@code parseNonThrowing} zelf), nooit een onafgevangen
 * RuntimeException. Elke NPE, ClassCastException of assertie die er toch
 * uit komt, is een vondst — Jazzer vangt die zelf af.
 * <p>
 * Elke invoer krijgt een eigen kind-KnowledgeBase op de gedeelde stdlib-basis,
 * zodat declaraties van de ene invoer de volgende niet beïnvloeden (dezelfde
 * opzet als NelumboEvaluator). Evaluatie doet dit doel bewust niet: alleen
 * het parsen staat hier op de proef.
 * <p>
 * <b>Een vondst is pas een bevinding na herhaling.</b> Speel de bewaarde invoer
 * los na, mét dezelfde vlaggen ({@code -ea}).
 */
public class ParserDoel {

    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        String invoer = data.consumeRemainingAsString();
        new KnowledgeBase(KnowledgeBase.BASE).invoke(() -> {
            new Parser(new Tokenizer(invoer, "fuzz.nl").tokenize()).parseNonThrowing();
        });
    }
}
