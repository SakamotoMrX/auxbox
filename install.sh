#!/bin/bash
# Install the web interface into this folder. Safe to run again: the login and the certificate are kept.
# Options: WORK=/path/to/projects  CLAUDE=/path/to/claude  NO_SERVICE=1 (skip systemd)
set -euo pipefail
NODE=v22.24.0
DIR=$(cd "$(dirname "$0")" && pwd); cd "$DIR"
die() { echo "install: $*" >&2; exit 1; }
[ "$(id -u)" != 0 ] || die "run this as your normal user, not as root"
for c in curl tar xz python3 openssl jq sha256sum; do command -v $c >/dev/null || die "$c is missing (Debian/Ubuntu: sudo apt install curl xz-utils python3 openssl jq)"; done
case $(uname -m) in aarch64) A=arm64 ;; x86_64) A=x64 ;; *) die "only 64-bit ARM and x86 Linux are supported" ;; esac
CLAUDE=${CLAUDE:-$(command -v claude || echo claude)}
found=; for c in "$CLAUDE" codex opencode cursor-agent; do command -v "$c" >/dev/null && found+=" $(basename "$c")"; done
[ -n "$found" ] || die "no AI agent found. Install Claude Code, OpenCode, Codex or Cursor CLI first (see README)"
echo "Agents found:$found"
WORK=${WORK:-$HOME/projects}; mkdir -p "$WORK" data tls tmp; chmod 700 data tls; WORK=$(cd "$WORK" && pwd)

if [ "$(node/bin/node -v 2>/dev/null || true)" != $NODE ]; then
    echo "1/5 Node $NODE"
    f=node-$NODE-linux-$A.tar.xz
    curl -fL --retry 3 -o "tmp/$f" "https://nodejs.org/dist/$NODE/$f"
    curl -fsL --retry 3 "https://nodejs.org/dist/$NODE/SHASUMS256.txt" | grep " $f\$" | (cd tmp && sha256sum -c -)
    rm -rf "$DIR/node"; mkdir node; tar -xJf "tmp/$f" -C node --strip-components=1; rm "tmp/$f"
fi
export PATH="$DIR/node/bin:$PATH"

echo "2/5 Web interface (about 10 minutes on a TV box)"
# Optional packages hold a second copy of Claude and desktop tools. Only ripgrep is needed from them.
(cd ui && npm ci --omit=optional --no-audit --no-fund && npm install --no-save --omit=optional --no-audit --no-fund "@vscode/ripgrep-linux-$A@1.18.0")

# The Auxbox screens are built on GitHub (see .github/workflows/ui.yml), because that build needs more memory than a TV box has.
ui=ui-$(sha256sum ui/auxbox.patch | cut -c1-12)
for f in dist.tar.gz dist.tar.gz.sha256; do curl -fsSL --retry 3 -o "tmp/$f" "https://github.com/SakamotoMrX/auxbox/releases/download/$ui/$f" || die "the build $ui cannot be downloaded. After a fresh change on GitHub it takes a few minutes to appear"; done
(cd tmp && sha256sum -c dist.tar.gz.sha256)
app=ui/node_modules/@cloudcli-ai/cloudcli
rm -rf "$DIR/$app/dist"; tar -xzf tmp/dist.tar.gz -C "$app"; rm tmp/dist.tar.gz tmp/dist.tar.gz.sha256

echo "3/5 Theme and / menu"
rm -rf "$DIR/theme/original"  # fresh files were just installed, save those as the originals
python3 theme/apply.py
python3 patch-skills.py
! command -v "$CLAUDE" >/dev/null || CLAUDE_CLI_PATH=$CLAUDE WORKSPACES_ROOT=$WORK node refresh-commands.mjs || echo "No command list yet. It is retried each time the service starts."

if [ ! -e tls/key.pem ]; then
    echo "4/5 Certificate"
    san=DNS:$(hostname); for ip in $(hostname -I); do san+=,IP:$ip; done
    (umask 077; openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 820 -subj "/CN=Auxbox" -addext "subjectAltName=$san" -keyout tls/key.pem -out tls/cert.pem 2>/dev/null)
fi
[ -z "${NO_SERVICE:-}" ] || { echo "Done, without services."; exit; }

echo "5/5 Services (asks for your sudo password)"
for s in auxbox auxbox-https; do
    sed -e "s|@DIR@|$DIR|g" -e "s|@WORK@|$WORK|g" -e "s|@CLAUDE@|$CLAUDE|g" -e "s|@HOME@|$HOME|g" -e "s|@USER@|$(id -un)|g" systemd/$s.service.in | sudo tee /etc/systemd/system/$s.service >/dev/null
done
sudo systemctl daemon-reload
mkdir -p ~/.local/bin; ln -sf "$DIR/bin/auxbox" ~/.local/bin/auxbox
echo "Installed. Create the login and open the port with: ~/.local/bin/auxbox"
