"""The installer says what it would do before it does anything. Every run here has a throwaway HOME and, except the one that looks at
the link, --dry-run: never the real home, not even to read the help. What a run without --dry-run would answer is asked to lib/args.mjs, which writes nothing."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
NODE = shutil.which("node")
GIT = shutil.which("git")


@unittest.skipUnless(NODE and os.path.isfile(os.path.join(REPO, "installer", "install.mjs")), "node or the installer is not here")
class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.join(tmp.name, "home")
        self.repo = os.path.join(tmp.name, "repo")
        os.makedirs(os.path.join(self.home, ".claude"))
        os.makedirs(self.repo)
        shutil.copytree(os.path.join(REPO, "installer"), os.path.join(self.repo, "installer"))
        shutil.copy(os.path.join(REPO, "skillkit.json"), self.repo)

    def run_dry(self, *args, repo=None):
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "SystemRoot", "TEMP", "TMP", "COMSPEC", "PATHEXT")}
        env.update(HOME=self.home, USERPROFILE=self.home, LANG="it_IT.UTF-8", NO_COLOR="1")
        r = subprocess.run([NODE, os.path.join(repo or self.repo, "installer", "install.mjs"), *args, "--dry-run"], env=env, cwd=self.home,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=60)
        written = [os.path.join(d, f) for d, _, ff in os.walk(self.home) for f in ff]
        self.assertEqual(written, [os.path.join(d, f) for d, f in getattr(self, "given", [])], "a dry run wrote in the home")
        return r.returncode, r.stdout + r.stderr

    def ask(self, code):
        lib = "file://" + os.path.join(REPO, "installer", "lib", "args.mjs").replace(os.sep, "/")
        out = subprocess.run([NODE, "--input-type=module", "-e", "import {parse,needsYes} from %s; console.log(JSON.stringify(%s))" % (json.dumps(lib), code)],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_help_prints_the_usage_and_nothing_else(self):
        for a in (["--help"], ["-h"], ["help"], ["install", "--help"], ["update", "-h"], ["uninstall", "--help", "--yes"]):
            code, out = self.run_dry(*a)
            self.assertEqual(code, 0, (a, out))
            self.assertTrue(out.startswith("uso: node installer/install.mjs"), (a, out[:300]))
            self.assertNotIn("Rilevamento", out)

    def test_an_unknown_word_stops_before_anything(self):
        for a, word in ((["--halp"], "--halp"), (["instal"], "instal"), (["install", "update"], "update"), (["--hosts"], "--hosts"), (["/?"], "/?"), (["--yes=no"], "--yes=no")):
            code, out = self.run_dry(*a)
            self.assertEqual(code, 2, (a, out[:300]))
            self.assertIn(word, out)
            self.assertIn("Non ho toccato nulla", out)
            self.assertNotIn("Rilevamento", out)

    def test_without_a_terminal_a_real_run_needs_yes(self):
        code, out = self.run_dry("install", "--only", "none")
        self.assertEqual(code, 0, out)
        self.assertIn("aggiungi --yes", out)
        self.assertNotIn("aggiungi --yes", self.run_dry("install", "--only", "none", "--yes")[1])
        cases = self.ask("""[["install"],["update"],["uninstall"],["doctor","--fix"],["install","--json"],["install","--reuse"],["doctor"],["version"],["install","--yes"],
          ["update","-Quiet"],["install","--yes","--json","--hosts","claude","--reuse"],["update","--no-pull","--no-header","--yes","--json"]].map(a=>{const p=parse(a);return [p.error,needsYes(p.cmd,p.flags,false)]})""")
        self.assertEqual(cases, [[None, True]] * 6 + [[None, False]] * 6)
        self.assertEqual(self.ask("needsYes('install',{},true)"), False)

    def test_a_named_program_gets_its_link_before_its_first_start(self):
        for named in (True, False):
            home = os.path.join(os.path.dirname(self.home), "new-%s" % named)
            os.makedirs(home)
            env = {k: v for k, v in os.environ.items() if k in ("PATH", "SystemRoot", "TEMP", "TMP", "COMSPEC", "PATHEXT")}
            env.update(HOME=home, USERPROFILE=home, LANG="it_IT.UTF-8", NO_COLOR="1")
            r = subprocess.run([NODE, os.path.join(REPO, "installer", "install.mjs"), "--yes", "--only", "none", *(["--hosts", "claude"] if named else [])],
                               env=env, cwd=home, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=120)
            link = os.path.join(home, ".claude", "skills", "game-developer")
            said = [x for x in (r.stdout + r.stderr).splitlines() if "collegamenti" in x]
            self.assertEqual(os.path.isfile(os.path.join(link, "SKILL.md")), named, r.stdout + r.stderr)
            self.assertEqual(any("Claude Code " in x and "canonica" in x for x in said), named, said)

    def test_the_flags_of_the_old_launchers_still_work(self):
        f = self.ask("""parse(["-Quiet","-Hosts","claude,codex","-SkipModules=blenderMcp","-NoSelf"])""")
        self.assertIsNone(f["error"])
        self.assertEqual([f["flags"][k] for k in ("yes", "hosts", "skip", "no-pull")], [True, "claude,codex", "blenderMcp", True])

    @unittest.skipUnless(GIT, "git is not here")
    def test_a_dry_update_does_not_pull(self):
        g = lambda d, *a: subprocess.run([GIT, "-C", d, "-c", "user.name=t", "-c", "user.email=t", *a], check=True, capture_output=True, text=True).stdout.strip()
        g(self.repo, "init", "-q", "-b", "main"); g(self.repo, "add", "-A"); g(self.repo, "commit", "-qm", "a")
        copy = self.repo + "-copy"
        subprocess.run([GIT, "clone", "-q", self.repo, copy], check=True, capture_output=True)
        g(self.repo, "commit", "-qm", "b", "--allow-empty")
        before = g(copy, "rev-parse", "HEAD")
        code, out = self.run_dry("update", "--yes", "--only", "none", repo=copy)
        self.assertEqual((code, g(copy, "rev-parse", "HEAD")), (0, before), out)

    def test_updating_from_the_installed_skill_downloads_nothing_for_a_question(self):
        env = dict(PATH=self.home, HOME=self.home, USERPROFILE=self.home, SystemRoot=os.environ.get("SystemRoot", ""))   # no git on this PATH
        for a, code in ((["--help"], 0), (["--dry-run", "--yes"], 0), ([], 2)):
            r = subprocess.run([NODE, os.path.join(REPO, "game-developer", "scripts", "update.mjs"), *a], env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual((r.returncode, os.listdir(self.home)), (code, [".claude"]), (a, r.stderr))
            self.assertIn("Nothing was touched", r.stderr)

    def test_uninstall_says_which_skills_it_leaves(self):
        state = os.path.join(self.home, ".agents", "skillkit")
        os.makedirs(state)
        self.given = [(state, "designer.json"), (state, "game-developer.json")]
        none = {"skills": [], "links": [], "commands": [], "mcp": [], "repos": []}
        for name, comps in (("game-developer", ["designer"]), ("designer", [])):
            with open(os.path.join(state, name + ".json"), "w", encoding="utf-8") as f:
                json.dump({"id": name, "name": name, "repo": self.repo, "components": comps, "created": none}, f)
        code, out = self.run_dry("uninstall", "--yes")
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"designer.*resta installata")


if __name__ == "__main__":
    unittest.main()
