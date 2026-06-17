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

## Verify

```bash
python3 -m py_compile lazyhermes
./lazyhermes --help
./lazyhermes --list
./lazyhermes terminal-gravity --dry-run -- doctor
```
