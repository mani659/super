Basis: times UTC. Replay of the bot's OWN signal code (core/supertrend_bot.py, sha256 b0519e1d...== deployed snapshot) on
historically reconstructed M30 bars (forming bar from M1). READ-ONLY, no SuperTrendBot instantiated. Times UTC.

# Step 2 - fidelity gate

- Variant A (faithful caching): reproduced **547/632 = 86.6%**
- Variant B (simple): reproduced **543/632 = 85.9%**

**Chosen variant: A** (higher reproduction). Best = 86.6% >= 85% threshold -> NOT labelled UNRELIABLE.

## Reproduction by symbol (variant A)

| symbol | reproduced | n | % |
|---|---|---|---|
| AUDNZDm | 71 | 84 | 84.5% |
| BTCUSDm | 57 | 61 | 93.4% |
| ETHUSDm | 80 | 86 | 93.0% |
| EURGBPm | 58 | 66 | 87.9% |
| EURUSDm | 35 | 38 | 92.1% |
| GBPUSDm | 29 | 31 | 93.5% |
| USDJPYm | 49 | 56 | 87.5% |
| USOILm | 59 | 70 | 84.3% |
| USTECm | 16 | 29 | 55.2% |
| XAGUSDm | 48 | 55 | 87.3% |
| XAUUSDm | 45 | 56 | 80.4% |

## Reproduction by era (variant A)

| era | reproduced | n | % |
|---|---|---|---|
| pre_Sep23 | 377 | 442 | 85.3% |
| Sep23_Oct3 | 74 | 83 | 89.2% |
| Oct4plus | 96 | 107 | 89.7% |

## Non-reproduced tickets (variant A) with failing stage

All 85 failures are CONTINUATION not firing (breakout high not exceeded at the entry minute) or volume gate;
the engine NEVER returned the WRONG direction (0 opposite-direction cases).

| ticket | symbol | side | era | stage | etype |
|---|---|---|---|---|---|
| 2172603335 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2175544513 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2177168072 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2184557359 | EURGBPm | BUY | pre_Sep23 | continuation | NONE |
| 2184650778 | EURGBPm | BUY | pre_Sep23 | continuation | NONE |
| 2185512844 | USOILm | BUY | pre_Sep23 | continuation | NONE |
| 2194347337 | EURGBPm | BUY | pre_Sep23 | continuation | NONE |
| 2197400712 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2201555984 | USDJPYm | BUY | pre_Sep23 | continuation | NONE |
| 2203188123 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2207037189 | BTCUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2208093499 | XAUUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2221446782 | BTCUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2221446910 | ETHUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2225299695 | USDJPYm | BUY | pre_Sep23 | continuation | NONE |
| 2227397393 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2231120067 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2231516604 | ETHUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2238840198 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2245573126 | EURGBPm | BUY | pre_Sep23 | continuation | NONE |
| 2248329345 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2248427323 | USOILm | BUY | pre_Sep23 | continuation | NONE |
| 2248794274 | ETHUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2249190818 | USDJPYm | SELL | pre_Sep23 | continuation | NONE |
| 2253585817 | USOILm | SELL | pre_Sep23 | continuation | NONE |
| 2255713985 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2255718733 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2256794642 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2257662328 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2263972870 | BTCUSDm | SELL | pre_Sep23 | continuation | NONE |
| 2274329933 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2276014023 | USDJPYm | BUY | pre_Sep23 | continuation | NONE |
| 2294786953 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2298990647 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2300843841 | BTCUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2308788681 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2317073628 | USOILm | SELL | pre_Sep23 | continuation | NONE |
| 2321969166 | XAGUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2322342604 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2327062953 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2327190372 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2327249606 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2327296568 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2327350812 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2327402452 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2332296567 | XAUUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2332716870 | EURUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2334389961 | GBPUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2340160118 | USOILm | SELL | pre_Sep23 | continuation | NONE |
| 2350888308 | EURGBPm | SELL | pre_Sep23 | continuation | NONE |
| 2353678259 | XAUUSDm | BUY | pre_Sep23 | flip | FLIP |
| 2353994130 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2360427935 | AUDNZDm | BUY | pre_Sep23 | continuation | NONE |
| 2366421798 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2370833453 | USOILm | BUY | pre_Sep23 | continuation | NONE |
| 2371432652 | USDJPYm | BUY | pre_Sep23 | continuation | NONE |
| 2373925614 | XAUUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2374966217 | USOILm | BUY | pre_Sep23 | continuation | NONE |
| 2378820280 | USTECm | BUY | pre_Sep23 | continuation | NONE |
| 2393265019 | ETHUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2396135559 | USDJPYm | BUY | pre_Sep23 | continuation | NONE |
| 2396637258 | XAUUSDm | SELL | pre_Sep23 | continuation | NONE |
| 2396643768 | XAUUSDm | SELL | pre_Sep23 | continuation | NONE |
| 2402358267 | ETHUSDm | BUY | pre_Sep23 | continuation | NONE |
| 2416561338 | USOILm | BUY | pre_Sep23 | continuation | NONE |
| 2424677835 | USDJPYm | BUY | Sep23_Oct3 | continuation | NONE |
| 2427594685 | USOILm | BUY | Sep23_Oct3 | continuation | NONE |
| 2427944801 | EURGBPm | BUY | Sep23_Oct3 | continuation | NONE |
| 2433061383 | EURGBPm | BUY | Sep23_Oct3 | continuation | NONE |
| 2433248775 | EURGBPm | BUY | Sep23_Oct3 | continuation | NONE |
| 2453046254 | AUDNZDm | BUY | Sep23_Oct3 | continuation | NONE |
| 2476064141 | USOILm | BUY | Sep23_Oct3 | continuation | NONE |
| 2490563580 | XAUUSDm | SELL | Sep23_Oct3 | continuation | NONE |
| 2494650034 | GBPUSDm | BUY | Sep23_Oct3 | continuation | NONE |
| 2500650754 | AUDNZDm | BUY | Oct4plus | continuation | NONE |
| 2510454995 | AUDNZDm | BUY | Oct4plus | continuation | NONE |
| 2523846134 | USOILm | BUY | Oct4plus | continuation | NONE |
| 2532785412 | EURUSDm | BUY | Oct4plus | continuation | NONE |
| 2533070446 | XAUUSDm | BUY | Oct4plus | continuation | NONE |
| 2540982561 | XAGUSDm | BUY | Oct4plus | continuation | NONE |
| 2548207119 | ETHUSDm | BUY | Oct4plus | continuation | NONE |
| 2557962621 | EURUSDm | BUY | Oct4plus | continuation | NONE |
| 2575523034 | XAUUSDm | SELL | Oct4plus | continuation | NONE |
| 2580417752 | XAUUSDm | BUY | Oct4plus | continuation | NONE |
| 2581341368 | XAUUSDm | BUY | Oct4plus | continuation | NONE |

Signal-branch counts among the 547 reproduced trades (variant A): FLIP=26, CONTINUATION=510, BOTH=11.
