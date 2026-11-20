// Regression test for the same checkToken fix as multiline-string-assert.nl:
// a VALID string that continues on the next line must simply answer the
// query, also with java -ea. (Was: StringIndexOutOfBoundsException, because
// the token text was looked up within its first line only.)
import nelumbo.strings

String a

a = "eerste regel
tweede regel" ? [(a="eerste regel
tweede regel")][..]

/* Een blokcommentaar over meerdere regels hoort bij de IN_LINE_COMMENT-
   uitsluiting in checkToken (PIT liet zien dat die tak zonder zo'n geval
   ongetest was). Ook daarna moet een gewone query gewoon antwoorden. */
a = "x" ? [(a="x")][..]
