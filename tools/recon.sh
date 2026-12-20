export DEBIAN_FRONTEND=noninteractive; O=/w/out
apt-get update -qq; apt-get install -y -qq ca-certificates curl jq file binutils >/dev/null
sed -i 's/^Components:.*/Components: main contrib non-free non-free-firmware/' /etc/apt/sources.list.d/debian.sources 2>/dev/null
echo 'deb [trusted=yes] http://archive.raspberrypi.com/debian/ trixie main' > /etc/apt/sources.list.d/raspi.list
apt-get update -qq
echo "== packages"; for p in ioquake3 quake3 openarena openarena-data game-data-packager prismlauncher luanti minetest assaultcube redeclipse xash3d openjdk-25-jre openjdk-21-jre minecraft-pi; do apt-cache show $p 2>/dev/null | awk -v p=$p '/^Version|^Size|^Installed-Size|^Architecture/{printf "%s ",$0} END{print p}' | head -3; done
apt-get install -s openarena 2>/dev/null | tail -3; apt-get install --print-uris -y openarena 2>/dev/null | awk '/^'"'"'/{s+=$3} END{print "openarena download bytes",s}'
echo "== releases"; for r in PrismLauncher/PrismLauncher FWGS/xash3d-fwgs Velaron/cs16-client ioquake/ioq3; do echo "-- $r"; curl -sL https://api.github.com/repos/$r/releases?per_page=3 | jq -r '.[]|"\(.tag_name) \(.published_at) pre=\(.prerelease)",(.assets[]|"   \(.name) \(.size)")' | grep -i "^[^ ]\|arm64\|aarch64\|linux"; done
echo "== cs16 readme"; curl -sL https://raw.githubusercontent.com/Velaron/cs16-client/main/README.md | head -120
echo "== minecraft"; curl -sL https://piston-meta.mojang.com/mc/game/version_manifest_v2.json | jq -r '.latest, (.versions[]|select(.type=="release")|.id)' | head -14
