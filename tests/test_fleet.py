#!/usr/bin/env python3
"""Unit tests for the fleet-update logic in lazyhermes (pure, no SSH/IO).

Run: python3 tests/test_fleet.py
"""
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
lh = SourceFileLoader("lazyhermes", str(ROOT / "lazyhermes")).load_module()

failures = []


def check(cond, msg):
    if cond:
        print("  ok  - %s" % msg)
    else:
        print("  FAIL- %s" % msg)
        failures.append(msg)


# ---- canned sable system probe output --------------------------------------
SABLE_PROBE = """BLOCK
NAME=shared
VENV=/srv/hermes/shared/hermes-agent/.venv
OWNER=root
USERSCOPE=0
SERVICE=hermes-terminalgravity-gateway.service
SERVICE_ACTIVE=active
VERSION=v0.16.0
UPTODATE=0
---
BLOCK
NAME=terminalgravity
VENV=/srv/hermes/terminalgravity/hermes-agent/.venv
OWNER=terminalgravity
USERSCOPE=0
SERVICE=hermes-terminalgravity-gateway.service
SERVICE_ACTIVE=active
VERSION=v0.17.0
UPTODATE=1
---
BLOCK
NAME=vega
VENV=/srv/hermes/vega/hermes-agent/.venv
OWNER=hermesvega
USERSCOPE=0
SERVICE=hermes-vega-gateway.service
SERVICE_ACTIVE=active
VERSION=v0.17.0
UPTODATE=1
---
BLOCK
NAME=shared
VENV=/srv/hermes/shared/hermes-agent/.venv
OWNER=root
USERSCOPE=0
VERSION=v0.16.0
UPTODATE=0
---
"""

# ---- luna user-scope probe output (patch present) --------------------------
LUNA_PROBE = """BLOCK
NAME=user
VENV=/home/admin/.hermes/hermes-agent
OWNER=admin
USERSCOPE=1
VERSION=v0.17.0
UPTODATE=1
CRONPATCH=present
---
"""

sable = lh.FleetHost(name="sable", ssh_alias="sable", strategy="system", sudo=True)
luna = lh.FleetHost(name="luna", ssh_alias="luna", strategy="user", sudo=False,
                    user_scope_paths=("~/.hermes/hermes-agent",), cron_patch_check=True)

print("parse_probe + dedupe (system):")
sys_strat = lh.strategy_for(sable)
installs = sys_strat.parse_probe(sable, SABLE_PROBE)
by_name = {i.name: i for i in installs}
check(len(installs) == 3, "dedupes the duplicate shared block -> 3 installs (got %d)" % len(installs))
check(set(by_name) == {"shared", "terminalgravity", "vega"}, "names: %s" % sorted(by_name))
check(by_name["shared"].owner == "root", "shared owner is root")
check(by_name["shared"].service == "hermes-terminalgravity-gateway.service", "dedupe kept the service-mapped shared block")
check(by_name["shared"].up_to_date is False, "shared up_to_date False")
check(by_name["terminalgravity"].up_to_date is True, "terminalgravity up_to_date True")
check(by_name["vega"].service_active is True, "vega service_active True")

print("system upgrade_cmd ownership:")
shared_cmd = sys_strat.upgrade_cmd(sable, by_name["shared"])
tg_cmd = sys_strat.upgrade_cmd(sable, by_name["terminalgravity"])
check(shared_cmd.startswith("sudo -n -H sh -lc "), "root-owned venv upgrades as root (no -u): %s" % shared_cmd[:30])
check("-u terminalgravity" in tg_cmd, "non-root venv upgrades as owner via -u")
check("pip install" in shared_cmd and "--upgrade hermes-agent" in shared_cmd, "uses uv/pip upgrade of hermes-agent")
check("--no-config" in shared_cmd and "--python" in shared_cmd, "uv targets the venv python with --no-config")
check("python -m pip install --upgrade hermes-agent" in shared_cmd, "has pip fallback")
check("/srv/hermes/shared/hermes-agent/.venv/bin/uv" in shared_cmd, "prefers the venv uv, then PATH uv")

print("system restart/backup:")
rcmd = sys_strat.restart_cmd(sable, by_name["shared"])
check(rcmd == "sudo -n systemctl restart hermes-terminalgravity-gateway.service", "restart cmd: %s" % rcmd)
bcmd = sys_strat.backup_cmd(sable, by_name["shared"])
check("cp -a" in bcmd and "lazyhermes-bak-" in bcmd and "date +" in bcmd, "backup snapshots with timestamp")

print("user-scope strategy:")
user_strat = lh.strategy_for(luna)
uinstalls = user_strat.parse_probe(luna, LUNA_PROBE)
check(len(uinstalls) == 1 and uinstalls[0].cron_patch == "present", "parses one user install + cron patch present")
check(user_strat.upgrade_cmd(luna, uinstalls[0]) == "hermes update", "user upgrade uses 'hermes update'")
check(user_strat.restart_cmd(luna, uinstalls[0]) is None, "user-scope has no service restart")
warns = user_strat.extra_warnings(luna, uinstalls[0])
check(any("DETECTED" in w for w in warns), "warns loudly when cron patch present")
absent = lh.RemoteInstall(host="luna", name="user", venv="x", cron_patch="absent")
check(any("not found" in w for w in user_strat.extra_warnings(luna, absent)), "notes when cron patch absent")

print("probe_cmd wiring:")
check("{SCAN_ROOTS}" not in sys_strat.probe_cmd(sable), "system probe substitutes scan roots")
check("CRONPATCH=present" in user_strat.probe_cmd(luna), "user probe includes cron check when enabled")
luna_nocron = lh.FleetHost(name="l2", ssh_alias="l2", strategy="user")
check("CRONPATCH" not in user_strat.probe_cmd(luna_nocron), "user probe omits cron check when disabled")

print("select_filter:")
check(lh.select_filter("sable:terminalgravity") == ("sable", "terminalgravity"), "host:gateway split")
check(lh.select_filter("luna") == ("luna", None), "host only")
check(lh.select_filter(None) == (None, None), "none")

print("build_plan skip-current:")
cfg = lh.FleetConfig(hosts=(sable,))
# monkeypatch probe_host to avoid SSH
lh.probe_host = lambda host, flags: (True, None, sys_strat.parse_probe(sable, SABLE_PROBE))
plan = lh.build_plan(cfg, (None, None), lh.UpdateFlags(skip_current=True))
entries = plan.host_plans[0].entries
skipped = [e for e in entries if e.skip_reason == "up-to-date"]
upgrading = [e for e in entries if e.will_upgrade]
check(len(skipped) == 2 and len(upgrading) == 1, "skip-current skips up-to-date (2 skip, 1 upgrade)")
check(upgrading[0].install.name == "shared", "the out-of-date shared install is the one upgrading")

print("")
if failures:
    print("FAILED: %d" % len(failures))
    sys.exit(1)
print("ALL PASS")
