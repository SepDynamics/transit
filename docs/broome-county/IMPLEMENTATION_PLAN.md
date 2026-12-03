# Broome County implementation order

Captured 2026-12-03 from `scripts/transit/task.md` revision 2.

```text
M0 Truth and hygiene              O01
M1 Adapter + first real feed     O02
M2 Corpus + validation           O03 -> O04
M3 Network understanding        O06 -> O05 -> O07
M4 Package pipeline              O08a -> O08b
M5 Runtime adaptation            O09 -> O10 -> O11
M6 Demonstration surface         O12 -> O13 -> O14
M7 Production                    O17 -> O18 -> O19 -> O20 -> O21 -> O22 -> O23 -> O15 -> O24
M8 Customer readiness             O25
Parallel                         TA realtime authorization; TB county outreach and permissions
```

The package schema precedes topology and baseline output contracts. Historical
comparison follows topology compilation. Realtime authorization and county
permissions are parallel tracks and never justify presenting missing telemetry
as healthy service.
