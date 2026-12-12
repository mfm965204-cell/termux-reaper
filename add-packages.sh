#!/data/data/com.termux/files/usr/bin/bash
# Run inside the termux-reaper repo after unzipping the package files over it.
set -euo pipefail

[ -d packages ] || { echo "Repo folder me chalao (packages/ nahi mila)."; exit 1; }
git config --global --add safe.directory "$(pwd)" 2>/dev/null || true

shopt -s nullglob

# 1. track every file first (update-index fails on untracked paths)
git add -A

# 2. fix modes in the index — Android storage drops the exec bit
SCRIPTS=(packages/*/DEBIAN/preinst packages/*/DEBIAN/postinst packages/*/DEBIAN/prerm packages/*/DEBIAN/postrm
         packages/*/data/data/com.termux/files/usr/bin/*)
if [ ${#SCRIPTS[@]} -gt 0 ]; then
  git update-index --chmod=+x "${SCRIPTS[@]}"
fi
git add -A

# 3. refresh the JSON the website reads
if command -v python3 >/dev/null 2>&1 && [ -f scripts/gen-packages-json.py ]; then
  python3 scripts/gen-packages-json.py
  git add -A
else
  echo "(python3 nahi mila — zip wala assets/packages.json use hoga)"
fi

git commit -m "Add 20 packages incl. error-dex2c" || echo "nothing new to commit"
git push

echo ""
echo "Pushed. Build: https://github.com/mfm965204-cell/termux-reaper/actions"
