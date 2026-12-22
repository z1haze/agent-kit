#!/usr/bin/env python3
"""Token use and estimated cost of one slice segment or auto phase, read from Claude Code's own session files.

  tokens.py log <slug> <phase> [--agent <agentId>] [--effort <effort>] [--alone]
      append `<date> <HH:MM> <slug> <phase> <model> <effort> <tokens> <id> <use>` to the token log, `?` when unknown:
      <id> is the session, `<session>/<agentId>` with --agent, and <use> its tokens by model and kind, as JSON;
      print that line's estimated cost in one line
  tokens.py total <slug | "YYYY-MM-DD HH:MM"> [--full]
      print the estimated cost of the token log's lines for that slug, as a table by phase, model and effort, or from
      that time on, in one line by slug, each session counted again from its file; with --full, print tables instead:
      tokens and cost by kind, by phase (by slug and phase for a time) and by model, and what isn't counted

`log` counts this session (with `--agent`, only that Agent subagent of it), the Agent subagents under it, and every T3 thread
it started with `delegate_task`, recursively: a T3 child's session opens with the task text it was given. With
`--alone`, only this session's own transcript. Without `--agent`, the count starts at the session's last
`/agent-kit:` command, so an earlier command in the same thread isn't counted again, and the id is `<session>@<its
time>`; a recount ends at the next such command. A reply written after `log` runs isn't in its line, so `total`
counts the line's session again, and keeps the line's own numbers when the session file is gone. The counts are
cumulative, so in `total` a later line with the same id replaces the earlier one.

The kinds are the API's usage fields: input, cache writes (5-minute and 1-hour), cache reads and output. Thinking is
part of output, at the output rate; `--full` shows it as its own line under output. Each message is priced at its own
model's RATES. `+?` after a cost marks it as incomplete: some of its tokens are of a model with no rate, or some of
its lines have no count by kind. `--full` lists both.
"""
import datetime as dt, glob, json, os, re, subprocess, sys

CONFIG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
SESSIONS = os.path.join(CONFIG, "projects", "*")

# $ per million tokens, Anthropic API list prices as of 2026-12-22 (claude-api skill):
# input, cache write 5m, cache write 1h, cache read, output
RATES = {
    "claude-fable-5-2": (8, 10, 16, 0.20, 40),
    "claude-opus-5-6": (4, 5, 8, 0.20, 20),
    "claude-opus-5-5": (4, 5, 8, 0.20, 20),
    "claude-sonnet-5-6": (2, 2.50, 4, 0.10, 10),
    "claude-sonnet-5-5": (2, 2.50, 4, 0.10, 10),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),  # prompts up to 100K tokens; above, 0.50/0.625/1/0.05/2.50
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


def epoch(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


def when(o):
    return epoch(o["timestamp"]) if o.get("timestamp") else None


def records(path, holding=""):
    """A transcript's records, from the lines holding that text; a line that isn't JSON is skipped."""
    for line in open(path, errors="replace"):
        if holding in line:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def delegated(o):
    """The start of each task text an assistant record gave delegate_task: a child's first prompt is matched on it."""
    tasks = [squash((x.get("input") or {}).get("task") or "")[:300]
             for x in (o.get("message") or {}).get("content") or []
             if isinstance(x, dict) and x.get("type") == "tool_use" and x.get("name", "").endswith("delegate_task")]
    return [t for t in tasks if t]


def commands(path):
    """When each /agent-kit: command the user typed in this session began."""
    out = []
    for o in records(path, "<command-name>/agent-kit:"):
        c = (o.get("message") or {}).get("content")
        if isinstance(c, list):  # a tool result quoting a command is a list holding a tool_result, not the user's
            c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
        if o.get("type") == "user" and not o.get("isMeta") and when(o) and "<command-name>/agent-kit:" in (c or ""):
            out.append(when(o))
    return out


def read(path, seen, lo=0, hi=float("inf")):
    """One transcript's tokens by model (each message once), its model, and the task texts it delegated, from the
    messages written from lo until hi."""
    used, tasks = {}, []
    for o in records(path):
        if o.get("type") != "assistant":
            continue
        m = o.get("message") or {}
        t = when(o)
        if t is not None and not lo <= t < hi:
            continue
        if m.get("id") not in seen:  # one message is written as several lines, each with its usage so far
            used[m.get("id")] = (m.get("model"), m.get("usage") or {})
        tasks += delegated(o)
    seen.update(used)
    use, model = {}, None
    for name, u in used.values():
        k = kinds(u)
        if any(k):  # an API error is written as a message with no usage
            add(use, {name: k})
            model = name
    return use, model, tasks


def first_prompt(path):
    for o in records(path):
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
            return epoch(m.group(1))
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


def count(roots, alone, lo=0, hi=float("inf")):
    """The tokens of roots: the first in full from lo until hi, each other one when it began in that time."""
    seen, use, model, tasks, done = set(), {}, None, [], set(roots)
    for i, p in enumerate(roots):
        if i and not lo <= started(p) < hi:
            continue
        u, m, k = read(p, seen, lo, hi)
        add(use, u)
        model, tasks = model or m, tasks + k
    if alone:
        return use, model
    since = max(started(roots[0]), lo) - 60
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


def parse(ident):
    """A logged id's session, Agent subagent and the time its command began."""
    sid, _, agent = ident.partition("/")
    sid, _, lo = sid.partition("@")
    return sid, agent, float(lo) if lo.isdigit() else 0


def window(path, lo):
    """From lo until the next /agent-kit: command after it, or all time when lo is 0."""
    if not lo:
        return 0, float("inf")
    return lo, min([t for t in commands(path) if t > lo + 1] or [float("inf")])  # lo is its command's whole second


def transcripts(sid, agent, alone):
    """The files a line's count starts from: the session's, or those of one Agent subagent of it."""
    own = glob.glob(os.path.join(SESSIONS, f"{sid}.jsonl")) if sid else []
    if own and agent:
        return agent_tree(os.path.join(own[0][:-len(".jsonl")], "subagents"), agent)
    return ([own[0]] if alone else with_subagents(own[0])) if own else []


def log(slug, phase, agent, effort, alone):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    roots = transcripts(sid, agent, alone)
    lo = int(max(commands(roots[0]), default=0)) if roots and not agent else 0
    use, model = count(roots, alone, lo) if roots else ({}, None)
    tokens = sum(sum(k[:5]) for k in use.values()) if roots else "?"
    effort = effort or (None if agent else os.environ.get("CLAUDE_EFFORT")) or "?"
    ident = f"{sid}/{agent}" if agent else (f"{sid}@{lo}" if lo else sid) if sid else "?"
    with open(log_path(), "a") as f:
        f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M} {slug} {phase} {model or '?'} {effort} {tokens} {ident} "
                f"{json.dumps(use, separators=(',', ':'))}\n")
    name = phase if slug == "-" else f"{slug} {phase}"
    print(f"{name} cost: {cost(use)}" if use else f"{name} cost: unknown, session not found")


