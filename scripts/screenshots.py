#!/usr/bin/env python3
"""Regenerate the README screenshots in docs/images/.

Runs a real agentdeck session inside a throwaway sandbox (its own HOME, tmux
socket, chat history, and `claude`/`codex` commands that are really
scripts/demo-agent.py), drives it through each feature, captures the terminal
with colours, and renders PNGs with headless Chrome. Nothing touches your real
decks, chats or tmux.

    python3 scripts/screenshots.py            # needs tmux + Google Chrome
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OUT = os.path.join(REPO, "docs", "images")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
COLS, ROWS = 160, 50
DECK, DRV = "agentdeck-demo", "agentdeck-demo-drv"

# ── sandbox ──────────────────────────────────────────────────────────────────

SB = os.path.realpath(tempfile.mkdtemp(prefix="agentdeck-demo-"))
HOME = os.path.join(SB, "home")
BIN = os.path.join(SB, "bin")
ENV = {
    "HOME": HOME, "SHELL": "/bin/bash", "TERM": "xterm-256color", "LANG": "en_US.UTF-8",
    "PATH": BIN + ":" + os.environ["PATH"], "AGENTDECK_SOCKET": DECK, "AGENTDECK_NOTIFY": "0", "AGENTDECK_CONTROL_HEIGHT": "13",
    "CODEX_HOME": os.path.join(HOME, ".codex"), "BASH_SILENCE_DEPRECATION_WARNING": "1",
}


def setup():
    for d in ("api", "web", "docs", "tests"):
        os.makedirs(os.path.join(HOME, "code", d))
    os.makedirs(BIN)
    demo = os.path.join(REPO, "scripts", "demo-agent.py")
    for name, extra in (("claude", ""), ("codex", " --codex"), ("gemini", " --kind gemini"),
                        ("grok", " --kind grok")):
        p = os.path.join(BIN, name)
        with open(p, "w") as f:
            f.write(f"#!/bin/sh\nexec {sys.executable} {demo}{extra} \"$@\"\n")
        os.chmod(p, 0o755)
    os.symlink(os.path.join(REPO, "agentdeck"), os.path.join(BIN, "agentdeck"))
    with open(os.path.join(HOME, ".bashrc"), "w") as f:
        f.write("PS1='\\[\\e[32m\\]~/code\\[\\e[0m\\] $ '\n")
    fake_chats()


def fake_chats():
    now = time.time()
    claude = [
        ("api", "Fix login 500 on plus emails", "add a regression test for plus-sign emails", 0.2),
        ("web", "Login page: show inline errors", "show the API error inline instead of a toast", 0.4),
        ("api", "Rate-limit password resets", "limit resets to 5 per hour per account", 26),
        ("tests", "Flaky checkout test", "the checkout e2e test is flaky on CI", 50),
        ("web", "Dark mode for settings page", "use the theme tokens instead of hex colours", 75),
        ("docs", "Write the v2 migration guide", "add a section on the new config format", 120),
        ("api", "Postgres connection pool tuning", "why do we hit max connections at 9am?", 170),
        ("web", "Bundle size regression", "find what added 300kb to the main chunk", 240),
    ]
    for folder, title, last, hours in claude:
        cwd = os.path.join(HOME, "code", folder)
        proj = os.path.join(HOME, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", cwd))
        os.makedirs(proj, exist_ok=True)
        sid = str(uuid.uuid4())
        path = os.path.join(proj, sid + ".jsonl")
        with open(path, "w") as f:
            for e in ({"type": "user", "cwd": cwd, "sessionId": sid, "message": {"role": "user", "content": last}},
                      {"type": "ai-title", "aiTitle": title, "sessionId": sid},
                      {"type": "last-prompt", "lastPrompt": last, "sessionId": sid}):
                f.write(json.dumps(e) + "\n")
        os.utime(path, (now - hours * 3600, now - hours * 3600))
    codex = [("tests", "Speed up the CI test matrix", 30), ("api", "Migrate auth to OAuth 2.1", 96),
             ("docs", "Generate API reference from OpenAPI", 200)]
    idx = []
    for folder, title, hours in codex:
        sid = str(uuid.uuid4())
        d = os.path.join(HOME, ".codex", "sessions", "2026", "12", "18")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"rollout-2026-12-18T10-00-00-{sid}.jsonl")
        with open(path, "w") as f:
            f.write(json.dumps({"type": "session_meta", "payload": {"id": sid, "cwd": os.path.join(HOME, "code", folder)}}) + "\n")
            f.write(json.dumps({"type": "response_item", "payload": {"role": "user", "type": "message",
                                "content": [{"type": "input_text", "text": title.lower()}]}}) + "\n")
        os.utime(path, (now - hours * 3600, now - hours * 3600))
        idx.append({"id": sid, "thread_name": title, "updated_at": ""})
    with open(os.path.join(HOME, ".codex", "session_index.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(i) for i in idx) + "\n")
    # an older saved deck, for /restore
    decks = os.path.join(HOME, ".agentdeck", "decks")
    os.makedirs(decks)
    with open(os.path.join(decks, "20261219-091500-1.json"), "w") as f:
        json.dump({"id": "20261219-091500-1", "saved_at": now - 2 * 86400, "agents": [
            {"name": "billing", "dir": os.path.join(HOME, "code", "api"), "session": "", "kind": "claude"},
            {"name": "landing", "dir": os.path.join(HOME, "code", "web"), "session": "", "kind": "codex"}]}, f)


# ── driving tmux ─────────────────────────────────────────────────────────────


def sh(*args, env=None, check=False):
    return subprocess.run(args, env={**os.environ, **ENV, **(env or {})}, capture_output=True, text=True, check=check).stdout


def deck(*args):
    return sh("tmux", "-L", DECK, *args)


def drv(*args):
    return sh("tmux", "-L", DRV, "-f", "/dev/null", *args)


def control():
    for line in deck("list-panes", "-t", "deck:0", "-F", "#{pane_id} #{@role}").splitlines():
        pid, _, role = line.partition(" ")
        if role == "control":
            return pid


def type_prompt(text, enter=True, pause=1.2):
    c = control()
    deck("send-keys", "-t", c, "-l", text)
    if enter:
        time.sleep(0.1)
        deck("send-keys", "-t", c, "Enter")
    time.sleep(pause)


def type_shell(text, pause=1.5):
    drv("send-keys", "-t", "shot", "-l", text)
    drv("send-keys", "-t", "shot", "Enter")
    time.sleep(pause)


def capture():
    return drv("capture-pane", "-e", "-p", "-t", "shot")


# ── ANSI → HTML → PNG ────────────────────────────────────────────────────────

BG, FG = "#1b1e24", "#c9ced6"
BASE16 = ["#3b4048", "#e06c75", "#98c379", "#e5c07b", "#61afef", "#c678dd", "#56b6c2", "#abb2bf",
          "#5c6370", "#ef8a92", "#b0d98f", "#f0cf8c", "#82c0f5", "#d39be6", "#71ccd6", "#e8eaed"]


def color256(n):
    if n < 16:
        return BASE16[n]
    if n < 232:
        n -= 16
        lv = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (lv[n // 36], lv[(n // 6) % 6], lv[n % 6])
    g = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (g, g, g)


SGR = re.compile(r"\x1b\[([0-9;:]*)m")
OTHER = re.compile(r"\x1b(\[[0-9;?]*[A-Za-ln-z]|\][^\x07]*\x07|[()][A-Z0-9])")


def ansi_line_to_html(line, st):
    out, pos = [], 0
    line = OTHER.sub("", line)

    def emit(text):
        if not text:
            return
        fg, bg = st.get("fg"), st.get("bg")
        if st.get("rev"):
            fg, bg = bg or BG, fg or FG
        css = []
        if fg:
            css.append(f"color:{fg}")
        if bg:
            css.append(f"background:{bg}")
        if st.get("bold"):
            css.append("font-weight:700")
        if st.get("dim"):
            css.append("opacity:.6")
        if st.get("it"):
            css.append("font-style:italic")
        if st.get("ul"):
            css.append("text-decoration:underline")
        style = ";".join(css)
        buf = []
        for ch in text:
            if ord(ch) < 128:
                buf.append(html.escape(ch))
            else:  # pin every non-ASCII glyph to one cell so columns stay aligned
                cls = "c b" if 0x2500 <= ord(ch) <= 0x259F else "c"
                buf.append(f'<span class="{cls}">{html.escape(ch)}</span>')
        out.append(f'<span style="{style}">{"".join(buf)}</span>' if style else "".join(buf))

    for m in SGR.finditer(line):
        emit(line[pos:m.start()])
        pos = m.end()
        codes = [int(x) if x.isdigit() else 0 for x in re.split("[;:]", m.group(1) or "0")]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                st.clear()
            elif c == 1:
                st["bold"] = True
            elif c == 2:
                st["dim"] = True
            elif c == 3:
                st["it"] = True
            elif c == 4:
                st["ul"] = True
            elif c == 7:
                st["rev"] = True
            elif c == 22:
                st.pop("bold", None)
                st.pop("dim", None)
            elif c == 23:
                st.pop("it", None)
            elif c == 24:
                st.pop("ul", None)
            elif c == 27:
                st.pop("rev", None)
            elif 30 <= c <= 37:
                st["fg"] = BASE16[c - 30]
            elif 90 <= c <= 97:
                st["fg"] = BASE16[c - 90 + 8]
            elif 40 <= c <= 47:
                st["bg"] = BASE16[c - 40]
            elif 100 <= c <= 107:
                st["bg"] = BASE16[c - 100 + 8]
            elif c == 39:
                st.pop("fg", None)
            elif c == 49:
                st.pop("bg", None)
            elif c in (38, 48) and i + 1 < len(codes):
                key = "fg" if c == 38 else "bg"
                if codes[i + 1] == 5 and i + 2 < len(codes):
                    st[key] = color256(codes[i + 2])
                    i += 2
                elif codes[i + 1] == 2 and i + 4 < len(codes):
                    st[key] = "#%02x%02x%02x" % tuple(codes[i + 2:i + 5])
                    i += 4
            i += 1
    emit(line[pos:])
    return "".join(out)


def prompt_rows(text):
    """Crop from the central prompt's top border down to the status line."""
    lines = text.split("\n")
    top = max(i for i, l in enumerate(lines) if "PROMPT" in l)
    return (top, ROWS)


