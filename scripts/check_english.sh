#!/bin/sh
# Versioned text is English only and names no third-party service as the origin of the calculations.
# Prints every offending line and fails when there is one. Stored requests and snapshots (data, not prose) are skipped.
# The names to keep out live in an untracked file, one extended regex per line, so this script does not spell them.
cd "$(git rev-parse --show-toplevel)"
terms=data/providers/private/forbidden_terms.txt
[ -f "$terms" ] || terms=/dev/null
files=$(git ls-files --cached --others --exclude-standard | grep -v -e '^tools/tests/requests/' -e '^tools/tests/snapshots/' -e '^uv.lock$' -e '^scripts/check_english.sh$')
words='\b(não|nao|para o|para a|então|carteira|retorno|pregão|aporte|retirada|também|está|são|uma|pelo|pela|quando|sem|mesmo|cada|onde|ainda)\b'
# Summaries, dossiers, digests and BRAIN.md cite authors by name (López de Prado), so accented letters alone do not flag them; the word list does.
summaries=$(echo "$files" | grep -E '^brain/(sources/[^/]*/(summary|dossier|digest)/|BRAIN\.md$)')
hits=$( { echo "$files" | grep -v -E '^brain/(sources/[^/]*/(summary|dossier|digest)/|BRAIN\.md$)' | xargs grep -n -I -i -E \
    -e '[ãõçáéíóúâêôàÃÕÇÁÉÍÓÚÂÊÔÀ]' -e "$words" -e 'golden' -f "$terms" 2>/dev/null
  [ -n "$summaries" ] && echo "$summaries" | xargs grep -n -I -i -E -e "$words" -e 'golden' -f "$terms" 2>/dev/null
} | grep -v -i -E -e 'golden-section' -e 'golden ratio' -e 'golden rule' -e 'golden[ -]opportunities' -e 'golden([ /-]death)?[ -]cross')
[ -z "$hits" ] && exit 0
echo "$hits"
exit 1
