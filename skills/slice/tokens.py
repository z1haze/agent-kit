#!/usr/bin/env python3
"""Token use and estimated cost of one slice segment or auto phase, read from Claude Code's own session files.

  tokens.py log <slug> <phase> [--agent <agentId>] [--effort <effort>] [--alone]
      append `<date> <HH:MM> <slug> <phase> <model> <effort> <tokens> <id> <use>` to the token log, `?` when unknown:
      <id> is the session, `<session>/<agentId>` with --agent, and <use> its tokens by model and kind, as JSON;
      print `Logged as <id>`, then that line's tokens and estimated cost by kind and by model
  tokens.py show <id>
      print the same tables for the log's last line with that id, counted again from its session file
  tokens.py total <slug | "YYYY-MM-DD HH:MM" | driver id>
      print the tokens and estimated cost of the token log's lines for that slug, from that time on, or of that driver
      line and the lines of the phases its session started, by kind, by phase and by model, each session counted again
      from its file

`log` counts this session (with `--agent`, only that Agent subagent of it), the Agent subagents under it, and every T3 thread
it started with `delegate_task`, recursively: a T3 child's session opens with the task text it was given. With
`--alone`, only this session's own transcript. A reply written after `log` runs isn't in its line, so `show` and
`total` count the line's session again, and keeps the line's own numbers when the session file is gone. The counts are cumulative,
so in `total` a later line with the same id replaces the earlier one.

The kinds are the API's usage fields: input, cache writes (5-minute and 1-hour), cache reads and output. Thinking is
part of output, at the output rate; `total` shows it as its own line under output. Each message is priced at its own
model's RATES; a model missing there is listed as unpriced.
"""
import datetime as dt, glob, json, os, re, subprocess, sys

CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
SESSIONS = os.path.join(CONFIG, "projects", "*")

# $ per million tokens, Anthropic API list prices as of 2026-11-03 (claude-api skill):
# input, cache write 5m, cache write 1h, cache read, output
RATES = {
    "claude-fable-5-2": (8, 10, 16, 0.20, 40),
    "claude-opus-5-5": (4, 5, 8, 0.20, 20),
    "claude-sonnet-5-5": (2, 2.50, 4, 0.10, 10),
}
KINDS = ("input", "cache write 5m", "cache write 1h", "cache read", "output")  # then thinking, part of output


def log_path():
    d = subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True, check=True)
    return os.path.join(d.stdout.strip(), "agent-kit-tokens.md")


def squash(s):
    return " ".join(s.split())


