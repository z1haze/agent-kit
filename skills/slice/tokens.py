#!/usr/bin/env python3
"""Token use of one slice segment or auto phase, read from Claude Code's own session files.

  tokens.py log <slug> <phase> [--agent <agentId>] [--effort <effort>]
      append `<date> <HH:MM> <slug> <phase> <model> <effort> <tokens>` to the token log, `?` when unknown
  tokens.py total <slug | "YYYY-MM-DD HH:MM">
      print the sum of the token log's lines for that slug, or from that time on

`log` counts this session (with `--agent`, only that Agent subagent of it), its Agent subagents, and every T3 thread
it started with `delegate_task`, recursively: a T3 child's session opens with the task text it was given. Tokens are
input + cache writes + cache reads + output. A reply written after this runs isn't counted.
"""
import datetime as dt, glob, json, os, re, subprocess, sys

CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
SESSIONS = os.path.join(CONFIG, "projects", "*")


def log_path():
    d = subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True, check=True)
    return os.path.join(d.stdout.strip(), "agent-kit-tokens.md")


def squash(s):
    return " ".join(s.split())


def read(path, seen):
    """One transcript's tokens (each message once), its model, and the task texts it delegated."""
    used, model, tasks = {}, None, []
    for line in open(path, errors="replace"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        m = o.get("message") or {}
        if o.get("type") != "assistant":
            continue
        model = m.get("model") or model
        if m.get("id") not in seen:  # one message is written as several lines, each with its usage so far
            used[m.get("id")] = m.get("usage") or {}
        for x in m.get("content") or []:
            if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name", "").endswith("delegate_task"):
                task = squash((x.get("input") or {}).get("task") or "")[:300]
                if task:
                    tasks.append(task)
    seen.update(used)
    tokens = sum(u.get(k) or 0 for u in used.values()
                 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    return tokens, model, tasks


def first_prompt(path):
    for line in open(path, errors="replace"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if o.get("type") == "user":
            c = (o.get("message") or {}).get("content")
            if isinstance(c, list):
                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
            return squash(c or "")
    return ""


def started(path):
    for line in open(path, errors="replace"):
        m = re.search(r'"timestamp":"([^"]+)"', line)
        if m:
            return dt.datetime.fromisoformat(m.group(1).replace("Z", "+00:00")).timestamp() - 60
    return 0


def with_subagents(path):
    return [path] + glob.glob(os.path.join(path[:-len(".jsonl")], "subagents", "*.jsonl"))


def count(roots):
    seen, tokens, model, tasks, done = set(), 0, None, [], set(roots)
    for p in roots:
        t, m, k = read(p, seen)
        tokens, model, tasks = tokens + t, model or m, tasks + k
    since = started(roots[0])
    others = [p for p in glob.glob(os.path.join(SESSIONS, "*.jsonl"))
              if p not in done and os.path.getmtime(p) >= since]
    heads = {}
    while tasks:  # each child's own delegations join the search, so grandchildren are found too
        task = tasks.pop()
        for p in others:
            if p in done:
                continue
            if p not in heads:
                heads[p] = first_prompt(p)
            if task in heads[p]:
                done.add(p)
                for q in with_subagents(p):
                    t, _, k = read(q, seen)
                    tokens, tasks = tokens + t, tasks + k
    return tokens, model


def log(slug, phase, agent, effort):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    own = glob.glob(os.path.join(SESSIONS, f"{sid}.jsonl")) if sid else []
    if own and agent:
        roots = glob.glob(os.path.join(own[0][:-len(".jsonl")], "subagents", f"agent-{agent}.jsonl"))
    else:
        roots = with_subagents(own[0]) if own else []
    tokens, model = count(roots) if roots else ("?", None)
    effort = effort or (None if agent else os.environ.get("CLAUDE_EFFORT")) or "?"
    with open(log_path(), "a") as f:
        f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M} {slug} {phase} {model or '?'} {effort} {tokens}\n")
    print(tokens)


def total(key):
    try:
        since = dt.datetime.strptime(key, "%Y-%m-%d %H:%M")
    except ValueError:
        since = None
    n = 0
    path = log_path()
    for line in open(path) if os.path.exists(path) else []:
        parts = line.split()
        if len(parts) < 7 or not parts[-1].isdigit():
            continue  # an older line without a time, or `?`
        try:
            when = dt.datetime.strptime(" ".join(parts[:2]), "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        if (since and when >= since) or (not since and parts[2] == key):
            n += int(parts[-1])
    print(n)


if __name__ == "__main__":
    a = sys.argv[1:]
    opts = {k: v for k, v in zip(a[3::2], a[4::2])}
    if len(a) >= 3 and a[0] == "log" and set(opts) <= {"--agent", "--effort"} and len(a) % 2 == 1:
        log(a[1], a[2], opts.get("--agent"), opts.get("--effort"))
    elif len(a) == 2 and a[0] == "total":
        total(a[1])
    else:
        sys.exit(__doc__)