def render(name, text, rows=None, title="agentdeck"):
    lines = text.split("\n")[:ROWS]
    lines += [""] * (ROWS - len(lines))
    if rows == "prompt":
        rows = prompt_rows(text)
    if rows:
        lines = lines[rows[0]:rows[1]]
    st, body = {}, []
    for l in lines:
        body.append(ansi_line_to_html(l, st) or " ")
    fs, lh = 14, 1.32
    ch = fs * 0.6021  # Menlo advance width
    w = int(COLS * ch + 2 * 22) + 2
    h = int(len(lines) * fs * lh + 2 * 16 + 34) + 2
    page = f"""<!doctype html><meta charset=utf-8><style>
html,body{{margin:0;background:{BG};}}
.win{{width:{w}px;height:{h}px;background:{BG};box-sizing:border-box;}}
.bar{{height:34px;display:flex;align-items:center;gap:8px;padding:0 14px;background:#22262d;
      font:600 13px -apple-system,Helvetica,sans-serif;color:#8b929c;position:relative}}
.dot{{width:12px;height:12px;border-radius:50%}}
.t{{position:absolute;left:0;right:0;text-align:center;pointer-events:none}}
pre{{margin:0;padding:16px 22px;font:{fs}px/{lh} Menlo,monospace;color:{FG};white-space:pre}}
.c{{display:inline-block;width:1ch;text-align:center;overflow:visible}}
.b{{transform:scaleY({lh + 0.05})}}
</style><div class=win><div class=bar><span class=dot style="background:#ff5f57"></span>
<span class=dot style="background:#febc2e"></span><span class=dot style="background:#28c840"></span>
<span class=t>{html.escape(title)}</span></div><pre>{chr(10).join(body)}</pre></div>"""
    src = os.path.join(SB, name + ".html")
    with open(src, "w") as f:
        f.write(page)
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, name + ".png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size={w},{h}",
                    f"--screenshot={dst}", "file://" + src],
                   capture_output=True, check=True)
    print("wrote", os.path.relpath(dst, REPO))


