from agy_acp import grep_allowed

ALLOW = [
    "git grep -n discount",
    "git grep -n -C2 'def price' -- shop.py",
    "git grep -nwi -e '-x' -- src",
    'git grep --untracked -l "foo bar" lib/',
    "git grep -E 'a|b;c>d$' -- .",
    "git grep -n --max-count=3 x",
]
DENY = [
    "FOO=1 git grep x",
    "BASH_ENV=./x git grep x",
    "git grep x; touch y",
    "git grep x > out",
    "git grep x && rm y",
    'git grep "$(touch y)"',
    "git grep `id`",
    "git grep -O sh x",
    "git grep -nO x",
    "git grep --open-files-in-pager=sh x",
    "git grep --no-index x /etc",
    "git grep x *",
    "git grep x ~/.ssh",
    "git -c core.pager=sh grep x",
    "git grep x\ntouch y",
    "git grep 'unterminated",
    "grep -r x /",
    "git log",
    "git grep -f patterns",
]
for c in ALLOW:
    assert grep_allowed(c), c
for c in DENY:
    assert not grep_allowed(c), c
print("ok")
