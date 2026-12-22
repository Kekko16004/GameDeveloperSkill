"""The folders the owner chose are used by every tool, not only by gds_paths.py."""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "..")
SKILL = os.path.join(S, "..")
sys.path.insert(0, S)
import gds_paths  # noqa: E402

PWSH = shutil.which("pwsh") or shutil.which("powershell")
KINDS = sorted(gds_paths.STANDARD)
LINE = re.compile(r"Assets[/\\]_?Game\b|Content[/\\]_?Game\b|/Game/_?Game\b")


def read(p):
    with open(p, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


class Folders(unittest.TestCase):
    def setUp(self):
        self.p = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.p, "ProjectSettings"))
        os.makedirs(os.path.join(self.p, "Assets"))
        os.makedirs(os.path.join(self.p, "Packages"))

    def tearDown(self):
        shutil.rmtree(self.p, ignore_errors=True)

    def ps(self, code):
        lib = os.path.join(S, "gds-folders.ps1")
        r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-Command", ". '%s'; %s" % (lib, code)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return [x.replace("\\", "/") for x in r.stdout.split()]

    def ps_all(self):
        return dict(zip(KINDS, self.ps("; ".join("Get-GdsFolder '%s' %s" % (self.p, k) for k in KINDS))))

    @unittest.skipUnless(PWSH, "no PowerShell here")
    def test_powershell_and_python_agree_on_the_owners_folders(self):
        gds_paths.set_content(self.p, "project", "unity", folders={"levels": "Assets/Mondo/Livelli", "materials": "Assets/Colori"})
        got = self.ps_all()
        for k in KINDS:
            want = os.path.relpath(gds_paths.content_dir(self.p, k), self.p).replace(os.sep, "/")
            self.assertEqual(got[k], want, k)
        self.assertEqual(got["levels"], "Assets/Mondo/Livelli")

    @unittest.skipUnless(PWSH, "no PowerShell here")
    def test_nothing_recorded_never_invents_a_game_folder(self):
        self.assertEqual(self.ps("Get-GdsContentRoot '%s'" % self.p), ["Assets"])
        self.assertFalse([v for v in self.ps_all().values() if "Game" in v])

    @unittest.skipUnless(PWSH, "no PowerShell here")
    def test_an_old_project_keeps_its_layout(self):
        os.makedirs(os.path.join(self.p, "Assets", "_Game"))
        got = self.ps_all()
        self.assertEqual((got["materials"], got["animations"], got["vfx"]),
                         ("Assets/_Game/Art/Materials", "Assets/_Game/Animation", "Assets/_Game/Prefabs/VFX"))

    @unittest.skipUnless(PWSH, "no PowerShell here")
    def test_the_unity_installer_writes_only_in_the_recorded_folders(self):
        with open(os.path.join(self.p, "Packages", "manifest.json"), "w") as f:
            f.write('{"dependencies": {}}')
        gds_paths.set_content(self.p, "project", "unity", folders={"scripts": "Assets/Codice", "materials": "Assets/Colori"})
        gds_paths.snapshot(self.p)
        r = subprocess.run([PWSH, "-NoProfile", "-NonInteractive", "-File", os.path.join(S, "install-gds-editor.ps1"), "-ProjectPath", self.p,
                            "-NoPipeline"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(os.listdir(os.path.join(self.p, "Assets"))), ["Animations", "Codice", "Colori", "Editor", "Settings", "VFX"])
        self.assertTrue(gds_paths.check(self.p)["ok"], gds_paths.check(self.p))

    def test_the_nucleon_tools_use_the_owners_folders(self):
        import ncli
        import nc_world
        with open(os.path.join(self.p, "project.ncproject"), "w") as f:
            f.write("return {}")
        gds_paths.set_content(self.p, "project", "nucleon", folders={"textures": "Content/Pelle", "meshes": "Content/Cose", "audio": "Content/Suoni"})
        self.assertEqual(list(ncli.import_groups(self.p, ["a.glb", "b.png", "c.ogg", "d.fbx"])), ["Content/Cose", "Content/Pelle", "Content/Suoni"])
        self.assertEqual(list(ncli.import_groups(self.p, ["a.glb"], "Content/X")), ["Content/X"])
        for f in ("nc_world.py", "nc_mat.py"):
            self.assertNotRegex(read(os.path.join(S, f)), r'"Content/(Levels|Models|Materials|Textures)', f)
        self.assertTrue(nc_world)

    def test_the_unity_tools_take_every_folder_from_one_place(self):
        """Only GDS_Common.cs names an old Game folder (to keep an old project), and nobody else builds a path from the content root."""
        for f in glob.glob(os.path.join(SKILL, "templates", "Editor", "**", "*.cs"), recursive=True):
            t = read(f)
            if os.path.basename(f) == "GDS_Common.cs":
                for kind in ("meshes", "prefabs", "materials", "animations", "vfx"):
                    self.assertIn('Folder("%s"' % kind, t)
                continue
            self.assertNotRegex(t, LINE, f)
            self.assertNotRegex(t, r'GameRoot \+ "', f)

    def test_no_guide_or_template_sends_a_worker_to_a_fixed_game_folder(self):
        ok = {"project-attach.md", "gdd-interview.md", "SKILL.md"}      # they explain what an old project keeps
        bad = []
        for f in [os.path.join(SKILL, "SKILL.md")] + [p for d in ("references", "agents", "command", "templates", "config")
                                                      for p in glob.glob(os.path.join(SKILL, d, "**", "*.*"), recursive=True)]:
            if f.endswith((".cs", ".py", ".png", ".glb")) or os.path.basename(f) in ok or "tools.generated" in f:
                continue
            bad += ["%s:%d" % (os.path.relpath(f, SKILL), i + 1) for i, l in enumerate(read(f).splitlines()) if LINE.search(l)]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
