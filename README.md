# agentdeck

Run all your coding agents (Claude Code, Codex, Gemini, Aider, or any CLI) in
one terminal window, watch their progress live, and prompt them from one
central prompt or by clicking into any of them. You can hand a task from one
agent CLI to another without losing the work, and close everything and bring
it back later.

```
┃ ◆ 1 api ● working  ✳ Fix ticket 1423      ┃   2 web ▲ needs you  ✳ Add login   ┃
┃ ❯ fix ticket 1423 …                       ┃ Do you want to proceed?           ┃
┃ ✻ Thinking… (esc to interrupt)            ┃ ❯ 1. Yes                          ┃
┃━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┻━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┃
┃ PROMPT → api                                                                  ┃
┃ ⚠ web needs your input  (@web 1 / 2 / 3, or click it)                         ┃
┃ ✓ docs finished                                                               ┃
┃ ❯ @web 1                                                                      ┃
 agentdeck                               1 working  1 needs you  1 idle  Alt-p prompt
```

Each agent is a real, full agent session (Claude Code by default) in its own pane. The tool is
built on tmux, so nothing is screen-scraped or re-rendered. agentdeck adds:

- **a grid layout** that re-tiles as agents come and go, with the central prompt pinned at the bottom
- **live status on every pane border**: `● working`, `▲ needs you` (permission prompts), `○ idle` or `· exited`, plus Claude's own task title
- **notices in the prompt pane** (and macOS notifications) when an agent finishes or needs you
- **a central prompt** that sends a message to one agent, several, or all of them
- **mixed agents**: run a different CLI in each pane, and hand off between them mid-task
- **saved decks**: `/exit` closes everything, and `/restore` brings it back with each conversation resumed

## Install

```sh
git clone https://github.com/rahb3rt/agentdeck.git ~/Github/agentdeck
~/Github/agentdeck/install.sh        # links ~/.local/bin/agentdeck, installs tmux if missing
```

Requirements: `python3` (3.8+, standard library only), `tmux` 3.2+, and `claude` (and/or any other agent CLI) on your PATH.
To uninstall, run `./install.sh --uninstall`.

## Use

```sh
agentdeck ~/Github/api ~/Github/web      # start with two agents (named after their folders)
agentdeck tix-1423=~/Github/api          # NAME=DIR to choose the name
agentdeck -a codex ~/Github/web          # start agents with another CLI
agentdeck                                # start a deck; if one is already running it asks: attach or start fresh?
agentdeck new                            # close the running deck and start a fresh one (no question)
agentdeck attach                         # reattach to the running deck (no question)
agentdeck restore                        # bring back the last deck you closed
```

The deck keeps running after you detach. Close your terminal, come back later,
run `agentdeck` and every agent is still there.

### Central prompt

The prompt always shows which agent you're working with:

```
api ❯ fix the failing test in auth_test.go      ← goes to api
api ❯ @web                                      ← switch to web
web ❯ now add the login page                    ← goes to web
```

Ways to switch agents (the prompt updates live, and anything half-typed is kept):

- `@web` on its own line, or `/to web` (also `@2` by number, or a prefix like `@we`)
- `/to` with no name lists the agents
- **Alt-.** / **Alt-,** (or `Ctrl-b n`) moves to the next / previous agent
- click an agent's pane

| You type | What happens |
|---|---|
| `some text` | sends to the agent shown in the prompt (also marked ◆ on its border) |
| `@api some text` | sends to one agent (name, unique prefix, or number) |
| `@api,web some text` | sends to several agents |
| `@all some text` | broadcasts to every agent |
| `@web 1` | answers a permission prompt (1 = Yes, 2 = …, 3 = No) |
| `@api` | sets the target without sending anything |
| `/new [name] [dir] [-a codex] [:: prompt]` | starts a new agent (optionally a different CLI, with a first prompt) |
| `/handoff [name] codex [:: note]` | swaps that agent's CLI in place; the new agent is briefed on the old one's conversation |
| `/agents` | lists the agent CLIs agentdeck knows and which are installed |
| `/resume [name] [dir] [:: search]` | starts an agent on Claude's "pick an old conversation" screen |
| `/continue [name] [dir]` | starts an agent on the latest conversation in that folder |
| `/restore [N]` | brings back an earlier deck (no N lists them) |
| `/chats [search]` | browses every Claude & Codex chat on this machine; Enter reopens one in a pane |
| `/open ID` | reopens a chat by session ID (a prefix is enough) |
| `/ls` | lists agents with status, task title and folder |
| `/stop api` | sends Esc to interrupt it (`/stop` alone interrupts all) |
| `/zoom api` | full-screens a pane (`Ctrl-b z` toggles back) |
| `/kill api` | closes an agent |
| `/keys api Down Enter` | sends raw tmux keys |
| `/detach` or `Ctrl-D` | leaves the deck running in the background |
| `/fresh` | closes all agents, keeping the deck open and empty (saved; `/restore 1` undoes) |
| `/exit` (or `/quit`) | closes everything; the deck is saved first. It asks again if an agent is still working |

Tab completes commands and `@names`.

Up arrow recalls earlier prompts you typed. They're saved in `~/.agentdeck_history`.

### Closing, starting fresh, and resuming

