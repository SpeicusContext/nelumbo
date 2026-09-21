import org.junit.jupiter.api.*;
import static org.junit.jupiter.api.Assertions.*;
public class ValstrikTest {                       // (1) geen klasse-javadoc
    @Test public void legeBody() {}               // (2) lege body
    @Test public void zonderVerificatie() { int x = 1 + 1; System.out.println(x); }   // (3)
    @Test public void altijdWaar() { assertTrue(true); assertEquals(3, 3); }          // (4) 2x
    @Test public void stilleSkip() { if (!beschikbaar()) return; assertNotNull(""); } // (5)
    @Test public void bredeCatch() { try { doe(); } catch (Exception e) { fail(); } } // (6)
    @Test public void slaapt() throws Exception { Thread.sleep(10); assertNotNull(""); } // (7)
    @Test public void roulette() {                // (8) 12 kale asserts
        assertNotNull(""); assertNotNull(""); assertNotNull(""); assertNotNull("");
        assertNotNull(""); assertNotNull(""); assertNotNull(""); assertNotNull("");
        assertNotNull(""); assertNotNull(""); assertNotNull(""); assertNotNull("");
    }
    /** Mag NIET gemeld worden: asserteert via een helper. */
    @Test public void viaHelper() { helper(); }
    private void helper() { assertNotNull("x"); }
    private boolean beschikbaar() { return true; }
    private void doe() throws Exception {}
}
