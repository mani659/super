"""
np1/np1_daily.py  --  NP-1 Phase 0 background shadow logger.

Runs the read-only NP-1 shadow (np1/np1_shadow.py) automatically while the bot
is running: one snapshot per UTC day, no orders, no writes to any existing file
except the NP-1 outputs listed in config/new_plan_np1.json.

Designed to be launched detached (non-blocking) from start_bot.bat / run_v2_shadow.bat:

    start "NP-1 Shadow" /B "venv\\Scripts\\python.exe" np1\\np1_daily.py

Behaviour:
  * single instance (pid lock in logs/np1_daemon.pid) - extra launches exit quietly
  * runs the shadow at most once per UTC day (reads last_run_utc from np1_state.json)
  * retries every --interval seconds if today's run has not succeeded yet
  * never raises: every cycle is wrapped; failures are logged and retried
  * writes logs/np1_daemon.log and logs/np1_daemon_console.log

Manual use:
    python np1/np1_daily.py --once      # run one cycle, then exit (for testing)
    python np1/np1_daily.py             # run the daemon loop
"""
import os
import sys
import json
import time
import argparse
import subprocess
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SHADOW = os.path.join(HERE, "np1_shadow.py")
LOGS = os.path.join(ROOT, "logs")
DAEMON_LOG = os.path.join(LOGS, "np1_daemon.log")
CONSOLE_LOG = os.path.join(LOGS, "np1_daemon_console.log")
STATE_JSON = os.path.join(LOGS, "np1_state.json")
PIDFILE = os.path.join(LOGS, "np1_daemon.pid")


def log(msg):
    try:
        os.makedirs(LOGS, exist_ok=True)
        ts = dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        with open(DAEMON_LOG, "a", encoding="utf-8") as fh:
            fh.write("[%s] %s\n" % (ts, msg))
    except Exception:
        pass


def _pid_alive(pid):
    try:
        pid = int(pid)
    except Exception:
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            STILL_ACTIVE = 259
            h = k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = k.GetExitCodeProcess(h, ctypes.byref(code))
            k.CloseHandle(h)
            return bool(ok) and code.value == STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def already_ran_today():
    """True if the shadow already produced a state row dated today (UTC)."""
    try:
        with open(STATE_JSON, encoding="utf-8") as fh:
            st = json.load(fh)
        last = str(st.get("last_run_utc", ""))
        return last[:10] == dt.datetime.utcnow().strftime("%Y-%m-%d")
    except Exception:
        return False


def run_shadow():
    """Run the shadow once in a fresh process; capture its output to a log."""
    os.makedirs(LOGS, exist_ok=True)
    stamp = dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(CONSOLE_LOG, "a", encoding="utf-8") as fh:
            fh.write("\n===== shadow run %s (UTC) =====\n" % stamp)
            fh.flush()
            proc = subprocess.run(
                [sys.executable, SHADOW],
                cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, timeout=900,
            )
        log("shadow finished, exit=%s" % proc.returncode)
        return proc.returncode == 0
    except Exception as e:
        log("shadow run raised: %r" % e)
        return False


def acquire_single_instance():
    if os.path.exists(PIDFILE):
        try:
            with open(PIDFILE, encoding="utf-8") as fh:
                old = int(fh.read().strip() or "-1")
        except Exception:
            old = -1
        if old > 0 and old != os.getpid() and _pid_alive(old):
            log("another NP-1 daemon already running (pid %s); exiting." % old)
            return False
    try:
        with open(PIDFILE, "w", encoding="utf-8") as fh:
            fh.write(str(os.getpid()))
    except Exception:
        pass
    return True


def release_single_instance():
    try:
        if os.path.exists(PIDFILE):
            with open(PIDFILE, encoding="utf-8") as fh:
                if fh.read().strip() == str(os.getpid()):
                    os.remove(PIDFILE)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(description="NP-1 Phase 0 background shadow logger")
    ap.add_argument("--once", action="store_true",
                    help="run a single cycle then exit (for testing)")
    ap.add_argument("--interval", type=int, default=900,
                    help="seconds between checks in daemon mode (default 900)")
    ap.add_argument("--force", action="store_true",
                    help="run even if the shadow already ran today")
    ap.add_argument("--if-due", action="store_true",
                    help="with --once: run only if today's UTC row is missing "
                         "(used by the runner hook so the bat stays the only "
                         "thing that runs)")
    args = ap.parse_args()

    if not args.once and not acquire_single_instance():
        return
    try:
        log("daemon start (pid %s, once=%s, interval=%ss)"
            % (os.getpid(), args.once, args.interval))
        while True:
            try:
                if args.if_due:
                    due = args.force or not already_ran_today()
                elif args.once:
                    due = True   # bare --once keeps its force-run test semantics
                else:
                    due = args.force or not already_ran_today()
                if due:
                    log("running shadow cycle ...")
                    run_shadow()
                else:
                    log("shadow already ran today; skipping.")
            except Exception as e:
                log("cycle error: %r" % e)
            if args.once:
                break
            time.sleep(max(30, args.interval))
    except KeyboardInterrupt:
        log("daemon interrupted.")
    finally:
        if not args.once:
            release_single_instance()
            log("daemon stop (pid %s)" % os.getpid())


if __name__ == "__main__":
    main()
