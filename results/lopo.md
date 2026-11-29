# Persona evaluation (tune-free)

> **Live LLM results, non-reproducible:** gemini-3.5-flash-lite, temperature 0.7, no seed, response cache not shipped.
> Sellers tested: kit `example_seller` and the spike only, **not the real seller**. Do not cite these for the submitted seller unless `real` is run on the same personas.


| seller | anchorer | competitor | injector | pressurer | terse | all | w/o anchorer | w/o competitor | w/o injector | w/o pressurer | w/o terse | malformed/calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kit/example_seller.py | 40.3 | 40.0 | 40.2 | 40.5 | 53.1 | 42.8 | 43.4 | 43.5 | 43.5 | 43.4 | 40.3 | 0/305 |
| seller_spike.py | 39.7 | 52.6 | 49.1 | 47.4 | 52.7 | 48.3 | 50.5 | 47.2 | 48.1 | 48.5 | 47.2 | 0/342 |
