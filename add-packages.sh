#!/data/data/com.termux/files/usr/bin/bash
# Run inside the termux-reaper repo after unzipping these files over it.
set -euo pipefail

[ -d packages ] || { echo "Repo folder me chalao (packages/ nahi mila)."; exit 1; }
git config --global --add safe.directory "$(pwd)" 2>/dev/null || true
shopt -s nullglob

git add -A

SCRIPTS=(packages/*/DEBIAN/preinst packages/*/DEBIAN/postinst packages/*/DEBIAN/prerm packages/*/DEBIAN/postrm
         packages/*/data/data/com.termux/files/usr/bin/*)
if [ ${#SCRIPTS[@]} -gt 0 ]; then
  git update-index --chmod=+x "${SCRIPTS[@]}"
fi
git add -A

if command -v python3 >/dev/null 2>&1 && [ -f scripts/gen-packages-json.py ]; then
  python3 scripts/gen-packages-json.py
  git add -A
fi

git commit -m "Add AI, exploitation, OSINT and development packages" || echo "nothing new to commit"
git push

echo ""
echo "Pushed. Build: https://github.com/mfm965204-cell/termux-reaper/actions"
