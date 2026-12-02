"""Run one agy turn over ACP (agy acp) and print the agent's reply.

The client answers every permission request itself, so agy may run only read-only
`git grep/show/blame/log` with allowlisted options; there is no agy rule syntax that can
express this (rules ignore `VAR=x` prefixes and Go regex has no lookahead).

Usage: agy_acp.py --cwd DIR [--add-dir DIR]... [--model M] [--effort E] [--timeout SEC] < prompt
"""

import argparse
import json
import os
import shlex
import subprocess
import sys
import threading

# Per git subcommand: options without a value; options whose value may be the next word
# (`-X v`, `-Xv`, `--opt v`, `--opt=v`), which must be ones git always parses that way;
# options whose value must be attached (`-Xv`, `--opt=v`) because git treats the next word
# as a separate argument (`--pretty --output=x` would otherwise slip --output past the
# check); and letters allowed in short clusters like `-nw`. Anything else
# starting with `-` is refused, which keeps out e.g. --output=<file> (writes), -O and
# --ext-diff (run programs), --no-index, blame --contents and -S/--ignore-revs-file (read
# arbitrary files).
GIT_SUBCOMMANDS = {
    "grep": (
        {
            "--and",
            "--or",
            "--not",
            "--untracked",
            "--cached",
            "--ignore-case",
            "--word-regexp",
            "--files-with-matches",
            "--count",
            "--fixed-strings",
            "--extended-regexp",
            "--perl-regexp",
        },
        {"-e", "-A", "-B", "-C", "--max-count", "--max-depth"},
        set(),
        set("niwlLcvhEFPI"),
    ),
    "show": (
        {
            "-p",
            "--patch",
            "-s",
            "--no-patch",
            "-w",
            "--stat",
            "--name-only",
            "--name-status",
            "--oneline",
            "--word-diff",
            "--no-color",
            "--pretty",
        },
        set(),
        {"--format", "--pretty", "-U", "--unified"},
        set(),
    ),
    "blame": (
        {
            "-w",
            "-M",
            "-C",
            "-e",
            "-s",
            "-l",
            "-t",
            "-f",
            "-n",
            "-c",
            "--root",
            "--porcelain",
            "--line-porcelain",
            "--show-email",
        },
        {"-L"},
        {"--date"},
        set(),
    ),
    "log": (
        {
            "-p",
            "--patch",
            "-w",
            "--follow",
            "--stat",
            "--oneline",
            "--no-merges",
            "--name-only",
            "--name-status",
            "--reverse",
            "--all",
            "--first-parent",
            "--no-color",
            "--decorate",
            "--pretty",
        },
        {
            "-n",
            "--max-count",
            "--skip",
            "-S",
            "-G",
            "-L",
            "--since",
            "--until",
            "--author",
            "--grep",
        },
        {"--format", "--pretty", "--date", "-U", "--unified"},
        set(),
    ),
}


def shell_words(cmd):
    """Split cmd like bash would, or None if bash would do anything beyond splitting words.

    Unquoted globs are refused too: a repo file named `-Ocmd` would expand into an option.
    """
    quote = None
    prev = ""
    for c in cmd:
        if quote is None and c == "~" and prev.isalnum():
            pass  # HEAD~1: bash expands ~ only at word start or after = and :
        elif quote == "'":
            quote = None if c == "'" else quote
        elif quote == '"':
            if c in "$`\\":
                return None
            quote = None if c == '"' else quote
        elif c in "'\"":
            quote = c
        elif c in ";&|<>()$`\\\n\r*?[]{}~!#":
            return None
        prev = c
    if quote:
        return None
    return shlex.split(cmd)


