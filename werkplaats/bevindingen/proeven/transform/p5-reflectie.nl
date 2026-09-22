// PROEF 5 - kan een REGEL een bestaande term uit elkaar halen?
// Dat is wat een mutatie-lens nodig heeft: zie dat `3>2` een >-toepassing is.
import nelumbo.integers

Integer a, b
Boolean p

p=(3>2) & p=(a>b) ? [(a=3,b=2)][..]
