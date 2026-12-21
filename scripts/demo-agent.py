#!/usr/bin/env python3
"""A stand-in coding agent used only to produce agentdeck's README screenshots.

It draws a plausible agent screen for the folder it runs in (api, web, docs,
tests…), sets a pane title, reacts to prompts typed into it, and uses the same
on-screen cues real agents do ("esc to interrupt", "Do you want to…"), so
agentdeck's status lights behave exactly as they would with real agents.

    demo-agent.py [--codex] [--kind NAME] [args the real CLI would get…]
"""
import os
import select
import shutil
import textwrap
import sys
import time

CODEX = "--codex" in sys.argv
ARGV = sys.argv[1:]
KIND = ARGV[ARGV.index("--kind") + 1] if "--kind" in ARGV else ("codex" if CODEX else "claude")
ARGS = [a for i, a in enumerate(ARGV) if a not in ("--codex", "--kind") and (i == 0 or ARGV[i - 1] != "--kind")]
FOLDER = os.path.basename(os.getcwd())

R, B, D, I = "\033[0m", "\033[1m", "\033[2m", "\033[3m"
ORANGE, GREEN, RED, CYAN, GREY, MAG = "\033[38;5;173m", "\033[32m", "\033[31m", "\033[36m", "\033[90m", "\033[35m"


def W():
    return shutil.get_terminal_size((80, 24)).columns


def title(t):
    sys.stdout.write(f"\033]2;{t}\007")


def prompt_box():
    w = W()
    if CODEX:
        return ["", f"{B}›{R} {D}Ask Codex to do anything{R}", "", f"{GREY}  ⏎ send   ⌃J newline   ⌃C quit{R}"]
    return [f"{GREY}{'─' * w}{R}", f"{B}>{R} ", f"{GREY}{'─' * w}{R}", f"{GREY}  ⏵⏵ accept edits on (shift+tab to cycle){R}"]


class Screen:
    def __init__(self):
        self.lines, self.status, self.menu = [], None, None

    def add(self, *ls):
        self.lines += ls
        self.draw()

    def draw(self):
        h = shutil.get_terminal_size((80, 24)).lines
        tail = []
        if self.menu:
            tail += self.menu
        if self.status:  # real agents truncate their spinner line rather than wrap it
            tail += ["", self.status]
        tail += [""] + ([] if self.menu else prompt_box())
        body = self.lines[-max(1, h - len(tail) - 1):]
        sys.stdout.write("\033[H\033[2J" + "\n".join(body + tail))
        sys.stdout.flush()


S = Screen()


def header():
    if CODEX:
        S.lines += [f"{GREY}╭───────────────────────────────────────╮{R}",
                    f"{GREY}│{R} {B}>_ codex{R} {D}(demo){R}                        {GREY}│{R}",
                    f"{GREY}│{R} {D}directory: ~/code/{FOLDER}{R}" + " " * max(1, 20 - len(FOLDER)) + f"{GREY}│{R}",
                    f"{GREY}╰───────────────────────────────────────╯{R}", ""]
    else:
        S.lines += [f"{ORANGE}✻{R} {B}{KIND}{R} {D}(demo agent) · ~/code/{FOLDER}{R}", ""]


def you(text):
    if CODEX:
        S.add(f"{B}›{R} {text}", "")
    else:
        S.add(f"{GREY}>{R} {text}", "")


def tool(name, arg, result):
    if CODEX:
        S.add(f"{GREY}•{R} {B}{name}{R} {arg}", f"  {GREY}└ {result}{R}")
    else:
        S.add(f"{GREEN}⏺{R} {B}{name}{R}({arg})", f"  {GREY}⎿  {result}{R}")


def say(text):
    lines = textwrap.wrap(text, max(20, W() - 4)) or [""]
    S.add(f"{'•' if CODEX else '⏺'} {lines[0]}", *[f"  {l}" for l in lines[1:]], "")


def working(label, secs):
    t0 = time.time()
    while time.time() - t0 < secs:
        n = int(time.time() - t0) + 1
        hint = f"({n}s · esc to interrupt)"
        room = max(10, W() - len(hint) - 4)
        label = label if len(label) <= room else label[:room - 1] + "…"
        S.status = (f"{GREY}• {R}{B}Working{R} {GREY}({n}s • esc to interrupt){R}" if CODEX
                    else f"{ORANGE}✶ {label}… {R}{GREY}{hint}{R}")
        S.draw()
        if wait_input(1):
            break
    S.status = None
    S.draw()


PENDING = []


def wait_input(timeout):
    r, _, _ = select.select([sys.stdin], [], [], timeout)
    if r:
        line = sys.stdin.readline()
        if line:
            PENDING.append(line.rstrip("\n"))
            return True
    return False


