#!/usr/bin/env bash
# Dynamic auth probe: every endpoint must refuse requests without a valid token.
# Usage: bash probe.sh <base-url> <endpoints-file>   (lines: "GET /path/{id}"; '#' = comment)
# Optional env: VALID_TOKEN (used only to forge alg:none / tampered variants), EXPIRED_TOKEN, OTHER_ISSUER_TOKEN (token from another issuer/realm/tenant; OTHER_REALM_TOKEN still accepted)
set -uo pipefail
base=${1:?base url}; list=${2:?endpoints file}

host=$(sed -E 's#^[a-z]+://([^/:]+).*#\1#' <<<"$base")
if [[ ! $host =~ ^(localhost|127\.|0\.0\.0\.0|host\.docker\.internal) && ${SECAUDIT_ALLOW_REMOTE:-0} != 1 ]]; then
  echo "refusing non-local target $host (set SECAUDIT_ALLOW_REMOTE=1 only with written authorization)" >&2; exit 2
fi

b64() { base64 -w0 | tr '+/' '-_' | tr -d '='; }
declare -A tok=([none]="" [garbage]="not.a.jwt")
if [[ -n ${VALID_TOKEN:-} ]]; then
  IFS=. read -r _ payload sig <<<"$VALID_TOKEN"
  tok[alg_none]="$(printf '{"alg":"none","typ":"JWT"}' | b64).$payload."
  last=${sig: -1}; [[ $last == A ]] && flip=B || flip=A
  tok[tampered_sig]="${VALID_TOKEN%?}$flip"
fi
[[ -n ${EXPIRED_TOKEN:-} ]] && tok[expired]=$EXPIRED_TOKEN
OTHER_ISSUER_TOKEN=${OTHER_ISSUER_TOKEN:-${OTHER_REALM_TOKEN:-}}
[[ -n ${OTHER_ISSUER_TOKEN:-} ]] && tok[other_issuer]=$OTHER_ISSUER_TOKEN

printf 'method\tpath\tvariant\thttp\tverdict\n'
while read -r method path; do
  [[ -z ${method:-} || $method == \#* ]] && continue
  url="$base$(sed -E 's/\{[^}]+\}/1/g' <<<"$path")"
  for v in "${!tok[@]}"; do
    args=(-s -o /dev/null -w '%{http_code}' --max-time 10 -X "$method")
    [[ -n ${tok[$v]} ]] && args+=(-H "Authorization: Bearer ${tok[$v]}")
    [[ $method != GET && $method != HEAD ]] && args+=(-H 'Content-Type: application/json' -d '{}')
    code=$(curl "${args[@]}" "$url")
    case $code in
      401|403) verdict=OK ;;
      2??) verdict=LEAK ;;
      3??) verdict=CHECK_REDIRECT ;;
      000) verdict=UNREACHABLE ;;
      *) verdict=CHECK_$code ;;
    esac
    printf '%s\t%s\t%s\t%s\t%s\n' "$method" "$path" "$v" "$code" "$verdict"
  done
done <"$list"
