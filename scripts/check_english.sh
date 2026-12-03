#!/bin/sh
# Versioned text is English only and names no third-party service as the origin of the calculations.
# Prints every offending line and fails when there is one. Stored requests and snapshots (data, not prose) are skipped.
# The names to keep out live in an untracked file, one extended regex per line, so this script does not spell them.
cd "$(git rev-parse --show-toplevel)"
terms=data/providers/private/forbidden_terms.txt
[ -f "$terms" ] || terms=/dev/null
files=$(git ls-files --cached --others --exclude-standard | grep -v -e '^tools/tests/requests/' -e '^tools/tests/snapshots/' -e '^uv.lock$' -e '^scripts/check_english.sh$')
hits=$(echo "$files" | xargs grep -n -I -i -E \
    -e '[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔÀ]' \
    -e '\b(não|nao|para o|para a|então|carteira|retorno|pregão|aporte|retirada|também|está|são|uma|pelo|pela|quando|sem|mesmo|cada|onde|ainda)\b' \
    -e 'golden' -f "$terms" 2>/dev/null | grep -v -e 'golden-section' -e 'golden ratio')
[ -z "$hits" ] && exit 0
echo "$hits"
exit 1
