// expect-error-per-query
// A functor alternative that is only a type hole has no complete parse route.
// Correct: report the invalid declaration, not a later NullPointerException.
import nelumbo.integers

Cell :: Object
Cell ::= blank, <Integer>
