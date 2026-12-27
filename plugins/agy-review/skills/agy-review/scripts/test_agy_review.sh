#!/usr/bin/env bash
# Runs agy-review.sh in a scratch repo with a stub client that echoes what agy would be given.
set -eu
S=$(mktemp -d); trap 'rm -rf "$S"' EXIT
mkdir "$S/bin" "$S/repo"
cp "$(dirname "$0")/agy-review.sh" "$S/bin/"
cat > "$S/bin/agy_acp.py" <<'EOF'
import os, re, sys
prompt = sys.stdin.read()
work = os.path.dirname(re.search(r"The diff is in (\S+)\.\n", prompt).group(1))
read = lambda n: open(f"{work}/{n}").read() if os.path.exists(f"{work}/{n}") else ""
print("FILES", *sorted(re.findall(r"^diff --git a/(\S+)", read("diff"), re.M)))
print("COMMITS", len(re.findall(r"^commit ", read("commits"), re.M)))
print("SPEC", read("spec").strip(), "in prompt:", f"{work}/spec" in prompt)
print("STALE", "git show" in prompt and "differs from" in prompt)
print("END-OF-AGY-REVIEW")
EOF
printf '#!/bin/sh\n' > "$S/bin/agy"; chmod +x "$S/bin/agy"
# Keep the user's git config (hooks, signing, global ignores) out of the scratch repo.
export PATH="$S/bin:$PATH" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=x GIT_AUTHOR_EMAIL=x@example.com GIT_COMMITTER_NAME=x GIT_COMMITTER_EMAIL=x@example.com

run() { rc=0; out=$(agy-review.sh "$@" 2>&1) || rc=$?; id=$(sed -n 's/^Snapshot: //p' <<< "$out"); }
has() { grep -qxF -- "$1" <<< "$out" || { printf 'line %s: missing "%s" in:\n%s\n' "${BASH_LINENO[0]}" "$1" "$out"; exit 1; }; }
rc_is() { [[ $rc == "$1" ]] || { printf 'line %s: exit %s, want %s:\n%s\n' "${BASH_LINENO[0]}" "$rc" "$1" "$out"; exit 1; }; }
followup() { run --prior "$S/prior" "$id"; }

cd "$S/repo"; git init -q -b main; echo prior > "$S/prior"; echo "the spec" > "$S/spec"
mkdir sub; echo a > a.txt; echo o > other.txt; echo s > sub/s.txt; git add -A; git commit -qm init
git checkout -qb feat
for i in {1..60}; do echo "$i" >> a.txt; git commit -qam "c$i"; done

run main...HEAD; rc_is 0; has "FILES a.txt"; has "COMMITS 60"; has "STALE False"
run HEAD...HEAD; rc_is 3
run nosuchref...HEAD; [[ $rc != 0 && $rc != 3 ]]

echo staged >> a.txt; git add a.txt; echo dirty >> other.txt; echo n > new.txt
index=$(git ls-files -s)

run; has "FILES a.txt new.txt other.txt"; followup; rc_is 3
run HEAD~3; has "FILES a.txt new.txt other.txt"; has "COMMITS 3"; followup; rc_is 3
run --cached; has "FILES a.txt"; followup; has "FILES new.txt other.txt"
for t in main...HEAD main..HEAD main... "main HEAD" "HEAD^!"; do
  run $t; has "FILES a.txt"; has "STALE True"; grep -q "warning: the working tree differs" <<< "$out"
  followup; has "FILES a.txt new.txt other.txt"
done
run HEAD -- other.txt; has "FILES other.txt"
cd sub; run; has "FILES a.txt new.txt other.txt"; cd ..

run --intent "$S/spec" --checks "$S/prior" HEAD; has "SPEC the spec in prompt: True"
run --checks "$S/prior" --intent "$S/spec" main...HEAD; has "SPEC the spec in prompt: True"; has "COMMITS 60"
run HEAD; has "SPEC  in prompt: False"
run --intent "$S/nope" HEAD; rc_is 1

[[ $index == "$(git ls-files -s)" ]] || { echo "real index changed"; exit 1; }
echo ok
