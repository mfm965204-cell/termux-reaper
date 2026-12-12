#!/data/data/com.termux/files/usr/bin/bash
# Run inside the termux-reaper repo after unzipping these files over it.
set -euo pipefail

[ -d packages ] || { echo "Repo folder me chalao (packages/ nahi mila)."; exit 1; }
git config --global --add safe.directory "$(pwd)" 2>/dev/null || true

for d in packages/*/DEBIAN; do
  chmod 755 "$d" 2>/dev/null || true
  chmod 644 "$d"/control 2>/dev/null || true
  chmod 775 "$d"/preinst "$d"/postinst "$d"/postrm 2>/dev/null || true
done

FILES=$(ls packages/*/DEBIAN/preinst packages/*/DEBIAN/postinst packages/*/DEBIAN/postrm 2>/dev/null || true)
if [ -n "$FILES" ]; then
  git update-index --chmod=+x $FILES
fi

python3 scripts/gen-packages-json.py 2>/dev/null || echo "(python nahi mila, packages.json zip se hi le liya)"

git add -A
git commit -m "Add 20 packages incl. error-dex2c" || echo "nothing new to commit"
git push
echo ""
echo "Pushed. Workflow: https://github.com/mfm965204-cell/termux-reaper/actions"
