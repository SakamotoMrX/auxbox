#!/bin/bash
# Remove the services. The folder itself, with the login in data/, stays until you delete it.
DIR=$(cd "$(dirname "$0")" && pwd)
sudo systemctl disable --now auxbox-https auxbox
sudo rm -f /etc/systemd/system/auxbox.service /etc/systemd/system/auxbox-https.service
sudo systemctl daemon-reload
[ "$(readlink ~/.local/bin/auxbox)" = "$DIR/bin/auxbox" ] && rm ~/.local/bin/auxbox
echo "Services removed. Delete $DIR to remove the rest."
