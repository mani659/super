"""probe terminal (READ-ONLY). initialize with explicit path, never kills terminal."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import MetaTrader5 as mt5
PATH = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
ok = mt5.initialize(path=PATH)
print("initialize:", ok)
if not ok:
    print("last_error:", mt5.last_error()); sys.exit(1)
ai = mt5.account_info()
ti = mt5.terminal_info()
print("login:", ai.login, "server:", ai.server, "balance:", ai.balance, "equity:", ai.equity)
print("terminal connected:", ti.connected, "build:", ti.build)
print("trade_allowed:", ti.trade_allowed)
# read-only rate pull test
r = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_M1, 0, 5)
print("M1 XAUUSDm rows:", 0 if r is None else len(r))
r2 = mt5.copy_rates_from_pos("XAUUSDm", mt5.TIMEFRAME_H1, 0, 5)
print("H1 XAUUSDm rows:", 0 if r2 is None else len(r2))
si = mt5.symbol_info("XAUUSDm")
print("XAUUSDm point:", si.point, "digits:", si.digits, "trade_tick_value:", si.trade_tick_value, "contract:", si.trade_contract_size)
mt5.shutdown()
print("done")
