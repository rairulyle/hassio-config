#!/bin/sh
set -eu

tag="${1:-}"
case "$tag" in
  '' | *[!A-Za-z0-9._-]*) echo "Invalid Origami tag: '$tag'" >&2; exit 1 ;;
esac

modules=/config/bubble_card/modules
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

curl -fsSL "https://api.github.com/repos/hazymorning/origami/contents/bubble_card/modules?ref=$tag" \
  | grep -o '"download_url": *"[^"]*/origami_[a-z_]*\.yaml"' \
  | sed 's/.*"\(https:[^"]*\)"/\1/' > "$tmp/urls"
[ -s "$tmp/urls" ] || { echo "No Origami modules found for $tag" >&2; exit 1; }

while read -r url; do
  curl -fsSL "$url" -o "$tmp/$(basename "$url")"
done < "$tmp/urls"

cp "$tmp"/origami_*.yaml "$modules"/
echo "Origami $tag modules: $(cd "$tmp" && ls origami_*.yaml | tr '\n' ' ')"
