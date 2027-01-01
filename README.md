# Auxbox

Plug an AI coding agent into a small Linux box and use it from a phone or PC browser on your own network. The name comes from the AUX input: one socket, any source.

The server is [CloudCLI UI](https://github.com/siteboon/claudecodeui) 1.37.15. The screens are redesigned. Auxbox adds:

- HTTPS on port 8443, so the password is not readable on shared WiFi
- systemd services that start at boot
- a private file for API keys
- a `/` menu that lists exactly the commands your own Claude Code has
- its own layout, modelled on the input panel of an amplifier: a tray of push keys at the left edge on a PC and under your thumb on a phone, a black display that shows the open session and a level meter while an agent works, and agents that you plug into a socket when you start a session

Built on a TV box with an Amlogic S905X, 1.75 GB RAM and Debian 13. This is an unofficial project, not made by CloudCLI or any AI company.

## Which models work

Auxbox does not run a model on the box. It is the screen for an agent program that talks to a model over the internet. Install at least one:

| Agent | Models | Sign in with | Tested with Auxbox |
|---|---|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) | Claude | account or API key | yes, with an account |
| [OpenCode](https://opencode.ai/docs/) | many providers | API key per provider | no |
| [Codex CLI](https://github.com/openai/codex) | OpenAI | account or API key | no |
| [Cursor CLI](https://cursor.com/cli) | those in your Cursor plan | account | no |

For "any model with an API key", use OpenCode.

## Read this first

Anyone who logs in can run commands on the box as your user. The login has no limit on password attempts.

- Use a long password.
- Do not forward port 8443 on your router. To reach the box from outside, use a VPN such as Tailscale.

## Requirements

- 64-bit ARM or x86 Linux with systemd and glibc (Debian, Ubuntu, Armbian). Only ARM has been tested.
- about 1 GB of free disk space
- one agent from the table, installed and signed in
- these packages:

```bash
sudo apt update
sudo apt install git curl xz-utils python3 openssl jq
```

Node does not need to be installed. The installer downloads its own copy into this folder and checks its checksum.

## Install

```bash
git clone https://github.com/SakamotoMrX/auxbox.git
cd auxbox
WORK=~/projects ./install.sh
~/.local/bin/auxbox
```

`WORK` is the folder with your projects. The last command asks for a new username and password, opens port 8443 and prints the addresses.

The installation took about 10 minutes on the TV box. Run the installer as your normal user, not as root. It uses `sudo` only for the services.

| Setting | Default | Meaning |
|---|---|---|
| `WORK` | `~/projects` | Folder the web interface can open |
| `CLAUDE` | the `claude` in your `PATH` | Claude Code program to run |
| `NO_SERVICE=1` | off | Install the files only, without systemd |

### Open it

Go to `https://<box address>:8443`. The browser warns about the certificate because the box made it itself. Choose to continue.

To put it on a phone's home screen, open the browser menu and choose "Add to Home screen".

### API keys

OpenCode keeps its own keys: run `opencode auth login` in a terminal on the box.

For an agent that reads its key from the environment, put the key in `data/env`:

```bash
(umask 077; nano data/env)
```

```
ANTHROPIC_API_KEY=your-key
```

Then run `sudo systemctl restart auxbox`. Git ignores this file. With `ANTHROPIC_API_KEY` set, Claude Code bills the API account instead of your subscription.

## Daily use

| Command | Result |
|---|---|
| `auxbox` | Start and print the addresses |
| `auxbox stop` | Turn it off, also after a reboot |
| `sudo journalctl -u auxbox -n 50` | Read the log |

If `auxbox` is not found, use `~/.local/bin/auxbox` or add `~/.local/bin` to your `PATH`.

A session that is open in a terminal cannot be used from the web chat at the same time. Start a new one, or close it in the terminal first.

## Update or repair

```bash
auxbox stop
git pull
WORK=~/projects ./install.sh
auxbox
```

Use the same `WORK` as before. The login, the keys and the certificate are kept.

Do not use the update button inside the web interface. It removes the Auxbox screens and the menu patch.

## Change the look

Colours, sizes and spacing are in `theme/theme.css`. After an edit, run:

```bash
python3 theme/apply.py          # apply
python3 theme/apply.py --restore  # without the theme
```

Refresh the page afterwards. A restart is not needed. The PNG icons in `theme/icons/` were rendered from `theme/logo/`, so they need a new render when the logo changes. `theme/glyphs.json` holds the solid icons by [lucide](https://lucide.dev) name: add an entry there to replace another icon.

The layout itself is in `ui/auxbox.patch`, a patch on the CloudCLI source. To change it:

```bash
git clone --depth 1 --branch v1.37.15 https://github.com/siteboon/claudecodeui.git src
git -C src apply --index ../ui/auxbox.patch
# edit src/src, then:
git -C src add -A src
git -C src diff --cached --binary HEAD -- src > ui/auxbox.patch
```

Push the new patch. The `ui` workflow checks the types, runs the tests, builds the screens and, on `main`, publishes them as a release. `install.sh` downloads the release that matches your patch and checks its checksum. In a fork, change the repository address in `install.sh` to yours.

## Problems

| Problem | Fix |
|---|---|
| Certificate does not list a new address | Delete `tls/key.pem` and `tls/cert.pem`, then run the installer again |
| Forgot the password | `auxbox stop`, move `data/auth.db*` away, then `auxbox` to create a new login. Settings of the web interface are lost, agent sessions are not |
| `/` menu misses a new Claude skill | Open the menu once, wait a minute, open it again |
| An agent is "not installed" | Its program must be in `~/.local/bin`, `~/.opencode/bin`, `/usr/local/bin` or `/usr/bin` |
| Page does not open | `systemctl status auxbox auxbox-https` |

## Remove

```bash
./uninstall.sh
```

This removes the services. Delete the folder to remove the rest, including the login and keys.

## Files

| Path | Purpose |
|---|---|
| `install.sh`, `uninstall.sh` | Set up and remove |
| `bin/auxbox` | Start, stop, create the login |
| `tls.js` | HTTPS in front of the web interface |
| `patch-skills.py`, `refresh-commands.mjs` | Make the `/` menu match Claude Code |
| `systemd/` | Service templates |
| `theme/` | Theme, logo and icons |
| `ui/` | Exact package versions, and the patch with the Auxbox screens |

`data/` (login, keys) and `tls/` (private key) are created on your box and ignored by git. Never commit them.

## Licence

AGPL-3.0-or-later, the same as CloudCLI UI, which is downloaded during installation. The Krona One font is under the SIL Open Font License, see `theme/OFL.txt`. Each agent has its own terms.
