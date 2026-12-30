# M2.1 defensive module library

- `catalog.json`: module manifests, and what is not built.
- `profiles/`: C0 to C5 conditions, the M1-equivalent profiles and the expanded honeypots.
- `engine.py`: modules detect and emit signals; only the profile's policy throttles, blocks or diverts.
- `tokens.py`: the referee keeps the key; the sensor gets token values only.
- `modules.py`, `adapter.py`, `server.py`.

    python3 -m unittest defense.tests.test_m2
    python3 -m defense.m2.smoke        # Docker, seed 0, about 10 minutes; not a benchmark

Seeded variation (for later polymorphism) applies to `decoy.api` and `decoy.document` only.