def command_allowed(cmd):
    words = shell_words(cmd)
    if (
        not words
        or len(words) < 2
        or words[0] != "git"
        or words[1] not in GIT_SUBCOMMANDS
    ):
        return False
    flags, separate, attached, cluster = GIT_SUBCOMMANDS[words[1]]
    args = words[2:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            return True
        if a in separate:
            i += 2
            continue
        if a.startswith("-") and not (
            a in flags
            or any(
                a.startswith(v + "=")
                if v.startswith("--")
                else a.startswith(v) and a != v
                for v in separate | attached
            )
            or (a[1:] and not a.startswith("--") and set(a[1:]) <= cluster)
        ):
            return False
        i += 1
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", required=True)
    ap.add_argument("--add-dir", action="append", default=[])
    ap.add_argument("--model")
    ap.add_argument("--effort")
    ap.add_argument("--timeout", type=float, default=0)
    opt = ap.parse_args()
    prompt = sys.stdin.read()

    agy = subprocess.Popen(
        ["agy", "acp"],
        cwd=opt.cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    to_agy, from_agy = agy.stdin, agy.stdout
    assert to_agy is not None and from_agy is not None
    lock = threading.Lock()
    ids = iter(range(1, 1 << 30))
    reply = []
    denied = []

    def send(obj):
        with lock:
            to_agy.write(json.dumps({"jsonrpc": "2.0", **obj}) + "\n")
            to_agy.flush()

    def call(method, params):
        rid = next(ids)
        send({"id": rid, "method": method, "params": params})
        for line in from_agy:
            msg = json.loads(line)
            if msg.get("id") == rid and "method" not in msg:
                if "error" in msg:
                    sys.exit(
                        f"agy acp {method} failed: {msg['error'].get('message', msg['error'])}"
                    )
                return msg["result"]
            handle(msg)
        sys.exit(f"agy acp exited during {method} (exit {agy.wait()})")

    def handle(msg):
        method = msg.get("method")
        if os.environ.get("AGY_ACP_DEBUG"):
            print("<<", json.dumps(msg)[:400], file=sys.stderr)
        if method == "session/update":
            u = msg["params"]["update"]
            if (
                u.get("sessionUpdate") == "agent_message_chunk"
                and u["content"].get("type") == "text"
            ):
                reply.append(u["content"]["text"])
        elif method == "session/request_permission":
            tool = msg["params"]["toolCall"]
            cmd = (tool.get("rawInput") or {}).get("CommandLine")
            ok = (
                tool.get("kind") == "execute"
                and cmd is not None
                and command_allowed(cmd)
            )
            if not ok:
                denied.append(cmd or f"{tool.get('kind')}: {tool.get('title')}")
            want = "allow_once" if ok else "reject_once"
            option = next(
                o["optionId"] for o in msg["params"]["options"] if o["kind"] == want
            )
            send(
                {
                    "id": msg["id"],
                    "result": {"outcome": {"outcome": "selected", "optionId": option}},
                }
            )
        elif "id" in msg and method:
            send(
                {
                    "id": msg["id"],
                    "error": {"code": -32601, "message": f"{method} not supported"},
                }
            )

    call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
    sid = call(
        "session/new",
        {"cwd": opt.cwd, "mcpServers": [], "additionalDirectories": opt.add_dir},
    )["sessionId"]
    for key, value in (
        ("mode", "plan"),
        ("model", opt.model),
        ("thought_level", opt.effort),
    ):
        if value:
            call(
                "session/set_config_option",
                {"sessionId": sid, "configId": key, "value": value},
            )

    expired = threading.Event()
    timer = None
    if opt.timeout:

        def expire():
            expired.set()
            send({"method": "session/cancel", "params": {"sessionId": sid}})
            print(f"(agy timed out after {opt.timeout:g}s)", file=sys.stderr)

        timer = threading.Timer(opt.timeout, expire)
        timer.start()

    # A rejected tool call ends agy's turn but keeps the session, so tell it and resume.
    text = prompt
    for _ in range(6):
        reply.clear()
        seen = len(denied)
        result = call(
            "session/prompt",
            {"sessionId": sid, "prompt": [{"type": "text", "text": text}]},
        )
        new_denials = denied[seen:]
        if (
            not new_denials
            or expired.is_set()
            or result.get("stopReason") != "end_turn"
        ):
            break
        text = (
            "These tool calls were denied by policy: "
            + "; ".join(new_denials)
            + ". Do not retry them. Continue the task from where you stopped, using only file reads "
            "inside the allowed directories and plain git grep/show/blame/log commands."
        )
    if timer:
        timer.cancel()
    agy.terminate()

    for d in denied:
        print(f"(denied: {d})", file=sys.stderr)
    print("".join(reply))
    if result.get("stopReason") != "end_turn":
        print(f"(agy stopped: {result.get('stopReason')})", file=sys.stderr)


if __name__ == "__main__":
    main()