def ask_edit(path, minus, plus):
    S.add(f"{GREEN}⏺{R} {B}Update{R}({path})")
    S.menu = [f"{GREY}╭{'─' * (W() - 2)}╮{R}",
              f"  {B}Edit file{R}  {path}",
              f"  {RED}- {minus}{R}",
              f"  {GREEN}+ {plus}{R}",
              "",
              f"  Do you want to make this edit to {B}{os.path.basename(path)}{R}?",
              f"  {CYAN}❯ 1. Yes{R}",
              "    2. Yes, allow all edits during this session",
              "    3. No, and tell the agent what to do differently",
              f"{GREY}╰{'─' * (W() - 2)}╯{R}"]
    S.draw()
    while True:
        if PENDING or wait_input(1):
            ans = PENDING.pop(0).strip()
            S.menu = None
            if ans.startswith("3"):
                say("Okay — leaving Login.tsx unchanged. What would you like instead?")
                return False
            S.add(f"  {GREY}⎿  Updated {path} with 1 addition and 1 removal{R}", "")
            return True


# ── scenarios, keyed by folder ───────────────────────────────────────────────


def scenario_api():
    title("✳ Fix login 500 on plus emails")
    you("fix ticket 1423: login returns 500 when the email has a plus sign")
    tool("Read", "src/auth/login.py", "Read 142 lines")
    tool("Grep", '"normalize_email"', "Found 3 matches")
    say("The 500 comes from normalize_email() — it splits on '+' and indexes past the end "
        "when the local part is empty. I'll guard that case and add a regression test.")
    tool("Update", "src/auth/login.py", "Updated src/auth/login.py with 4 additions and 2 removals")
    tool("Bash", "pytest tests/auth -q", "Running…")
    working("Running auth tests", 10_000)


def scenario_web():
    title("✳ Login page: show inline errors")
    you("on the login page, show the API error inline instead of a toast")
    tool("Read", "src/pages/Login.tsx", "Read 88 lines")
    say("I'll render the error under the password field and drop the toast call.")
    working("Editing", 3)
    if ask_edit("src/pages/Login.tsx", "toast.error(err.message)", "setError(err.message)"):
        working("Running type check", 4)
        say("Done — errors now appear inline under the field. `npm run typecheck` passes.")
    idle()


def scenario_docs():
    title("Update README for /chats")
    you("update the README for the new /chats command")
    tool("Explored", "README.md, docs/", "2 files")
    working("Working", 4)
    tool("Edited", "README.md (+42 -6)", "added 'Browsing chats' section")
    S.add(f"{GREY}─ Worked for 1m 12s ─{R}", "")
    say("Added a “Browsing chats” section with usage, keys and a screenshot placeholder.")
    idle()


def scenario_tests():
    title("✳ Flaky checkout test")
    you("the checkout e2e test is flaky on CI — find out why and fix it")
    tool("Bash", "npx playwright test checkout --repeat-each 20", "3 failed, 17 passed")
    say("Failures all time out waiting for #pay — the button renders before the Stripe "
        "iframe is ready. Trying a wait on the iframe's ready event.")
    tool("Update", "e2e/checkout.spec.ts", "Updated e2e/checkout.spec.ts with 6 additions")
    tool("Bash", "npx playwright test checkout --repeat-each 50", "Running…")
    working("Re-running 50×", 10_000)


def scenario_handoff(brief):
    title("Take over: flaky checkout test")
    home = os.path.expanduser("~")
    brief = brief.replace(os.path.realpath(home), "~").replace(home, "~")
    short = brief if len(brief) < 150 else brief[:147] + "…"
    you(short)
    tool("Read", "~/.agentdeck/handoffs/…-tests-claude-to-gemini.md", "previous agent's conversation")
    tool("Ran", "git diff --stat", "e2e/checkout.spec.ts | 6 ++++++")
    say("Picking up from the previous agent: the iframe wait helps but 2/50 still fail. "
        "Next I'll mock Stripe's ready event in the test fixture instead of waiting on it.")
    working("Working", 10_000)


def idle():
    while True:
        if PENDING or wait_input(1):
            line = PENDING.pop(0)
            if not line.strip():
                continue
            you(line)
            working("Thinking", 5)
            say("Done.")


def main():
    time.sleep(1.5)  # let agentdeck finish laying out panes before wrapping text
    header()
    brief = next((a for a in ARGS if " " in a), "")
    if brief.startswith("You are taking over"):
        scenario_handoff(brief)
    else:
        {"api": scenario_api, "web": scenario_web, "docs": scenario_docs,
         "tests": scenario_tests}.get(FOLDER, lambda: (title("demo"), S.draw()))()
    idle()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
