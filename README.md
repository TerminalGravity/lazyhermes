# lazyhermes

`lazyhermes` is a tiny lazyssh-style terminal UI for launching Hermes with the right gateway/profile home.

It fixes the common multi-user host trap where you `su - hermesvega` and then plain `hermes` reads `/home/hermesvega/.hermes` instead of the configured gateway/profile home such as `/srv/hermes/vega` or `/srv/gateways/terminal-gravity`.

## Install

```bash
sudo ./install.sh
```

Installs to `/usr/local/bin/lazyhermes` by default. Override with `PREFIX=/some/bin sudo ./install.sh`.

## Usage

```bash
lazyhermes                       # open TUI
lazyhermes --list                # list configured Hermes targets
lazyhermes --list --all          # include unconfigured discovered paths
lazyhermes terminal-gravity      # launch Terminal Gravity Hermes CLI
lazyhermes vega -- doctor        # pass args through to hermes
lazyhermes --install-root        # print root install commands for /root/bin
```

The selected Hermes launch sets `HERMES_HOME`, `HOME`, `USER`, `LOGNAME`, and PATH before executing `hermes`.

## Fleet update

`lazyhermes update` updates Hermes **across multiple hosts over SSH**, agentlessly — it reads a fleet inventory, SSHes to each host, discovers every Hermes install, and upgrades each one **as its correct owner**. This fixes the update-time version of the multi-user trap: e.g. on a host where the `hermes` CLI resolves to a shared, root-owned venv, running `hermes update` as a gateway user fails with `Permission denied`. `lazyhermes update` escalates to the venv owner via `sudo` instead.

It is **preview-first**: a bare `lazyhermes update` only prints a plan and changes nothing. `--apply` executes (with a confirmation prompt). Remotes do **not** need lazyhermes installed.

```bash
lazyhermes update                              # preview the whole fleet (no changes)
lazyhermes update sable                         # preview just one host
lazyhermes update sable:terminalgravity         # preview one gateway/install
lazyhermes update --apply                        # apply (interactive confirm)
lazyhermes update --apply --restart --backup --yes   # apply, restart services, snapshot first, no prompt
lazyhermes update --print-config                 # print a sample fleet.toml
lazyhermes update --verbose --apply              # print each remote command as it runs
```

Flags: `--apply` (execute), `--yes/-y` (skip confirm), `--restart` (restart affected gateway systemd services so new code goes live), `--backup` (snapshot each install first), `--skip-current` (skip installs already up to date), `--config PATH`, `--timeout SECS`, `--verbose`.

`update` is a reserved subcommand (everything before it on the CLI is the fleet updater; the launcher path is unaffected).

### Fleet config

The host inventory is a TOML file looked up in this order: `--config <path>` → `$LAZYHERMES_FLEET` → `~/.config/lazyhermes/fleet.toml` → `/etc/lazyhermes/fleet.toml`. It references SSH aliases from `~/.ssh/config` (so connection details stay in one place) and adds Hermes metadata. See [`fleet.example.toml`](fleet.example.toml), or:

```bash
lazyhermes update --print-config > ~/.config/lazyhermes/fleet.toml
```

Per-host `strategy`:
- **`system`** — `/srv` venvs + systemd gateways (e.g. sable). Upgrades each venv as its owner (`sudo -n [-u <owner>] <venv>/bin/uv pip install --upgrade hermes-agent`); `--restart` runs `systemctl restart <unit>`.
- **`user`** — user-scope editable install (e.g. luna). Upgrades via `hermes update`. With `cron_patch_check = true`, the updater detects a local `gemini-2.5-flash` cron-routing patch and **warns** (before and after) that `hermes update` drops it — it never modifies code. Use `--backup` to snapshot the editable tree first.

## Verify

```bash
python3 -m py_compile lazyhermes
./lazyhermes --help
./lazyhermes --list
./lazyhermes terminal-gravity --dry-run -- doctor
python3 tests/test_fleet.py          # fleet-update unit tests (no SSH)
./lazyhermes update --print-config   # sample fleet.toml
./lazyhermes update                  # preview the fleet (read-only; needs fleet.toml + SSH)
```