def kinds(u):
    """One message's usage as [input, cache write 5m, cache write 1h, cache read, output, thinking]."""
    split = u.get("cache_creation") or {}
    w1h = split.get("ephemeral_1h_input_tokens") or 0
    w5m = (u.get("cache_creation_input_tokens") or 0) - w1h  # without the split, writes price as 5m, the default
    think = (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0
    return [u.get("input_tokens") or 0, w5m, w1h, u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0,
            think]


def add(into, use):
    for model, k in use.items():
        into[model] = [a + b for a, b in zip(into.get(model, [0] * 6), k)]


def read(path, seen):
    """One transcript's tokens by model (each message once), its model, and the task texts it delegated."""
    used, tasks = {}, []
    for line in open(path, errors="replace"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        m = o.get("message") or {}
        if o.get("type") != "assistant":
            continue
        if m.get("id") not in seen:  # one message is written as several lines, each with its usage so far
            used[m.get("id")] = (m.get("model"), m.get("usage") or {})
        for x in m.get("content") or []:
            if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name", "").endswith("delegate_task"):
                task = squash((x.get("input") or {}).get("task") or "")[:300]
                if task:
                    tasks.append(task)
    seen.update(used)
    use, model = {}, None
    for name, u in used.values():
        k = kinds(u)
        if any(k):  # an API error is written as a message with no usage
            add(use, {name: k})
            model = name
    return use, model, tasks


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


def agent_tree(folder, agent):
    """An Agent subagent's transcript and those of the subagents it started: all sit in one folder, each one's
    .meta.json naming its parent."""
    children = {}
    for meta in glob.glob(os.path.join(folder, "agent-*.meta.json")):
        try:
            with open(meta) as f:
                parent = json.load(f).get("parentAgentId")
        except ValueError:
            continue
        children.setdefault(parent, []).append(os.path.basename(meta)[len("agent-"):-len(".meta.json")])
    ids = [agent]
    for a in ids:  # grows as it goes, so every depth is reached
        ids += [c for c in children.get(a, []) if c not in ids]
    paths = [os.path.join(folder, f"agent-{a}.jsonl") for a in ids]
    return [p for p in paths if os.path.exists(p)]


def count(roots, alone):
    seen, use, model, tasks, done = set(), {}, None, [], set(roots)
    for p in roots:
        u, m, k = read(p, seen)
        add(use, u)
        model, tasks = model or m, tasks + k
    if alone:
        return use, model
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
                    u, _, k = read(q, seen)
                    add(use, u)
                    tasks += k
    return use, model


def delegations(path):
    """When a transcript called delegate_task, and the task text it gave."""
    out = []
    for line in open(path, errors="replace"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        for x in (o.get("message") or {}).get("content") or [] if o.get("type") == "assistant" else []:
            if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name", "").endswith("delegate_task"):
                task = squash((x.get("input") or {}).get("task") or "")[:300]
                if task and o.get("timestamp"):
                    out.append((dt.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp(), task))
    return out


def phases_of(sid):
    """The session ids of the T3 threads a driver session started: for each delegate_task, the earliest session
    opening with its task text that began after the call, so a retry with the same text goes to the right driver."""
    own = glob.glob(os.path.join(SESSIONS, f"{sid}.jsonl"))
    if not own:
        return set()
    calls = sorted(delegations(own[0]))
    if not calls:
        return set()
    since = calls[0][0] - 60
    others = sorted((started(p) + 60, p) for p in glob.glob(os.path.join(SESSIONS, "*.jsonl"))
                    if p != own[0] and os.path.getmtime(p) >= since)
    heads, ids = {}, set()
    for when, task in calls:
        for start, p in others:
            name = os.path.basename(p)[:-len(".jsonl")]
            if start < when - 5 or name in ids:
                continue
            if p not in heads:
                heads[p] = first_prompt(p)
            if task in heads[p]:
                ids.add(name)
                break
    return ids


def transcripts(sid, agent, alone):
    """The files a line's count starts from: the session's, or those of one Agent subagent of it."""
    own = glob.glob(os.path.join(SESSIONS, f"{sid}.jsonl")) if sid else []
    if own and agent:
        return agent_tree(os.path.join(own[0][:-len(".jsonl")], "subagents"), agent)
    return ([own[0]] if alone else with_subagents(own[0])) if own else []


def log(slug, phase, agent, effort, alone):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    roots = transcripts(sid, agent, alone)
    use, model = count(roots, alone) if roots else ({}, None)
    tokens = sum(sum(k[:5]) for k in use.values()) if roots else "?"
    effort = effort or (None if agent else os.environ.get("CLAUDE_EFFORT")) or "?"
    ident = f"{sid}/{agent}" if agent else sid or "?"
    with open(log_path(), "a") as f:
        f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M} {slug} {phase} {model or '?'} {effort} {tokens} {ident} "
                f"{json.dumps(use, separators=(',', ':'))}\n")
    print(f"Logged as {ident}\n")
    report(slug, phase, use)


def report(slug, phase, use):
    if not use:
        print(f"{slug} {phase}: tokens unknown, session not found.")
        return
    print(f"{slug} {phase}, estimated cost at API list prices\n")
    by_kind(use)
    print(f"\n{'model':<18}{'tokens':>16}{'cost':>12}")
    for m, k in use.items():
        per, unpriced = dollars({m: k})
        print(f"{m.removeprefix('claude-'):<18}{sum(k[:5]):>16,}{usd(sum(per), unpriced):>12}")


def logged():
    """The token log's lines, each split into its fields."""
    path = log_path()
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [line.split(maxsplit=8) for line in f]


def recount(ident, phase):
    """A logged session's tokens as its files have them now, or None when they are gone."""
    sid, _, agent = ident.partition("/")
    alone = phase == "driver"  # the one line logged with --alone
    roots = transcripts(sid, agent, alone)
    return count(roots, alone)[0] if roots else None


def show(ident):
    lines = [p for p in logged() if len(p) == 9 and p[7] == ident]
    if not lines:
        print(f"{ident}: no line in the token log.")
        return
    slug, phase = lines[-1][2:4]
    use = recount(ident, phase)
    if use is None:
        print("Counted as logged, without any later reply: the session file is gone.\n")
        use = json.loads(lines[-1][8])
    report(slug, phase, use)


def dollars(use):
    """The cost per kind of {model: kinds}, and whether any of its models has no rate."""
    per = [0.0] * 5
    for model, k in use.items():
        for i, rate in enumerate(RATES.get(model, [0] * 5)):
            per[i] += k[i] * rate / 1e6
    return per, any(m not in RATES for m in use)


def usd(x, unpriced):
    return f"${x:,.2f}" + ("+?" if unpriced else "")


def by_kind(every):
    """Print the tokens and cost per kind of {model: kinds}."""
    per, unpriced = dollars(every)
    print(f"{'kind':<18}{'tokens':>16}{'cost':>12}")
    for i, kind in enumerate(KINDS):
        print(f"{kind:<18}{sum(k[i] for k in every.values()):>16,}{usd(per[i], unpriced):>12}")
    think, _ = dollars({m: [0, 0, 0, 0, k[5]] for m, k in every.items()})
    print(f"{'  of it thinking':<18}{sum(k[5] for k in every.values()):>16,}{usd(think[4], unpriced):>12}")
    print(f"{'total':<18}{sum(sum(k[:5]) for k in every.values()):>16,}{usd(sum(per), unpriced):>12}")


def total(key):
    try:
        since = dt.datetime.strptime(key, "%Y-%m-%d %H:%M")
    except ValueError:
        since = None
    driver = not since and any(len(p) == 9 and p[7] == key and p[3] == "driver" for p in logged())
    mine = {key} | phases_of(key) if driver else set()
    latest, repeats, old, blank = {}, 0, [], 0
    for parts in logged():
        try:
            when = dt.datetime.strptime(" ".join(parts[:2]), "%Y-%m-%d %H:%M")
        except (ValueError, IndexError):
            continue  # an older line without a time
        if driver:
            if len(parts) < 9 or parts[7].partition("/")[0] not in mine:
                continue
        elif len(parts) < 7 or not ((since and when >= since) or (not since and parts[2] == key)):
            continue
        if not parts[6].isdigit():
            blank += 1
        elif len(parts) < 9:
            old.append(int(parts[6]))  # a line from before the kinds were logged: one summed number
        else:
            repeats += parts[7] in latest
            latest[parts[7]] = (parts[3].lower(), json.loads(parts[8]))

    gone = 0
    for ident, (phase, _) in latest.items():
        use = recount(ident, phase)
        if use is None:
            gone += 1
        else:
            latest[ident] = (phase, use)

    rows = {"phase": {}, "model": {}}
    for phase, use in latest.values():
        for model, k in use.items():
            for name, by in (("phase", phase), ("model", model)):
                add(rows[name].setdefault(by, {}), {model: k})
    every = {}
    for by in rows["model"].values():
        add(every, by)

    if latest:
        title = f"driver {key} and the phases it started" if driver else key
        print(f"Tokens for {title}, with the estimated cost at Anthropic API list prices of 2026-11-03."
              " +? marks a sum with tokens of a model that has no rate.\n")
        by_kind(every)

        for name, table in rows.items():
            print(f"\n{name:<20}{'tokens':>14}{'cost':>12}" + "".join(f"{k:>16}" for k in KINDS))
            for by, use in sorted(table.items(), key=lambda t: -sum(dollars(t[1])[0])):
                per, unpriced = dollars(use)
                print(f"{by:<20}{sum(sum(k[:5]) for k in use.values()):>14,}{usd(sum(per), unpriced):>12}"
                      + "".join(f"{usd(d, unpriced):>16}" for d in per))
        print()
    print(f"Counted {len(latest)} logged lines" + (f", {repeats} repeated lines of the same session counted once"
                                                       if repeats else "") + ".")
    if gone:
        print(f"Counted as logged, without any later reply: {gone} lines whose session file is gone.")
    for m, k in every.items():
        if m not in RATES:
            print(f"Not priced: {m}, {sum(k[:5]):,} tokens, no rate in tokens.py.")
    if old:
        print(f"Not priced: {len(old)} older lines with one summed number each, {sum(old):,} tokens, not broken down"
              " and not in the tables above.")
    if blank:
        print(f"Not counted: {blank} lines whose session wasn't found (`?`).")
    print("Not counted: a phase or segment that ended before logging its line, as one a usage limit stops does, and"
          " /slice's own session.")


if __name__ == "__main__":
    a = sys.argv[1:]
    alone = "--alone" in a
    a = [x for x in a if x != "--alone"]
    opts = {k: v for k, v in zip(a[3::2], a[4::2])}
    if len(a) >= 3 and a[0] == "log" and set(opts) <= {"--agent", "--effort"} and len(a) % 2 == 1:
        log(a[1], a[2], opts.get("--agent"), opts.get("--effort"), alone)
    elif len(a) == 2 and a[0] == "total" and not alone:
        total(a[1])
    elif len(a) == 2 and a[0] == "show" and not alone:
        show(a[1])
    else:
        sys.exit(__doc__)
