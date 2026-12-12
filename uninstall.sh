#!/data/data/com.termux/files/usr/bin/bash

rm -f "$PREFIX/etc/apt/sources.list.d/termuxreaper.list"
rm -f "$PREFIX/etc/apt/trusted.gpg.d/termuxreaper.gpg"
apt update

echo ""
echo "Thank you for using Termux Reaper."
echo "Termux Reaper repository has been removed from your Termux environment."