# ── the tour ─────────────────────────────────────────────────────────────────


def main():
    if not os.path.exists(CHROME):
        sys.exit("needs Google Chrome (set CHROME=/path/to/chrome)")
    setup()
    try:
        drv("new-session", "-d", "-s", "shot", "-x", str(COLS), "-y", str(ROWS),
            "env", *[f"{k}={v}" for k, v in ENV.items()], "bash", "--rcfile", os.path.join(HOME, ".bashrc"), "-i")
        drv("set", "-g", "status", "off")
        drv("set", "-g", "default-terminal", "tmux-256color")
        drv("set", "-as", "terminal-features", ",*:RGB")
        time.sleep(0.8)

        # 1. overview — four agents in different states
        type_shell("clear; agentdeck api=~/code/api web=~/code/web -a codex docs=~/code/docs -a claude tests=~/code/tests", 9)
        type_prompt("@web 1", enter=False, pause=1.5)
        render("overview", capture(), title="agentdeck — 4 agents")
        deck("send-keys", "-t", control(), "C-u")
        time.sleep(0.5)

        # 2. the central prompt — targets & delegation
        type_prompt("@web 1", pause=6)
        type_prompt("@docs")
        type_prompt("also add a short FAQ at the end", pause=1.5)
        type_prompt("@api @tests rebase on main when you're done", pause=1.5)
        type_prompt("/ls", pause=1.5)
        render("prompt", capture(), rows="prompt", title="agentdeck — central prompt")

        type_prompt("@api @", enter=False)
        shot = capture()
        render("mentions", shot, rows=(ROWS - 5, ROWS), title="agentdeck — @mentions")
        deck("send-keys", "-t", control(), "C-u")
        time.sleep(0.5)
        type_prompt("/handoff ", enter=False)
        shot = capture()
        render("helper", shot, rows=(ROWS - 5, ROWS), title="agentdeck — command helper")
        deck("send-keys", "-t", control(), "C-u")
        time.sleep(0.5)

        # 3. mixing agents & handoff
        type_prompt("/agents", pause=1.2)
        shot = capture()
        render("agents", shot, rows=(prompt_rows(shot)[0], ROWS - 1), title="agentdeck — /agents")
        type_prompt("/handoff tests gemini :: mock Stripe's ready event instead of waiting on it", pause=5)
        render("handoff", capture(), title="agentdeck — /handoff tests gemini")

        # 4. chats browser
        type_prompt("/chats", pause=2.5)
        render("chats", capture(), title="agentdeck — /chats")
        drv("send-keys", "-t", "shot", "Escape")
        time.sleep(1)

        # 5. fresh deck + restore
        type_prompt("/fresh", pause=1)
        type_prompt("/fresh", pause=2)
        type_prompt("/restore", pause=1.5)
        render("restore", capture(), rows=(ROWS - 13, ROWS), title="agentdeck — /fresh and /restore")

        # 6. starting while a deck is running in the background
        type_prompt("/restore 1", pause=3)
        deck("detach-client")
        time.sleep(1)
        type_shell("clear; agentdeck", 2)
        render("start-question", capture(), rows=(0, 8), title="Terminal")
        type_shell("q", 1)
    finally:
        deck("kill-server")
        drv("kill-server")
        if not os.environ.get("KEEP"):
            shutil.rmtree(SB, ignore_errors=True)


if __name__ == "__main__":
    main()
