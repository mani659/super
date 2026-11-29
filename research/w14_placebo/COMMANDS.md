# w14-st-placebo — exact commands and hashes

All commands run from `C:\Users\ABRAR\Desktop\MT5Bot\Super` (project root). Times UTC.

## 1. Inputs inspected (read-only, before writing anything)

```
ls -la research/w13_st_probe research/w13_st_probe2 research/w13_st_probe3
python -c "load raw.pkl; print timeframes, symbols, per-symbol first/last bar"
python -c "count st_trades.csv rows / side / symbol / era"
python -c "compare research/w14_pack/st_trades_merged.csv columns to st_trades.csv"
```

Findings: `st_trades_merged.csv` is at **`research/w14_pack/`**, not
`research/w13_st_probe/`; `ReportHistory-474167713_1.html` **does not exist** (only
`ReportHistory-474167713.html`), and it was not needed. All 11 symbols have M1/M15/M30
covering the trade window.

## 2. Pre-registration

Written: `research/w14_placebo/PREREG.md` (before the script).
Script: `research/w14_placebo/w14_placebo.py`.

## 3. Fidelity gate pre-check (independent, before hashing)

```
python -c "re-implement probe2 variant (c) on all 632 with CSV risk_sl/tp"
# -> n=632 mean dR=-0.1015 unresolved=3   (published -0.10) : PASS
```

## 4. Hashes printed BEFORE the run

```
sha256sum research/w14_placebo/PREREG.md research/w14_placebo/w14_placebo.py
```

```
5392a3d356ffb6880f67a5007d89883c76aee1ac436c889123de04012868d372  research/w14_placebo/PREREG.md
c619147f8cbdeb2da589b8fd9de13d756002b6e8a6818077a91ae4c43c44cae0  research/w14_placebo/w14_placebo.py
```

Inputs hashed at the same time:

```
6ff051ddfe6b833cac609c5ce63b372f9cf9acc08923d315487814fa49cc50ad  research/w13_st_probe/st_trades.csv
9f47693bf33c6b3130c39049a3f99740911f6065eba5f171236b825da9db3023  research/w13_st_probe2/raw.pkl
60e97ae4594873c568ca3cb4fdaaa727fc94afdc0b57dcfd753dbacd7c36ec88  research/w13_st_probe3/st_engine.py
f5a99470281071390ddc6106f211c68c686b48b86cc2f9d9a32904f704bcf54a  research/w14_pack/st_trades_merged.csv
```

## 5. Code check (see compliance note — this ran before the hash print)

```
python -m py_compile research/w14_placebo/w14_placebo.py
python research/w14_placebo/w14_placebo.py --smoke      # 3 sets; output was not silenced
```

## 6. THE RUN (once, no rerun)

```
mkdir -p research/w14_placebo/raw
python research/w14_placebo/w14_placebo.py > research/w14_placebo/raw/run_stdout.txt 2>&1
```

Exit code 0, wall time **275.9 s**. Raw output: `raw/run.log` = `raw/run_stdout.txt`.

## 7. Post-run diagnostics (no re-cut; describe the pre-declared fill confound only)

```
python -c "read raw/results.json; percentile of REAL in the B and C set-mean distributions"
python -c "signed (real fill - M1 open)/SLdist over the 603 BUY rows of raw/A_real_rows.csv"
```

## 8. Output hashes

See `SHA256.txt` in this folder.
