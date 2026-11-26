#!/usr/bin/env bash
# Every page that loads a cross-origin script must allow that host in its own CSP script-src.
# (community.html loaded thursday.js from a host its CSP never named — the Thursday date never
# rendered there. This keeps that from coming back.)
#
# Covers every served page, blog/ and learning/ included, not only the root: the Fo widget
# (wajo.ai) went onto 100 pages in one bot commit on 2026-11-25, and a page regenerated from an
# old template, or a new one, with a stale CSP would block Fo silently. A page loading wajo.ai
# must also allow it in connect-src (the widget's chat traffic). A missing directive falls back
# to default-src, as the browser does; a page with no CSP meta at all is not restricted.
set -u
cd "$(dirname "$0")/.." || exit 1
fail=0
pages=0

# Value of directive $2 in CSP string $1, falling back to default-src; "*" when neither is set.
directive() {
  local v
  v=$(printf '%s;' "$1" | tr ';' '\n' | sed 's/^ *//' | grep -m1 "^$2 " | cut -d' ' -f2-)
  [ -z "$v" ] && v=$(printf '%s;' "$1" | tr ';' '\n' | sed 's/^ *//' | grep -m1 "^default-src " | cut -d' ' -f2-)
  [ -z "$v" ] && v='*'
  printf '%s' "$v"
}

# Does source list $1 allow https://$2 ? Tokens are matched exactly, not as substrings.
allows() {
  local tok
  for tok in $1; do
    case "$tok" in
      '*'|'https:'|"https://$2"|"https://$2/"*|"$2") return 0 ;;
      'https://*.'*) case "$2" in *".${tok#https://\*.}") return 0 ;; esac ;;
    esac
  done
  return 1
}

while IFS= read -r p; do
  grep -q 'Content-Security-Policy' "$p" || continue
  csp=$(grep -o '<meta[^>]*Content-Security-Policy[^>]*>' "$p" | head -1 | sed -n 's/.*content="\([^"]*\)".*/\1/p')
  if [ -z "$csp" ]; then
    echo "FAIL $p has a Content-Security-Policy this check cannot read (one-line <meta … content=\"…\"> expected)"
    fail=1; continue
  fi
  pages=$((pages + 1))
  script_src=$(directive "$csp" script-src)
  connect_src=$(directive "$csp" connect-src)
  for host in $(grep -o '<script[^>]*src="https://[^/"]*' "$p" | sed 's/.*src="https:\/\///' | sort -u); do
    allows "$script_src" "$host" || { echo "FAIL $p loads script from $host but script-src is: $script_src"; fail=1; }
    if [ "$host" = "wajo.ai" ]; then
      allows "$connect_src" "$host" || { echo "FAIL $p loads the Fo widget from wajo.ai but connect-src is: $connect_src"; fail=1; }
    fi
  done
done < <(find . \( -path ./.git -o -path ./.backups -o -path ./node_modules -o -path ./floorplan \) -prune -o -name '*.html' -print | sort)

[ $fail -eq 0 ] && echo "test-csp: ok ($pages pages with a CSP; every external script host is allowed by its page's script-src, and wajo.ai by connect-src)"
exit $fail