- `/exit` closes every agent and the deck. Next time, `agentdeck` starts a fresh, empty deck.
- `/fresh` closes every agent but keeps the deck open and empty, ready for new work.
- If you run `agentdeck` while a deck is still running in the background (after `/detach`, Ctrl-D or closing the terminal), it lists the agents and asks: **[a]** attach, **[n]** start fresh, or **[q]** quit.
- Starting fresh never loses anything: the old agents are saved first, and `/restore 1` brings them back.
- Every deck is saved as you go to `~/.agentdeck/decks/`. That includes each agent's name, folder, CLI and Claude session ID.
- `/restore` (or `agentdeck decks`) lists saved decks. `/restore 1` (or `agentdeck restore`) brings one back, and each Claude agent resumes its exact conversation via `claude --resume <id>`. Codex agents use `codex resume --last`.
- To reopen a single older conversation, use `/resume api ~/Github/api` for Claude's picker, or `/continue` for the latest conversation in that folder.

### Browsing all your chats

`/chats` opens a full-screen list of every Claude Code and Codex conversation on
this machine, newest first. It reads `~/.claude/projects` and `~/.codex/sessions`.

```
 chats — 108/108   ↑↓ move · Enter open · Esc close · type to search
 ● just now  claude ~/Github               Terminal multi-agent dashboard
   5h ago    claude ~/Github/landscaping   Mobile-friendly next-app and kiosk UI
   4d ago    codex  ~/Github               Incorporate New Haven map in 3D
 claude 91cee771-… · ~/Github/landscaping-micro
 last prompt: make the kiosk view work on the iPad too
 search: kiosk
```

- Type to filter by title, folder, last prompt or CLI.
- **Enter** reopens the chat as a new agent in its original folder (`claude --resume <id>` / `codex resume <id>`).
- `●` marks chats already open in the deck; Enter on one of those just jumps to it.

From any shell:

```sh
agentdeck chats                 # newest 40 (add --all, or a search: agentdeck chats kiosk)
agentdeck open 91cee771         # reopen a chat in the deck (starting the deck if needed)
```

### Mixing agents & handing off

```
api ❯ /agents
  claude     ✓  claude  (default)
  codex      ✓  codex
  gemini     ✗ not installed
api ❯ /new web ~/Github/web -a codex :: add the signup page
api ❯ /handoff codex :: Claude got stuck on the flaky test, try another approach
⇄ api: claude → codex  (log: ~/.agentdeck/handoffs/20261221-1438-api-claude-to-codex.md)
```

`/handoff` restarts the agent in the same pane and folder with the new CLI. The
old conversation is saved as a log in `~/.agentdeck/handoffs/`; for Claude this
is the full transcript, otherwise the pane's scrollback. The new agent's first
prompt tells it to read that log, check `git status` / `git diff` and carry on.
The old Claude session isn't deleted: `/resume` can pick it back up.

Built-in profiles: `claude`, `codex`, `gemini`, `aider`, `opencode`. To add
your own, change the default, or tweak one, create `~/.agentdeck/agents.json`:

```json
{
  "default": "claude",
  "claude": { "cmd": "claude --model opus" },
  "cursor": { "cmd": "cursor-agent", "prompt": "{prompt}" },
  "myagent": { "cmd": "myagent --tui", "prompt": null, "working": "Generating", "ask": "Approve\\?" }
}
```

| Key | Meaning |
|---|---|
| `cmd` | command to run |
| `prompt` | how to pass a first message: `"{prompt}"`, `"-i {prompt}"`, or `null` to type it in after start-up |
| `resume` / `continue` / `picker` | args to resume a session ID (`{sid}`), continue the latest, or open its picker |
| `working` / `ask` | regexes on the visible screen that drive the status lights |

### Mouse & keys

- **Click** any agent pane to type into it directly, like a normal Claude session. It also becomes the prompt's target.
- **Alt-p** (or `Ctrl-b g`) jumps back to the central prompt.
- **Alt-1…9** jumps to agent N. **Alt-. / Alt-,** cycle the prompt's agent.
- **Ctrl-b z** zooms the current pane. **Scroll wheel** scrolls back through the pane's history.

> On macOS Terminal/iTerm, Alt shortcuts need "Use Option as Meta key"
> (iTerm: Profiles → Keys → Left Option = Esc+). `Ctrl-b g` always works.

### From any other shell

```sh
agentdeck add tix-88 ~/Github/api :: pick up ticket 88 and open a PR
agentdeck add tix-89 ~/Github/web -a codex :: pick up ticket 89
agentdeck handoff tix-88 codex "finish the PR"
agentdeck send all "pull main and rerun the tests"
agentdeck ls
agentdeck exit            # close everything (saved)
agentdeck restore         # …and bring it back
```

These commands make it easy to script agentdeck from ticket tooling or cron.

## Configuration

| Env var | Default | |
|---|---|---|
| `AGENTDECK_AGENT` | `claude` | default agent CLI (or `"default"` in `agents.json`) |
| `AGENTDECK_HOME` | `~/.agentdeck` | saved decks, handoff logs, `agents.json` |
| `AGENTDECK_CONTROL_HEIGHT` | `8` | rows for the central prompt |
| `AGENTDECK_NOTIFY` | `1` | macOS notifications when agents finish or need you (`0` to disable) |
| `AGENTDECK_SOCKET` | `agentdeck` | tmux socket name (run several independent decks) |

agentdeck runs on its own tmux socket with its own config
(`agentdeck.tmux.conf`), so it never touches your normal tmux setup. Personal
tweaks go in `~/.config/agentdeck/tmux.conf`.

## How status works

Every ~0.8s the prompt pane reads each agent's visible screen. The patterns can be overridden per CLI in `agents.json`:

- `esc to interrupt` / `esc to cancel` means **working**
- a `Do you want to…` / `❯ 1. Yes` / `(y/n)` style prompt means **needs you**
- otherwise the agent is **idle**; a bare shell with no children means **exited**

When an agent exits, its pane drops to your shell in the same folder. Type
`claude --continue` (or your agent's command) there to restart it.
