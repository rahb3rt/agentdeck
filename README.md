# agentdeck

**One terminal for all your AI coding agents.** Run Claude Code, Codex (ChatGPT),
Gemini, Grok, or a self-hosted model side by side, watch every one of them work
live, and steer them all from a single prompt, without hopping between tabs.

![agentdeck running four agents: one working, one waiting for approval, one finished, one running tests](docs/images/overview.png)

- **See everything at once.** Each agent runs in its own pane, laid out in a grid that re-tiles as agents come and go.
- **Live status lights** on every pane: `● working`, `▲ needs you`, `○ idle`, plus the agent's own task title.
- **One prompt to rule them all.** Message one agent, several, or all of them. Answer permission prompts without leaving your seat.
- **Hands-off by default.** Agents edit files and run safe commands on their own, and only stop for risky or critical actions.
- **Mix AIs.** Give each pane a different agent, or **hand a task off** from one AI to another mid-way without losing the work.
- **Never lose work.** Close everything and bring it back later, or browse and reopen any past chat.
- **Built on tmux.** Every agent is its real, full interface, untouched. agentdeck uses its own tmux socket and config, so your own tmux is unaffected.

---

## Contents

- [Install](#install)
- [Quick start](#quick-start)
- [Reading the screen](#reading-the-screen)
- [The central prompt](#the-central-prompt)
- [Choosing which AI runs where](#choosing-which-ai-runs-where)
- [Autonomy: how much agents do without asking](#autonomy-how-much-agents-do-without-asking)
- [Handing a task to a different AI](#handing-a-task-to-a-different-ai)
- [Self-hosted models](#self-hosted-models)
- [Browsing all your chats](#browsing-all-your-chats)
- [Closing, starting fresh & resuming](#closing-starting-fresh--resuming)
- [Mouse & keyboard](#mouse--keyboard)
- [Using it from scripts](#using-it-from-scripts)
- [Command reference](#command-reference)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [How it works](#how-it-works)

---

## Install

```sh
git clone https://github.com/rahb3rt/agentdeck.git ~/Github/agentdeck
~/Github/agentdeck/install.sh
```

The installer links `agentdeck` into `~/.local/bin` and installs tmux (via
Homebrew or apt) if it's missing. To update, `git pull` in the repo; the link
means there is nothing to reinstall. Then run `agentdeck reload` to update a running deck
without stopping its agents. To remove it, run `./install.sh --uninstall`.

**You need:** `python3` 3.8+ (standard library only), `tmux` 3.2+, and at least
one agent CLI on your PATH: [Claude Code](https://claude.com/claude-code)
(`claude`), [Codex](https://github.com/openai/codex) (`codex`),
[Gemini CLI](https://geminicli.com) (`gemini`), [Grok Build](https://docs.grok.com/build/cli/reference)
(`grok`), Aider, opencode, or your own.

## Quick start

```sh
agentdeck ~/code/api ~/code/web               # two Claude agents, named after their folders
agentdeck tix-1423=~/code/api                 # NAME=FOLDER to pick the name
agentdeck ~/code/api -a codex ~/code/web      # web runs Codex instead (-a applies to what follows)
```

Then type into the prompt at the bottom:

```
api ❯ fix ticket 1423: login 500s when the email has a plus sign
api ❯ @web add inline errors to the login form
api ❯ @all pull main before you continue
```

Close your terminal whenever you like. The agents keep working in the background,
and running `agentdeck` again brings you back.

## Reading the screen

| Where | What it tells you |
|---|---|
| **Pane top edge** | `1 api` is the agent's number and name. A purple label such as `codex` shows a non-Claude AI. Then the status light and the agent's own title for its current task |
| `● working` (yellow) | the agent is busy |
| `▲ needs you` (magenta) | it's waiting on a permission prompt or a question |
| `✓ done` (green) | finished, and you haven't looked at it yet (click it or message it) |
| `○ idle` (green) | waiting for your next message |
| `· exited` (grey) | the agent quit; the pane is a shell in the same folder |
| **◆** and the bright border | the agent the central prompt is aimed at |
| **Name colour** | each agent has its own colour, used on its pane, in the prompt and wherever it's mentioned |
| **PROMPT → api** | the central prompt and its current target |
| **Bottom bar** | totals across all agents, plus key hints. While you type a `/command` or `@name`, it shows what you can enter |

When an agent finishes, the prompt pane says how long it took and what it did
(for Claude, the start of its reply; for other AIs, its task title). When one needs you, it shows the question.

macOS shows the same as a notification from **agentdeck**, under its own name and icon
(allow it when macOS first asks; `agentdeck banner` shows a test one). Clicking it brings
your terminal forward. You only get them when you're away: agentdeck isn't
the focused window, or you haven't touched it for a minute. Agents that finish
together share one notification, and only `needs you` makes a sound. Set
`AGENTDECK_NOTIFY=always` to be notified even while you're at the deck.

## The central prompt

![The central prompt: switching targets, messaging several agents, and listing them](docs/images/prompt.png)

The prompt always shows which agent you're talking to (`docs ❯`). Plain text goes there.

| Type this | It does this |
|---|---|
| `some text` | sends to the current agent (the one in the prompt) |
| `@web some text` | sends to `web` (by name, number like `@2`, or unique prefix like `@we`) |
| `@api @tests some text` | sends to several agents (`@api,tests` works too) |
| `@all some text` | sends to every agent |
| `@web 1` | answers web's permission prompt (1 = yes, 2 = yes-always, 3 = no) |
| `@web` *(alone)* | makes `web` the current agent without sending anything |
| `/ls` | lists agents with status, task and folder |
| `/stop web` | presses Esc in that agent to interrupt it (`/stop` alone interrupts all) |

As you type `@web`, the name turns that agent's colour and its pane label lights
up, so you can see who you're about to talk to before pressing Enter. Everyone
named *before* the message gets it; a name later on (`@api ask @web…`) is coloured but not sent to.

Type `@` and the bottom bar suggests agents: those waiting on you first, then idle
ones, then busy ones. The **arrow keys** move the highlight, **Tab** takes it (so does
**Enter**, once you've used the arrows). Type a letter or two to narrow the list down.
Upper or lower case never matters.

![Suggestions for a second mention](docs/images/mentions.png)

**Built-in helper:** start typing `/` or `@` and the bottom bar lists what matches,
then the inputs that command takes:

![The helper showing the inputs for /handoff](docs/images/helper.png)

**Naming agents:** use `NAME=FOLDER` when starting one, or `/rename web frontend`
later (`/rename frontend` renames the current agent). Agents know their names:
the first message you send one from the prompt ends with a short note telling it.

### The main agent

```
api ❯ @main add password reset across api and web, and tell me when both are done
```

`@main` is one agent to talk to about the whole deck. It knows who the other agents are,
hands them work, reads their screens, and can start new ones. They report back to it.

- It starts the first time you use it, in the folder you ran `agentdeck` from. In an empty deck, plain text goes to it.
- `@main` alone, or `/main`, makes it the current agent. Every other agent can still be messaged directly.
- It can't answer another agent's permission prompts or pick its autonomy mode, and the message limit below applies to it too.

### Agents working together

```
/team api web :: add password reset; api owns the endpoint, web owns the form
```

Each agent is told who its teammates are, where they work, and how to message them
(`agentdeck send NAME '…'`). Messages arrive marked `[from api]` and also appear in
your prompt pane, so you can follow along. `/team` shows teams, `/team off` ends them.

- Agents can only message their own teammates (and the main agent), and can't answer each other's permission prompts.
- A team gets 20 messages, then has to stop until you send one of your agents something (`AGENTDECK_TEAM_LIMIT`).
- Agents in the **same folder** share files. They're told to split them up, but for bigger
  jobs give each its own `git worktree`.
- An AI's own sandbox or permission mode may ask before running `agentdeck send`.

**Safe sending:** a message is never typed into an agent showing a
menu (Enter would pick an option; answer numbered menus with a number), nor into one that has
exited (its pane is a shell, which would run it). agentdeck tells you who was skipped.

**Switching the current agent:** type `@name`, use `/to name`, click its pane,
or press **Alt-.** / **Alt-,** (or `Ctrl-b n`) to cycle. The prompt updates
instantly, even mid-sentence, and keeps what you've typed.

**Tab** completes commands, `@names`, AI names, options and folders,
and the arrows choose between them just like for `@names`. **↑** recalls earlier
prompts (saved in `~/.agentdeck_history`).

## Choosing which AI runs where

![/agents lists every supported AI and whether it's installed](docs/images/agents.png)

`/agents` shows what's available on your machine. Pick one per agent with `-a`:

```
/new web ~/code/web -a codex :: add the signup page
/new research ~/code/api -a gemini
/new spike ~/code/api -a grok :: prototype the webhook retry queue
/new offline ~/code/api -a local
```

From the shell: `agentdeck -a gemini ~/code/docs`, or `agentdeck add NAME DIR -a grok`.

| AI | Name (and aliases) | Runs | Notes |
|---|---|---|---|
| Claude Code | `claude` (`anthropic`) | `claude` | the default; full session tracking & resume |
| OpenAI Codex / ChatGPT | `codex` (`chatgpt`, `chat`, `openai`, `gpt`) | `codex` | signs in with your ChatGPT account |
| Google Gemini | `gemini` (`google`) | `gemini` | first prompt via `-i`; restore uses `--resume latest` |
| xAI Grok | `grok` (`xai`) | `grok` (Grok Build) | first prompt is typed in once it starts |
| Self-hosted via Claude Code | `local` (`selfhosted`, `ollama`) | `claude` → your server | see [Self-hosted models](#self-hosted-models) |
| Self-hosted via Codex | `local-codex` (`oss`) | `codex --oss` | Ollama or LM Studio |
| Aider | `aider` | `aider` | |
| opencode | `opencode` | `opencode` | |
| *anything else* | your choice | your command | add it in `agents.json` ([Configuration](#configuration)) |

To change the default for new agents, put `{ "default": "codex" }` in
`~/.agentdeck/agents.json`, or set `AGENTDECK_AGENT=codex`.

## Autonomy: how much agents do without asking

By default every agent starts in **`auto`** mode. It writes code and runs routine
commands by itself, and only stops (lighting up `▲ needs you`) for actions that
are risky or reach outside the project. You only need to look when it matters.

| Mode | Behaviour | Use it when |
|---|---|---|
| **`auto`** *(default)* | edits & safe commands approved automatically; critical actions still ask | everyday work |
| **`yolo`** | approves *everything*, no prompts, no sandbox | throwaway VMs / containers only |
| **`ask`** | each CLI's own default: asks before edits and commands | you want to review every step |

What each mode turns on, per AI:

| AI | `auto` | `yolo` |
|---|---|---|
| Claude Code (`ask` is `--permission-mode default`) | `--permission-mode auto` (a classifier approves safe actions, escalates risky ones) | `--dangerously-skip-permissions` |
| Codex / ChatGPT | `--sandbox workspace-write --ask-for-approval on-request` (free inside the project; asks to go outside it) | `--dangerously-bypass-approvals-and-sandbox` |
| Gemini | `--approval-mode auto_edit` (edits automatic; shell commands ask) | `--approval-mode yolo` |
| Grok Build | `--permission-mode auto` | `--always-approve` |
| self-hosted `local` | `--permission-mode acceptEdits` (edits automatic; commands ask) | `--dangerously-skip-permissions` |
| self-hosted `local-codex` | same as Codex | same as Codex |
| Aider | its default (edits are automatic) | `--yes-always` |

Changing it:

```
/mode                       ← show the current default
/mode yolo                  ← new agents in this deck start in yolo
/new scratch ~/tmp/x --yolo ← just this agent (also --ask / --auto)
```

From the shell, use `agentdeck --yolo ~/tmp/x`, or make it permanent with
`AGENTDECK_AUTONOMY=ask` or `"autonomy": "ask"` in `~/.agentdeck/agents.json`.
Agents not in `auto` are labelled `yolo` (red) or `ask` on their pane. An agent
keeps its mode through `/restore` and `/handoff`. Inside a running Claude agent,
**Shift+Tab** also cycles its mode.

> `yolo` lets an agent delete files, push code, or run anything without asking.
> Keep it for disposable environments.

## Handing a task to a different AI

![/handoff moves the tests agent from Claude to Gemini, briefed on the previous conversation](docs/images/handoff.png)

Stuck agent? Want a second opinion? Swap the AI in place:

```
/handoff gemini                                   ← the current agent
/handoff tests gemini                             ← a specific agent
/handoff tests codex :: try mocking the iframe instead
```

What happens:

1. The old conversation is saved to `~/.agentdeck/handoffs/<time>-tests-claude-to-gemini.md`.
   For Claude this is the full transcript; for other AIs it's the pane's scrollback.
2. The new AI starts **in the same pane and folder** with a briefing: read that log,
   check `git status` / `git diff`, and carry on. Anything after `::` is added as extra instructions.
3. The old session isn't deleted. `/resume` or `/chats` can reopen it any time.

Hand it back the same way (`/handoff tests claude`).

## Self-hosted models

**Option 1 – `local`: Claude Code driving your own model.** This works with any
server that speaks the Anthropic Messages API:
[Ollama 0.14+](https://docs.ollama.com/integrations/claude-code), llama.cpp,
vLLM, or a LiteLLM proxy. By default it uses Ollama on this machine:

```sh
ollama pull qwen3-coder          # once
agentdeck -a local ~/code/api    # or /new api ~/code/api -a local
```

Point it somewhere else with environment variables:

```sh
export AGENTDECK_LOCAL_URL=http://gpu-box:11434     # default http://localhost:11434
export AGENTDECK_LOCAL_MODEL=qwen3-coder:30b        # default qwen3-coder
export AGENTDECK_LOCAL_TOKEN=sk-...                 # only if your server wants a key
```

You can also define as many self-hosted agents as you like in `~/.agentdeck/agents.json`:

```json
{
  "local": { "cmd": "claude --model qwen3-coder:30b",
             "env": { "ANTHROPIC_BASE_URL": "http://gpu-box:11434", "ANTHROPIC_AUTH_TOKEN": "local" } },
  "litellm": { "cmd": "claude --model my-deployment", "prompt": "{prompt}",
               "env": { "ANTHROPIC_BASE_URL": "https://llm.internal.example.com" } }
}
```

**Option 2 – `local-codex`: Codex's built-in open-source mode** (`codex --oss`), which uses
Ollama or LM Studio. Pick the model in Codex's own config.

> Local models need a big context window for agent work. With Ollama, raise
> `OLLAMA_CONTEXT_LENGTH` if the agent loses track of things.

## Browsing all your chats

![/chats: a searchable list of every Claude and Codex conversation, newest first](docs/images/chats.png)

`/chats` opens a searchable list of **every Claude Code and Codex conversation on
this machine**, newest first: when, which AI, which folder, and its title.

- **Type** to filter by title, folder, last prompt or AI.
- **↑/↓** to move; **Enter** reopens the chat as an agent in its original folder, continuing the same conversation.
- **●** marks chats already open in the deck. Enter on one of those jumps to it instead of opening a copy.
- **Esc** closes the list.

From any shell:

```sh
agentdeck chats                  # newest 40 · add --all, or a search: agentdeck chats login
agentdeck open 91cee771          # reopen one by ID (from the list), starting the deck if needed
```

Other ways back into a single conversation:
`/resume [name] [folder]` opens Claude's own conversation picker, and
`/continue [name] [folder]` picks up the most recent conversation in a folder.

## Closing, starting fresh & resuming

![/fresh clears the deck; /restore lists saved decks to bring back](docs/images/restore.png)

| You want to… | Do this |
|---|---|
| step away, leaving agents running | `/detach` or **Ctrl-D** (or just close the terminal) |
| close everything | `/exit`. It asks again if an agent is still working |
| clear the deck but keep the window | `/fresh` |
| always start clean from the shell | `agentdeck new` |
| get the last deck back | `/restore 1` or `agentdeck restore` |
| pick an older deck | `/restore` (lists them), then `/restore N` · `agentdeck decks` |

**Nothing is lost when you close or clear.** agentdeck saves every deck as you
go to `~/.agentdeck/decks/`: each agent's name, folder, AI and session ID.
Restoring reopens every agent **on its own conversation** (`claude --resume <id>`,
`codex resume <id>`, and so on).

If you run `agentdeck` while a deck is still running in the background, it asks
first:

![agentdeck asks whether to attach to the running deck or start fresh](docs/images/start-question.png)

Press Enter (or **a**) to jump back in, **n** to close it and start fresh (it's
saved, so `/restore 1` undoes this), or **q** to cancel. `agentdeck attach` skips
the question.

## Mouse & keyboard

| Key | Does |
|---|---|
| **Click** a pane | type into that agent directly, exactly like a normal session. It also becomes the prompt's target |
| **Alt-p** or `Ctrl-b g` | jump back to the central prompt |
| **Alt-1 … Alt-9** | jump into agent N |
| **Alt-.** / **Alt-,** (or `Ctrl-b n`) | next / previous target for the prompt |
| **Ctrl-b z** | zoom the current pane to full screen and back |
| **Scroll wheel** | scroll back through a pane's history |
| **Arrow keys** | choose from the list while the prompt shows one; otherwise **↑** recalls history |
| **Tab**, **Ctrl-C** | complete, clear the line (in the prompt) |

> **macOS:** Alt shortcuts need your terminal to send Option as Meta.
> In iTerm2: *Profiles → Keys → Left Option key → Esc+*. In Terminal.app:
> *Settings → Profiles → Keyboard → Use Option as Meta key*. `Ctrl-b g` always works.

## Using it from scripts

Everything works from any shell, which makes it easy to wire into ticket tooling:

```sh
agentdeck add tix-88 ~/code/api :: pick up ticket 88 and open a PR
agentdeck add tix-89 ~/code/web -a codex :: pick up ticket 89
agentdeck send tix-88 "also update the changelog"
agentdeck send all "pull main and rerun the tests"
agentdeck handoff tix-88 gemini "finish the PR"
agentdeck ls
```

## Command reference

### In the central prompt

| Command | |
|---|---|
| `text` · `@name text` · `@a,b text` · `@all text` | send a message |
| `@name` · `/to name` · `/to` | set the current agent · list agents |
| `/new [name] [folder] [-a AI] [--yolo\|--ask] [:: first prompt]` | start an agent |
| `/handoff [name] AI [:: note]` | switch an agent to another AI, keeping the work |
| `/agents` | list AIs and which are installed |
| `/mode [auto\|yolo\|ask]` | show / set how much new agents may do without asking |
| `/chats [search]` · `/open ID` | browse / reopen past conversations |
| `/resume [name] [folder] [:: search]` · `/continue [name] [folder]` | reopen via the AI's picker · latest in folder |
| `/ls` | list agents |
| `/stop [name]` | interrupt (Esc) one or all |
| `/zoom name` | full-screen a pane |
| `/keys name K…` | send raw keys, e.g. `/keys web Down Enter` |
| `/main [message]` · `@main message` | talk to the main agent, which can run the others |
| `/team A B… [:: goal]` · `/team off` | let agents message each other · stop |
| `/rename [name] NEW` | rename an agent |
| `/kill name` | close one agent |
| `/layout` | re-tile the grid |
| `/fresh` · `/exit` · `/detach` | clear the deck · close everything · leave it running |
| `/restore [N]` | bring back a saved deck |
| `/help` | this list, in the terminal |

### From the shell

| Command | |
|---|---|
| `agentdeck [-a AI] [--yolo\|--ask] [NAME=]FOLDER …` | start a deck with agents (or add them to a running one) |
| `agentdeck` | start, or ask to attach / start fresh if one is running |
| `agentdeck attach` · `agentdeck new` | attach without asking · always start fresh |
| `agentdeck add NAME [FOLDER] [-a AI] [:: PROMPT]` | add an agent |
| `agentdeck team A B… [:: goal]` | let agents message each other |
| `agentdeck rename OLD NEW` | rename an agent |
| `agentdeck send NAME\|all TEXT` | send a message |
| `agentdeck handoff NAME AI [NOTE]` | switch an agent's AI |
| `agentdeck reload` · `/reload` | load a new agentdeck version; agents keep working |
| `agentdeck read NAME` | print what's on an agent's screen |
| `agentdeck banner` | show a test notification (macOS) |
| `agentdeck ls` · `agentdeck agents` | list agents · list AIs |
| `agentdeck chats [SEARCH] [--all]` · `agentdeck open ID [NAME]` | list / reopen conversations |
| `agentdeck decks` · `agentdeck restore [N]` | list / restore saved decks |
| `agentdeck exit` | close everything (saved first) |

## Configuration

### Environment variables

| Variable | Default | |
|---|---|---|
| `AGENTDECK_AGENT` | `claude` | default AI for new agents |
| `AGENTDECK_AUTONOMY` | `auto` | default autonomy: `auto`, `yolo` or `ask` |
| `AGENTDECK_LOCAL_URL` / `_MODEL` / `_TOKEN` | `http://localhost:11434` / `qwen3-coder` / `local` | the `local` self-hosted agent |
| `AGENTDECK_TEAM_LIMIT` | `20` | messages a team may exchange before you next speak |
| `AGENTDECK_CONTROL_HEIGHT` | `8` | rows for the central prompt |
| `AGENTDECK_NOTIFY` | `1` | macOS notifications: `1` when you're away from the deck, `always`, or `0` for off |
| `AGENTDECK_HOME` | `~/.agentdeck` | saved decks, handoff logs, `agents.json` |
| `AGENTDECK_SOCKET` | `agentdeck` | tmux socket; use different values to run separate decks |
| `CLAUDE_CONFIG_DIR` / `CODEX_HOME` | `~/.claude` / `~/.codex` | where `/chats` looks for conversations |

### `~/.agentdeck/agents.json`

Add AIs, override the built-ins, or change the default. Every key is optional
except `cmd`:

```json
{
  "default": "claude",
  "autonomy": "auto",
  "claude": { "cmd": "claude --model opus" },
  "cursor": { "cmd": "cursor-agent", "prompt": "{prompt}" },
  "mybot":  { "cmd": "mybot --tui", "prompt": null,
              "working": "Generating", "ask": "Approve\\?",
              "env": { "MYBOT_ENDPOINT": "http://localhost:8080" },
              "about": "our in-house agent" }
}
```

| Key | Meaning |
|---|---|
| `cmd` | the command to run |
| `prompt` | how to pass a first message: `"{prompt}"`, `"-i {prompt}"`, or `null` to type it in after start-up |
| `env` | extra environment variables, e.g. an API endpoint |
| `session` | args for a new session; `{sid}` / `{name}` are filled in (lets agentdeck resume exactly) |
| `resume` / `continue` / `picker` | args to resume session `{sid}` / continue the latest / open its picker |
| `auto` / `yolo` / `ask` | extra args for those autonomy modes |
| `working` / `ask` | regexes on the visible screen for the `working` / `needs you` lights |
| `about` | description shown in `/agents` |

Personal tmux tweaks (colours, keys) go in `~/.config/agentdeck/tmux.conf`.

## Troubleshooting

**A status light is wrong for some AI.** agentdeck reads each pane's screen. If
an AI's wording differs from the defaults (`esc to interrupt`, `Do you want to…`),
set `working` / `ask` patterns for it in `agents.json`.

**Alt shortcuts do nothing.** See the macOS note under [Mouse & keyboard](#mouse--keyboard);
`Ctrl-b g` / `Ctrl-b n` always work.

**`local` agent errors immediately.** Check the server is up
(`curl $AGENTDECK_LOCAL_URL`), that the model is pulled, and that Ollama is
0.14 or newer. Claude Code does not fall back to the cloud when `ANTHROPIC_BASE_URL` is set.

**I closed an agent by accident.** `/chats` reopens a Claude or Codex conversation.
(`/restore` brings back whole decks, not one agent you `/kill`ed.)

**`/restore` skipped an agent.** Its folder or AI is missing. It stays in the
saved deck, so fix that and `/restore` again.

**An agent exited.** Its pane drops to a shell in the same folder. Run
`claude --continue` (or the AI's own resume command) there, or `/kill` the pane.

**Something looks stuck.** `/layout` re-tiles; `agentdeck exit && agentdeck restore`
restarts the deck and brings every agent back.

## How it works

agentdeck is a single Python script (standard library only) that drives tmux on
a private socket. Each agent is a tmux pane running the real CLI. The bottom
pane runs the central prompt, which every ~0.8s reads each agent's visible
screen to update the status lights, and keeps the deck saved to disk. Agents
started by agentdeck get a known session ID where the CLI supports one, which is
what makes exact resume and `/handoff` transcripts possible.

### Regenerating the screenshots

The images in `docs/images/` are produced by `scripts/screenshots.py`. It runs a
real agentdeck session in a throwaway sandbox where the AIs are stand-ins
(`scripts/demo-agent.py`) and the chat history is made up, so nothing
private ends up in the repo. It needs tmux and Google Chrome:

```sh
python3 scripts/screenshots.py
```

### Tests

```sh
python3 -m unittest discover tests
```

They run a real deck on a private tmux socket with a stand-in agent, and never
touch your own deck or chats.

## License

MIT. See [LICENSE](LICENSE).
