// Bug: a query without an expected result consumes the next query when that
// one starts with '['. The next line is read as the query's BINDING and then
// rejected ("Unexpected token '1', expected '(',']','..'"), so the first
// query is lost. Both queries are fine on their own, in the reverse order,
// or when the first query carries an expected result (so this repro must
// keep the first query bare: that is exactly the trigger).
import nelumbo.collections

Integer i

i=1 ?
[1]=[1] ? [()][]