def logged():
    """The token log's lines, each split into its fields."""
    path = log_path()
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) > 9 and p[-1].startswith("{"):  # a phase with spaces, such as "Review and Merge"
                p = p[:3] + [" ".join(p[3:-5])] + p[-5:]
            out.append(p)
    return out


ALONE = ("coordinator", "driver", "slice")  # the phases logged with --alone; driver only in older lines


def recount(ident, phase):
    """A logged session's tokens as its files have them now, or None when they are gone."""
    sid, agent, lo = parse(ident)
    alone = phase in ALONE
    roots = transcripts(sid, agent, alone)
    if not roots:
        return None
    return count(roots, alone, *window(roots[0], lo))[0]


def dollars(use):
    """The cost per kind of {model: kinds}, and whether any of its models has no rate."""
    per = [0.0] * 5
    for model, k in use.items():
        for i, rate in enumerate(RATES.get(model, [0] * 5)):
            per[i] += k[i] * rate / 1e6
    return per, any(m not in RATES for m in use)


def md(head, rows):
    """Print a Markdown table, the first column left-aligned and the rest right-aligned."""
    print("| " + " | ".join(head) + " |")
    print("|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|")
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")


def usd(x, unpriced):
    return f"${x:,.2f}" + ("+?" if unpriced else "")


def cost(use, incomplete=False):
    per, unpriced = dollars(use)
    return usd(sum(per), unpriced or incomplete)


def by_kind(every):
    """Print the tokens and cost per kind of {model: kinds}."""
    per, unpriced = dollars(every)
    think, _ = dollars({m: [0, 0, 0, 0, k[5]] for m, k in every.items()})
    md(["kind", "tokens", "cost"],
       [(kind, f"{sum(k[i] for k in every.values()):,}", usd(per[i], unpriced)) for i, kind in enumerate(KINDS)]
       + [("of it thinking", f"{sum(k[5] for k in every.values()):,}", usd(think[4], unpriced)),
          ("**total**", f"{sum(sum(k[:5]) for k in every.values()):,}", usd(sum(per), unpriced))])


