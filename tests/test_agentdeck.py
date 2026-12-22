"""End-to-end tests: a real deck on a private tmux socket, with a stand-in agent.

    python3 -m unittest discover tests

Never touches your own deck, ~/.agentdeck or ~/.claude.
"""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "agentdeck")
TMP = os.path.realpath(tempfile.mkdtemp(prefix="agentdeck-test-"))

# Records every line it is sent in ./got.txt. A `menu` file in its folder makes it
# show a permission prompt; a `quit` file makes it exit straight away.
FAKE = r"""
import os, sys
open("args.txt", "w").write("\n".join(sys.argv[1:]))
if os.path.exists("quit"): sys.exit()
if os.path.exists("menu"): print("Do you want to proceed?\n \u276f 1. Yes\n   2. No\n\n Esc to cancel", flush=True)
else: print("Would you like to see more? Just ask.\n> ", flush=True)
for line in sys.stdin:
    open("got.txt", "a").write(line)
"""

os.environ.update({
    "AGENTDECK_SOCKET": f"agentdeck-test-{os.getpid()}",
    "AGENTDECK_HOME": os.path.join(TMP, "home"),
    "AGENTDECK_CLAUDE": f"{sys.executable} {TMP}/fake.py",
    "AGENTDECK_NO_ATTACH": "1", "AGENTDECK_NOTIFY": "0", "AGENTDECK_AUTONOMY": "auto",
    "CLAUDE_CONFIG_DIR": os.path.join(TMP, "claude"), "CODEX_HOME": os.path.join(TMP, "codex"),
    "HOME": TMP, "SHELL": "/bin/sh",
})
for var in ("AGENTDECK_AGENT", "TMUX", "TMUX_PANE"):
    os.environ.pop(var, None)
with open(os.path.join(TMP, "fake.py"), "w") as f:
    f.write(FAKE)

loader = importlib.machinery.SourceFileLoader("agentdeck", SCRIPT)
sys.dont_write_bytecode = True
ad = importlib.util.module_from_spec(importlib.util.spec_from_loader("agentdeck", loader))
loader.exec_module(ad)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def wait(cond, secs=8):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.1)
    return False


def read(*path):
    try:
        with open(os.path.join(TMP, *path)) as f:
            return f.read()
    except OSError:
        return ""


