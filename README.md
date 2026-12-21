# agentdeck

Run all your Claude Code agents in one terminal window, watch their progress
live, and prompt them from one central prompt or by clicking into any of them.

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

Each agent is a real, full Claude Code session in its own pane. The tool is
built on tmux, so nothing is screen-scraped or re-rendered. agentdeck adds:

- **a grid layout** that re-tiles as agents come and go, with the central prompt pinned at the bottom
- **live status on every pane border**: `● working`, `▲ needs you` (permission prompts), `○ idle` or `· exited`, plus Claude's own task title
- **notices in the prompt pane** (and macOS notifications) when an agent finishes or needs you
- **a central prompt** that sends a message to one agent, several, or all of them

## Install

```sh
git clone https://github.com/rahb3rt/agentdeck.git ~/Github/agentdeck
~/Github/agentdeck/install.sh        # links ~/.local/bin/agentdeck, installs tmux if missing
```

Requirements: `python3` (3.8+, standard library only), `tmux` 3.2+, and `claude` on your PATH.
To uninstall, run `./install.sh --uninstall`.

## Use

```sh
agentdeck ~/Github/api ~/Github/web      # start with two agents (named after their folders)
agentdeck tix-1423=~/Github/api          # NAME=DIR to choose the name
agentdeck                                # re-attach to a running deck (or start an empty one)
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
| `/new [name] [dir] [:: prompt]` | starts a new agent, optionally with a first prompt |
| `/ls` | lists agents with status, task title and folder |
| `/stop api` | sends Esc to interrupt it (`/stop` alone interrupts all) |
| `/zoom api` | full-screens a pane (`Ctrl-b z` toggles back) |
| `/kill api` | closes an agent |
| `/keys api Down Enter` | sends raw tmux keys |
| `/detach` or `Ctrl-D` | leaves the deck running in the background |
| `/shutdown` | kills every agent and the deck |

Tab completes commands and `@names`.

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
agentdeck send all "pull main and rerun the tests"
agentdeck ls
agentdeck kill
```

These commands make it easy to script agentdeck from ticket tooling or cron.

## Configuration

| Env var | Default | |
|---|---|---|
| `AGENTDECK_CLAUDE` | `claude` | command each agent runs (e.g. `claude --model opus`) |
| `AGENTDECK_CONTROL_HEIGHT` | `8` | rows for the central prompt |
| `AGENTDECK_NOTIFY` | `1` | macOS notifications when agents finish or need you (`0` to disable) |
| `AGENTDECK_SOCKET` | `agentdeck` | tmux socket name (run several independent decks) |

agentdeck runs on its own tmux socket with its own config
(`agentdeck.tmux.conf`), so it never touches your normal tmux setup. Personal
tweaks go in `~/.config/agentdeck/tmux.conf`.

## How status works

Every ~0.8s the prompt pane reads each agent's visible screen:

- `esc to interrupt` means **working**
- a `Do you want to…` / `❯ 1. Yes` menu means **needs you**
- otherwise the agent is **idle**; a bare shell with no children means **exited**

When an agent exits, its pane drops to your shell in the same folder. Type
`claude` (or `claude --continue`) there to restart it.