def total(key, full):
    try:
        since = dt.datetime.strptime(key, "%Y-%m-%d %H:%M")
    except ValueError:
        since = None
    latest, repeats, uncounted = {}, 0, []
    for parts in logged():
        try:
            logged_at = dt.datetime.strptime(" ".join(parts[:2]), "%Y-%m-%d %H:%M")
        except ValueError:
            continue  # an older line without a time
        if len(parts) < 7 or not (logged_at >= since if since else parts[2] == key):
            continue
        slug, phase = parts[2], parts[3].lower()
        if len(parts) < 9 or not parts[6].isdigit():  # one summed number, as older lines have, or `?`
            uncounted.append((slug, phase, parts[6]))
        else:
            repeats += parts[7] in latest
            latest[parts[7]] = (slug, phase, json.loads(parts[8]), parts[4], parts[5])

    if not (latest or uncounted):
        sys.exit(f"No logged line matches {key!r}. Give a slug, or a date and time as \"YYYY-MM-DD HH:MM\".")

    gone = 0
    for ident, (slug, phase, _, model, effort) in latest.items():
        use = recount(ident, phase)
        if use is None:
            gone += 1
        else:
            latest[ident] = (slug, phase, use, model, effort)

    every = {}
    for _, _, use, _, _ in latest.values():
        add(every, use)
    if full:
        tables(key, since, latest, every)
        notes(every, len(latest), repeats, gone, uncounted)
        return

    if not since:
        table(key, latest, every, uncounted)
        return

    def part(slug, phase):
        return phase if slug == "-" else slug

    parts, short = {}, {part(slug, phase) for slug, phase, _ in uncounted}
    for slug, phase, use, _, _ in latest.values():
        add(parts.setdefault(part(slug, phase), {}), use)
    for name in short:
        parts.setdefault(name, {})
    split = ", ".join(f"{name} {cost(use, name in short)}"
                      for name, use in sorted(parts.items(), key=lambda p: -sum(dollars(p[1])[0])))
    print(f"since {key} cost: {cost(every, bool(uncounted))} ({split})")


THREADS = {"slice": "slice thread", "driver": "slice thread"}  # a phase logged --alone is that thread's own tokens


def model_name(model):
    """claude-opus-5-6 as Opus 5.6."""
    if model == "?":
        return "?"
    name, *version = model.removeprefix("claude-").split("-")
    return f"{name.capitalize()} {'.'.join(version)}"


def table(slug, latest, every, uncounted):
    """Print a slice's cost by phase, model and effort, in the order the phases were logged."""
    rows, short = {}, {phase for _, phase, _ in uncounted}
    for _, phase, use, model, effort in latest.values():
        add(rows.setdefault((phase, model, effort), {}), use)
    for phase in short - {phase for phase, _, _ in rows}:
        rows[(phase, "?", "?")] = {}
    print(f"**{slug}**\n\n| Phase | Model | Effort | Cost |\n|---|---|---|---:|")
    for (phase, model, effort), use in rows.items():
        name = THREADS.get(phase, phase)
        print(f"| {name[:1].upper() + name[1:]} | {model_name(model)} | {effort} | {cost(use, phase in short)} |")
    print(f"| **Total** | | | **{cost(every, bool(uncounted))}** |")


def tables(key, since, latest, every):
    """Print the tokens and cost of the log's lines by kind, by phase and by model."""
    if not latest:
        return
    rows = {"phase": {}, "model": {}}
    for slug, phase, use, _, _ in latest.values():
        if since and slug != "-":
            phase = f"{slug} {phase}"  # several slices' phases: name each one's slice
        for model, k in use.items():
            for name, by in (("phase", phase), ("model", model)):
                add(rows[name].setdefault(by, {}), {model: k})
    print(f"Tokens for {key}, with the estimated cost at Anthropic API list prices of 2026-12-22."
          + (" +? marks a sum with tokens of a model that has no rate." if dollars(every)[1] else "") + "\n")
    by_kind(every)
    for name, table in rows.items():
        print()
        md([name, "tokens", "cost", *KINDS],
           [(by, f"{sum(sum(k[:5]) for k in use.values()):,}", cost(use),
             *(usd(d, dollars(use)[1]) for d in dollars(use)[0]))
            for by, use in sorted(table.items(), key=lambda t: -sum(dollars(t[1])[0]))])
    print()


def notes(every, lines, repeats, gone, uncounted):
    """Print what the tables count, and what they leave out."""
    print(f"Counted {lines} logged lines" + (f", {repeats} repeated lines of the same session counted once"
                                             if repeats else "") + ".")
    if gone:
        print(f"Counted as logged, without any later reply: {gone} lines whose session file is gone.")
    for m, k in every.items():
        if m not in RATES:
            print(f"Not priced: {m}, {sum(k[:5]):,} tokens, no rate in tokens.py.")
    old = [int(n) for _, _, n in uncounted if n.isdigit()]
    if old:
        print(f"Not priced: {len(old)} older lines with one summed number each, {sum(old):,} tokens, not broken down"
              " and not in the tables above.")
    if len(uncounted) > len(old):
        print(f"Not counted: {len(uncounted) - len(old)} lines whose session wasn't found (`?`).")
    print("Not counted: a phase or segment that ended before logging its line, as one a usage limit stops does.")


if __name__ == "__main__":
    a = sys.argv[1:]
    alone, full = "--alone" in a, "--full" in a
    a = [x for x in a if x not in ("--alone", "--full")]
    opts = dict(zip(a[3::2], a[4::2]))
    if len(a) >= 3 and a[0] == "log" and set(opts) <= {"--agent", "--effort"} and len(a) % 2 == 1 and not full:
        log(a[1], a[2], opts.get("--agent"), opts.get("--effort"), alone)
    elif len(a) == 2 and a[0] == "total" and not alone:
        total(a[1], full)
    else:
        sys.exit(__doc__)