class DeckTest(unittest.TestCase):
    def setUp(self):
        for d in ("home", "w"):
            shutil.rmtree(os.path.join(TMP, d), ignore_errors=True)
        ad.start([])
        self.console = ad.Console()
        self.out = []
        self.console.emit = self.out.append

    def tearDown(self):
        ad.tmux("kill-server")
        wait(lambda: not ad.running())

    def agent(self, name, flag=None):
        d = os.path.join(TMP, "w", name)
        os.makedirs(d)
        if flag:
            open(os.path.join(d, flag), "w").close()
        ad.add_agent(name, d)
        self.assertTrue(wait(lambda: os.path.exists(os.path.join(d, "args.txt"))))
        time.sleep(0.3)
        return d

    def pane(self, name):
        return next(p for p in ad.agents() if p["@agent_name"] == name)

    def got(self, name):
        return read("w", name, "got.txt")

    # sending

    def test_send_reaches_agent(self):
        self.agent("a")
        self.console.run("@a hello 'there' $HOME")
        self.assertTrue(wait(lambda: self.got("a").startswith("hello 'there' $HOME")), self.got("a"))

    def test_prose_question_does_not_block_messages(self):
        self.agent("a")  # its screen says "Would you like to…" but shows no menu
        self.console.run("@a yes please, show me")
        self.assertTrue(wait(lambda: "yes please" in self.got("a")))

    def test_message_never_answers_a_permission_menu(self):
        self.agent("a", "menu")
        self.agent("b")
        self.console.run("@all pull main first")
        self.assertTrue(wait(lambda: "pull main" in self.got("b")))
        self.assertEqual(self.got("a"), "")
        self.assertTrue(any("a" in o and "waiting" in o for o in self.out), self.out)
        self.console.run("@a 1")
        self.assertTrue(wait(lambda: self.got("a") == "1\n"))

    def test_message_never_runs_in_an_exited_agents_shell(self):
        d = self.agent("a", "quit")
        ad.tmux("set-option", "-p", "-t", self.pane("a")["pane_id"], "@started", "0")
        self.assertTrue(wait(lambda: ad.detect(self.pane("a")) == "exited"))
        self.console.run("@a touch pwned")
        time.sleep(1)
        self.assertFalse(os.path.exists(os.path.join(d, "pwned")))

    def test_menu_detection(self):
        for screen, expected in {
            "Do you want to proceed?\n ❯ 1. Yes\n   2. No\n\n Esc to cancel · Tab to amend": True,
            "Which one?\n❯ 1. Postgres\n  2. SQLite\nEnter to select · Esc to cancel": True,
            "Trust this folder?\n ❯ No, exit\n   Yes, I trust this folder\n enter to confirm · esc to cancel": True,
            "› 1. Yes, proceed (y)\n  2. No (esc)": True,
            "│ ● 1. Yes, allow once\n│   2. No": True,
            "❯ 1. fix login\n  2. add tests\n\n● Done.\n────\n❯ \n────": False,
            "● Two options:\n  1. this\n  2. that\n❯ \n": False,
            "": False,
        }.items():
            self.assertEqual(bool(ad.menu_open(screen)), expected, screen)

    def test_menu_with_esc_to_cancel_footer_needs_you(self):
        self.agent("a", "menu")
        self.assertEqual(ad.detect(self.pane("a")), "needs you")

    # addressing

    def test_numbers_match_the_borders_after_a_kill(self):
        for n in ("a", "b", "c"):
            self.agent(n)
        self.console.run("/kill a")
        for p in ad.agents():
            self.assertEqual(ad.resolve(p["@agent_idx"])["@agent_name"], p["@agent_name"])

    def test_bare_kill_closes_nothing(self):
        self.agent("a")
        with self.assertRaises(RuntimeError):
            self.console.run("/kill")
        self.assertEqual(len(ad.agents()), 1)

    # names, colours, helper

    def test_agent_is_told_its_name_once_and_again_after_a_rename(self):
        self.agent("a")
        self.console.run("@a one")
        self.console.run("@a two")
        self.console.run("/rename a backend")
        self.console.run("@backend /status")
        self.console.run("@backend three")
        self.assertTrue(wait(lambda: self.got("a").count("\n") == 4), self.got("a"))
        one, two, cmd, three = self.got("a").splitlines()
        self.assertIn('"a"', one)
        self.assertEqual((two, cmd), ("two", "/status"))
        self.assertIn('"backend"', three)

    def test_rename_rules(self):
        self.agent("a")
        self.agent("b")
        with self.assertRaises(RuntimeError):
            self.console.run("/rename a b")
        self.console.run("/rename b 7")  # @7 would mean agent number 7
        self.assertEqual([p["@agent_name"] for p in ad.agents()], ["a", "agent-7"])

    def test_agents_get_distinct_colours(self):
        for n in ("a", "b", "c"):
            self.agent(n)
        self.assertEqual(len({p["@color"] for p in ad.agents()}), 3)

    def test_typing_a_mention_colours_it_and_lights_the_pane(self):
        self.agent("api")
        self.agent("web")
        ctl, web = ad.control_pane()["pane_id"], self.pane("web")
        time.sleep(1.5)  # let the console notice the agents
        ad.tmux("send-keys", "-t", ctl, "-l", "@web hi")
        self.assertTrue(wait(lambda: f"38;5;{web['@color']}mweb" in ad.tmux("capture-pane", "-e", "-p", "-t", ctl)),
                        ad.tmux("capture-pane", "-e", "-p", "-t", ctl))
        lit = lambda: ad.tmux("list-panes", "-t", "deck:0", "-F", "#{@agent_name}#{@mention}").split()
        self.assertTrue(wait(lambda: "web1" in lit() and "api" in lit()), lit())
        ad.tmux("send-keys", "-t", ctl, "Enter")
        self.assertTrue(wait(lambda: self.got("web").startswith("hi")))
        self.assertTrue(wait(lambda: "web" in lit()), lit())

    def test_prompt_shows_the_target_in_its_colour(self):
        self.agent("api")
        ctl, api = ad.control_pane()["pane_id"], self.pane("api")
        ad.tmux("send-keys", "-t", ctl, "Enter")
        last = lambda: ad.tmux("capture-pane", "-e", "-p", "-t", ctl).rstrip().splitlines()[-1]
        self.assertTrue(wait(lambda: f"38;5;{api['@color']}mapi" in last()), last())

    def test_helper(self):
        al = [{"@agent_name": "api", "@agent_idx": "1", "@color": "45"},
              {"@agent_name": "web", "@agent_idx": "2", "@color": "208"}]
        self.assertEqual(ad.hint("plain text", al), "")
        self.assertIn("/rename", ad.hint("/re", al))
        self.assertIn("/restore", ad.hint("/re", al))
        self.assertIn("[:: note]", ad.hint("/hando", al))
        self.assertIn("web", ad.hint("/kill ", al))
        self.assertIn("gemini", ad.hint("/new x . -a ", al))
        self.assertIn("no such command", ad.hint("/#(reboot)", al))
        self.assertNotIn("reboot", ad.hint("/#(reboot)", al))
        self.assertIn("@web", ad.hint("@api,w", al))
        self.assertNotIn("@api", ad.hint("@api,w", al))

    # teams

    def as_agent(self, name, *args):
        """Run the CLI the way an agent's own shell would."""
        env = {**os.environ, "TMUX": ad.tmux("display-message", "-p", "#{socket_path}") + ",1,0",
               "TMUX_PANE": self.pane(name)["pane_id"]}
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, cwd=TMP, env=env)

    def team(self):
        for n in ("a", "b", "c"):
            self.agent(n)
        self.console.run("/team a b :: ship login")
        self.assertTrue(wait(lambda: "ship login" in self.got("a") and "ship login" in self.got("b")))

    def test_team_briefs_members_and_delivers_with_sender(self):
        self.team()
        self.assertIn('"b"', self.got("a"))
        self.assertEqual(self.got("c"), "")
        self.console.tick()  # start following the mail
        r = self.as_agent("a", "send", "b", "the API\nreturns 422")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(wait(lambda: "[from a] the API returns 422\n" in self.got("b")))
        self.console.tick()
        self.assertTrue(any("returns 422" in o for o in self.out), self.out)

    def test_agents_can_only_message_teammates(self):
        self.team()
        self.assertIn("not a teammate", self.as_agent("a", "send", "c", "hi").stderr)
        self.assertIn("aren't in a team", self.as_agent("c", "send", "a", "hi").stderr)
        self.console.run("/team off")
        self.assertIn("aren't in a team", self.as_agent("a", "send", "b", "hi").stderr)

    def test_an_agent_cannot_answer_anothers_permission_menu(self):
        self.agent("a")
        self.agent("m", "menu")
        for n in ("a", "m"):
            ad.tmux("set-option", "-p", "-t", self.pane(n)["pane_id"], "@team", "t")
        self.assertNotEqual(self.as_agent("a", "send", "m", "1").returncode, 0)
        time.sleep(0.5)
        self.assertEqual(self.got("m"), "")

    def test_team_chatter_is_limited_until_the_user_speaks(self):
        self.team()
        ad.wopt("@chatter", str(ad.TEAM_LIMIT))
        self.assertIn("not sent", self.as_agent("a", "send", "b", "again").stderr)
        self.console.run("@a carry on")
        self.assertEqual(self.as_agent("a", "send", "b", "again").returncode, 0)

    def test_team_survives_restore(self):
        self.team()
        ad.clear_deck()
        ad.restore_deck(1)
        self.assertEqual([q["@agent_name"] for q in ad.teammates(self.pane("a"))], ["b"])

    # notifications

    def test_finish_reports_what_was_done_once_it_is_really_done(self):
        self.agent("a")
        p = self.pane("a")
        proj = os.path.join(TMP, "claude", "projects", "x")
        os.makedirs(proj, exist_ok=True)
        with open(os.path.join(proj, p["@session_id"] + ".jsonl"), "w") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                "message": {"content": [{"type": "text", "text": "**Fixed** the login bug.\n\nDetails"}]}}))
        states, sent = iter(["working", "idle", "working", "idle", "idle", "idle"]), []
        real = ad.detect, ad.notify
        ad.detect, ad.notify = lambda p: next(states), lambda *a, **k: sent.append(a)
        try:
            for i in range(6):
                self.console.tick()
                self.assertEqual(len(sent), 0 if i < 4 else 1, i)
        finally:
            ad.detect, ad.notify = real
        self.assertIn("a finished", sent[0][0])
        self.assertEqual(sent[0][1], "Fixed the login bug.")

    # saved decks

    def test_restore_keeps_agents_whose_folder_is_missing(self):
        self.agent("a")
        gone = self.agent("b")
        ad.clear_deck()
        os.rename(gone, gone + ".away")
        names, why = ad.restore_deck(1)
        self.assertEqual(names, ["a"])
        self.assertIn("no such directory", why[0])
        saved = [x["name"] for d in ad.saved_decks() for x in d["agents"]]
        self.assertEqual(saved, ["b"])

    def test_save_racing_with_shutdown_keeps_the_deck(self):
        self.agent("a")
        ad.save_deck()
        did, real = ad.deck_id(), ad.deck_id
        ad.tmux("kill-server")
        wait(lambda: not ad.running())
        ad.deck_id = lambda: did  # the watcher read the id just before the server died
        try:
            ad.save_deck()
        finally:
            ad.deck_id = real
        self.assertEqual(len(ad.saved_decks()), 1)

    def test_save_racing_with_fresh_keeps_every_agent(self):
        self.agent("a")
        self.agent("b")
        real = ad.tmux

        def racing(*args, **kw):  # the watcher saves right after each pane closes
            r = real(*args, **kw)
            if args[0] == "kill-pane":
                ad.save_deck()
            return r
        ad.tmux = racing
        try:
            ad.clear_deck()
        finally:
            ad.tmux = real
        self.assertEqual([len(d["agents"]) for d in ad.saved_decks()], [2])

    # command line

    def cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, cwd=TMP)

    def test_cli_add_passes_the_prompt_verbatim(self):
        d = os.path.join(TMP, "w", "x")
        os.makedirs(d)
        r = self.cli("add", "x", d, "::", "fix the bug, don't guess")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(wait(lambda: read("w", "x", "args.txt")))
        self.assertEqual(read("w", "x", "args.txt").splitlines()[-1].split("  (")[0], "fix the bug, don't guess")

    def test_cli_start_accepts_long_flags(self):
        d = os.path.join(TMP, "w", "x")
        os.makedirs(d)
        self.cli("--mode", "ask", "--agent=claude", d)
        self.assertEqual([(p["@agent_name"], p["@mode"]) for p in ad.agents()], [("x", "ask")])

    def test_broken_agents_json_is_reported_not_a_traceback(self):
        os.makedirs(os.path.join(TMP, "home"), exist_ok=True)
        with open(os.path.join(TMP, "home", "agents.json"), "w") as f:
            f.write('{ "default": "claude", }')
        r = self.cli("agents")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("agents.json", r.stderr)

    def test_saved_files_are_private(self):
        self.agent("a")
        ad.handoff(self.pane("a"), "claude")
        self.assertEqual(os.stat(ad.STATE).st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
