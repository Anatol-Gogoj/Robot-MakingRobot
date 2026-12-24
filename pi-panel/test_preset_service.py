"""Unit tests for the device presets on the Pi, preset_service.py (issue 566). No Pi, no websockets, no machine.

    python -m unittest pi-panel/test_preset_service.py      (from the repo root)

Every preset here is invented.
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import preset_service as Q  # noqa: E402

S, L = Q.S, Q.L
Here = os.path.dirname(os.path.abspath(__file__))


def Preset(name="Example A", revision=1, **more):
    return dict({"format": "rmr-device-preset", "formatVersion": 1, "name": name, "revision": revision, "targetLayers": 5,
                 "maskOrder": [{"design": "d-P", "revision": 1}], "sequencer": {"syrVol": "5", "homeAll": True}}, **more)


class Crash(BaseException):
    """The power went off."""


class PresetCase(unittest.TestCase):
    def setUp(self):
        self.Dir = tempfile.mkdtemp(prefix="rmr_presets_")
        self.addCleanup(shutil.rmtree, self.Dir, True)
        self.Folder = os.path.join(self.Dir, "library")
        os.makedirs(self.Folder)
        quick = unittest.mock.patch("os.fsync")
        quick.start()
        self.addCleanup(quick.stop)
        self.States = []
        self.Open()

    def Open(self):
        """Start the service, as after a restart of the Pi. The folder has no settings.json: that belongs to the masks."""
        self.Service = Q.PresetService(self.Folder, None, self.States.append)
        return self.Service

    @property
    def Change(self):
        return self.Service.File.Data["Change"]

    def Send(self, op, **fields):
        message = dict({"_rmr": "presets", "op": op, "req": "r", "change": self.Change}, **fields)
        answer = self.Service.Handle(json.loads(json.dumps(message)))
        self.assertEqual((answer["_rmr"], answer["op"], answer["req"]), ("presets", op, "r"))
        self.assertEqual(("ok" in answer) + ("error" in answer), 1, answer)
        json.dumps(answer, allow_nan=False)
        return answer

    def Ok(self, op, **fields):
        answer = self.Send(op, **fields)
        self.assertTrue(answer.get("ok"), answer)
        return answer

    def Refused(self, pattern, op, **fields):
        before = self.Disk()
        answer = self.Send(op, **fields)
        self.assertRegex(answer.get("error", "no error: %s" % answer), pattern)
        self.assertEqual(self.Disk(), before)
        return answer

    def Disk(self):
        out = {}
        for name in os.listdir(self.Folder):
            if not name.endswith(".lock"):
                with open(os.path.join(self.Folder, name), "rb") as f:
                    out[name] = f.read()
        return out

    def History(self):
        with open(os.path.join(self.Folder, Q.HistoryName), encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def Rows(self):
        return [(p["Name"], p["Revision"], p["Hidden"]) for p in self.Ok("get")["state"]["Presets"]]


class Saving(PresetCase):
    def test_saved_and_there_after_a_restart(self):
        self.assertEqual(self.Rows(), [])
        self.assertEqual(self.Disk(), {})                        # asking writes nothing
        self.assertEqual(self.Ok("save", preset=Preset())["change"], 1)
        self.Ok("save", preset=Preset("Example B"))
        self.assertEqual([s["Change"] for s in self.States], [1, 2])
        self.Open()
        self.assertEqual(self.Rows(), [("Example A", 1, False), ("Example B", 1, False)])
        self.assertEqual(self.Ok("get")["state"]["Presets"][0]["Preset"], Preset())
        self.assertEqual([(h["Change"], h["What"], h["Detail"]) for h in self.History()], [
            (1, "preset saved", {"Name": "Example A", "Revision": 1}), (2, "preset saved", {"Name": "Example B", "Revision": 1})])

    def test_an_old_revision_after_three_newer_ones(self):
        for n in range(1, 5):
            self.Ok("save", preset=Preset(revision=n, targetLayers=n))
        self.Open()
        self.assertEqual(self.Rows(), [("Example A", 4, False)])
        for n in range(1, 5):
            found = self.Ok("revision", name="example a", revision=n)["revision"]
            self.assertEqual((found["Name"], found["Revision"], found["Preset"]), ("Example A", n, Preset(revision=n, targetLayers=n)))
        for wrong in (0, 5, True, "1", None, 1.5):
            self.Refused("no revision", "revision", name="Example A", revision=wrong)
        self.Refused("no preset", "revision", name="Example C", revision=1)

    def test_a_saved_revision_never_changes(self):
        self.Ok("save", preset=Preset())
        self.Ok("save", preset=Preset(revision=2))
        for n in (1, 2):
            self.Refused("never changes.*next one is 3", "save", preset=Preset(revision=n, targetLayers=9))
        # A 1 for a true is another content, although Python calls them equal.
        self.Refused("never changes", "save", preset=Preset(sequencer={"syrVol": "5", "homeAll": 1}))

    def test_the_revision_must_be_the_next_one(self):
        self.Refused("next one is revision 1", "save", preset=Preset(revision=2))
        self.Ok("save", preset=Preset())
        self.Refused("up to revision 1.*next one is revision 2", "save", preset=Preset(revision=3))

    def test_names_that_differ_only_in_case(self):
        self.Ok("save", preset=Preset("Stra\u00dfe \u00c9"))
        self.Refused("already has", "save", preset=Preset("STRASSE \u00e9", targetLayers=9))
        self.Refused("already has", "save", preset=Preset("strasse E\u0301", targetLayers=9))
        self.Refused("same letters", "save", preset=Preset("STRASSE \u00c9", 2))
        self.Ok("save", preset=Preset("Stra\u00dfe E\u0301", 2))      # looks the same, so it must be the same
        self.assertEqual(len(self.Rows()), 1)

    def test_sent_twice(self):
        old = self.Change
        self.Ok("save", preset=Preset(), change_id="abcd-0001")
        for more in ({"change_id": "abcd-0001"}, {}):            # by its change_id, or because it says the same
            answer = self.Ok("save", preset=Preset(), change=old, **more)
            self.assertTrue(answer["already"])
            self.assertIs(answer["hidden"], False)
        self.Ok("hide", name="Example A", change_id="abcd-0002")
        for more in ({"change_id": "abcd-0001"}, {}):
            self.assertIs(self.Ok("save", preset=Preset(), change=old, **more)["hidden"], True)
        self.Ok("show", name="Example A")
        self.assertTrue(self.Ok("hide", name="Example A", change=1, change_id="abcd-0002")["already"])
        self.assertEqual(self.Rows(), [("Example A", 1, False)])
        self.Refused("change_id", "hide", name="Example A", change_id="short")

    def test_an_old_change_number(self):
        self.Ok("save", preset=Preset())
        for op, fields in (("save", {"preset": Preset("Example B")}), ("hide", {"name": "Example A"}), ("show", {"name": "Example A"})):
            for old in (0, None, True, "1", 2):
                answer = self.Refused("have changed", op, change=old, **fields)
                self.assertTrue(answer["stale"])
                self.assertEqual(answer["state"]["Presets"][0]["Name"], "Example A")

    def test_hide_and_show(self):
        self.Ok("save", preset=Preset())
        self.Ok("hide", name="EXAMPLE A")
        self.Open()
        self.assertEqual(self.Rows(), [("Example A", 1, True)])
        self.assertEqual(self.Ok("revision", name="Example A", revision=1)["revision"]["Preset"], Preset())
        self.assertTrue(self.Ok("hide", name="Example A")["already"])
        self.assertEqual(self.Change, 2)
        self.Refused("it is hidden", "save", preset=Preset(targetLayers=9))      # a new one under a hidden name
        self.assertTrue(self.Ok("save", preset=Preset(revision=2))["hidden"])
        self.assertEqual(self.Rows(), [("Example A", 2, True)])
        self.Ok("show", name="Example A")
        self.assertEqual(self.Rows(), [("Example A", 2, False)])
        for op in ("hide", "show"):
            self.Refused("no preset", op, name="Example C")
            self.Refused("name has", op)


class Checks(PresetCase):
    def test_what_is_not_a_preset(self):
        deep = []
        for _ in range(400):
            deep = [deep]
        for pattern, preset in (
                ("not a device preset", None), ("not a device preset", []), ("not a device preset", {}),
                ("not a device preset", Preset(format="rmr-runlog")), ("version 2", Preset(formatVersion=2)),
                ("version True", Preset(formatVersion=True)), ("whole number", Preset(revision=0)), ("whole number", Preset(revision=True)),
                ("whole number", Preset(revision="1")), ("whole number", Preset(revision=1.5)), ("groups", Preset(sequencer=deep)),
                ("too large", Preset(description="x" * Q.MaxPreset)), ("too large", Preset(description="\u00e9" * (Q.MaxPreset // 6)))):
            with self.subTest(pattern):
                self.Refused(pattern, "save", preset=preset)
        for name in (None, "", " ", 5, "x" * 81, " a", "a "):
            with self.subTest(name=name):
                self.Refused("name has 1 to 80", "save", preset=Preset(name))
        for name in ("a\nb", "a\u200bb", "a\u00a0b", "\ud800"):
            with self.subTest(name=ascii(name)):
                self.Refused("cannot be seen", "save", preset=Preset(name))
        for number in ("NaN", "Infinity", "1e999"):
            self.Refused("not a number", "save", preset=Preset(targetLayers=json.loads(number)))
        self.Ok("save", preset=Preset("x" * 80, description="y" * (Q.MaxPreset - 1000)))

    def test_the_content_is_not_checked_here(self):
        """Those rules are in run_plan.js alone."""
        self.Ok("save", preset=Preset(targetLayers=-3, maskOrder="nonsense", extra={"of": ["a", "newer", {"page": None}]}))

    def test_no_room(self):
        self.Ok("save", preset=Preset())
        with unittest.mock.patch.object(Q, "MaxFile", 500):
            self.Refused("no room", "save", preset=Preset(revision=2))
            self.Ok("hide", name="Example A")

    def test_pages_do_not_get_the_old_revisions(self):
        self.Ok("save", preset=Preset(), change_id="abcd-0001")
        self.Ok("save", preset=Preset(revision=2))
        for state in (self.States[-1], self.Ok("get")["state"]):
            self.assertEqual(set(state), {"Change", "Presets"})
            self.assertEqual([set(p) for p in state["Presets"]], [{"Name", "Hidden", "Revision", "Saved", "Preset"}])

    def test_unknown_request(self):
        for op in ("delete", "", "state"):
            self.Refused("do not know the request", op)
        self.assertIn("error", self.Service.Handle({}))
        self.assertIn("error", self.Service.Handle({"op": ["save"], "req": {}}))


class Files(PresetCase):
    def test_refused_folders(self):
        os.makedirs(os.path.join(self.Dir, "repo", ".git"))
        for pattern, folder, serve in (("git checkout", os.path.join(self.Dir, "repo"), None), ("over HTTP", self.Folder, self.Dir),
                                       ("does not exist", os.path.join(self.Dir, "none"), None)):
            with self.subTest(pattern), self.assertRaisesRegex(S.LibraryError, pattern):
                Q.PresetService(folder, serve)
        with self.assertRaisesRegex(S.LibraryError, "git checkout"):
            Q.PresetFile(os.path.join(self.Dir, "repo"))         # also without the service
        self.assertEqual(os.listdir(os.path.join(self.Dir, "repo")), [".git"])

    def test_a_damaged_file_is_left_alone(self):
        self.Ok("save", preset=Preset())
        path = os.path.join(self.Folder, Q.FileName)
        with open(path, encoding="utf-8") as f:
            good = json.load(f)
        entry = good["Presets"][0]
        bad = [dict(entry, Hidden=0), dict(entry, Revisions=[]), dict(entry, Name=None), dict(entry, Revisions=entry["Revisions"] * 2), 5]
        for text in ["{", "[]", "[" * 100000] + [json.dumps(dict(good, Presets=[b])) for b in bad] + [
                json.dumps(dict(good, Change=None)), json.dumps(dict(good, FormatVersion=2)), None]:
            with self.subTest(str(text)[:60]):
                if text is None:
                    os.remove(path)                              # lost, but its history is there
                else:
                    with open(path, "w") as f:
                        f.write(text)
                before = self.Disk()
                with self.assertRaisesRegex(S.LibraryError, "backup|does not know"):
                    Q.PresetService(self.Folder)
                self.assertIn("error", self.Service.Handle({"op": "get"}))       # and while the service runs
                self.assertEqual(self.Disk(), before)

    def test_restored_while_the_service_runs(self):
        self.Ok("save", preset=Preset())
        old = self.Disk()
        self.Ok("save", preset=Preset(revision=2))
        self.States.clear()
        for name, content in old.items():
            with open(os.path.join(self.Folder, name), "wb") as f:
                f.write(content)
        self.assertEqual(self.Rows(), [("Example A", 1, False)])
        self.assertEqual([s["Change"] for s in self.States], [1])    # and every page hears of it

    def test_unchanged_file_is_not_read_again(self):
        self.Ok("save", preset=Preset())
        with unittest.mock.patch.object(Q.PresetFile, "_Read") as read, L.Lock(self.Service.File.File + ".lock"):
            self.Ok("get")                                       # and it waits for nobody
            self.Ok("revision", name="Example A", revision=1)
        read.assert_not_called()

    def test_another_writer(self):
        """The texts of the mask library, in the words for presets."""
        self.Ok("save", preset=Preset())
        clock = iter(range(0, 10 ** 6, 11))
        with L.Lock(self.Service.File.File + ".lock"), unittest.mock.patch.object(L.time, "time", lambda: next(clock)):
            self.Refused("^Another program is writing to the device presets", "hide", name="Example A")
            with self.assertRaisesRegex(S.LibraryError, "device presets"):
                Q.PresetService(self.Folder)
        other = Q.PresetService(self.Folder)
        refresh = self.Service.File.Refresh

        def Late():                                              # it writes right after this service has looked
            refresh()
            other.Handle({"op": "hide", "name": "Example A", "change": 1})
        with unittest.mock.patch.object(self.Service.File, "Refresh", Late):
            answer = self.Send("save", preset=Preset(revision=2))
        self.assertRegex(answer["error"], "^The presets have changed")
        self.assertEqual(self.Rows(), [("Example A", 1, True)])
        with unittest.mock.patch.object(L.os, "replace", side_effect=PermissionError), unittest.mock.patch.object(L.time, "sleep"):
            self.assertRegex(self.Send("show", name="Example A")["error"], "^The file of the presets cannot be replaced")
        self.Open()
        self.assertEqual(self.Rows(), [("Example A", 1, True)])
        self.assertEqual(self.History()[-1]["What"], "Unfinished")   # the change that was logged but not made

    def test_holds_no_masks(self):
        file = self.Service.File
        before = self.Disk()
        record = L.NewMask("20260105-001-1", "d-P", 1, "P", "f", "1", "t")
        for call in (lambda: file.Save([], [{"Record": record, "Files": {}}]), lambda: file.Update("mask", record["Id"], {}, "x"),
                     lambda: file._SetState(file.Data, record["Id"], "void", ""), file.Masks, file.Designs, lambda: file.Mask("x"),
                     lambda: file.Design("d-P", 1), lambda: file.Revisions("d-P"), lambda: file.Number("d-P")):
            with self.assertRaisesRegex(TypeError, "no masks"):
                call()
        self.assertEqual(self.Disk(), before)

    def test_power_cut_at_every_write(self):
        """The file must load, hold every change that was answered, and never use a change number twice."""
        steps = (("save", {"preset": Preset()}), ("save", {"preset": Preset(revision=2)}), ("hide", {"name": "Example A"}))
        cuts = 0
        for number in range(1, 50):
            for after in (False, True):
                shutil.rmtree(self.Folder)
                os.makedirs(self.Folder)
                file, count = self.Open().File, [0]

                def Wrapped(old):
                    def Write(*a):
                        count[0] += 1
                        if count[0] == number and not after:
                            raise Crash()
                        old(*a)
                        if count[0] == number:
                            raise Crash()
                    return Write
                file._Append, file._Write = Wrapped(file._Append), Wrapped(file._Write)
                done = 0
                try:
                    for op, fields in steps:
                        self.Ok(op, **fields)
                        done += 1
                except Crash:
                    cuts += 1
                    self.Open()
                    self.assertGreaterEqual(self.Change, done)
                    for op, fields in steps[done:]:              # the page sends it again
                        self.Ok(op, **fields)
                    self.assertEqual(self.Rows(), [("Example A", 2, True)])
                    numbers = [h["Change"] for h in self.History() if "Change" in h]
                    self.assertEqual(numbers, sorted(set(numbers)), (number, after))
                else:
                    self.assertEqual(cuts, 2 * 7)                # the empty file, then a line and the file for each step
                    return
        self.fail("this never ends")

    def test_backup(self):
        """With the masks, without them, and when one of the two is damaged."""
        def Copied(done):
            return sorted(n for n in os.listdir(done) if n not in ("designs", "masks"))
        def Target(n):                                       # each its own, since a backup's name has only seconds
            return os.path.join(self.Dir, "backup%d" % n)
        self.Ok("save", preset=Preset())
        done = S.Backup(self.Folder, Target(1))
        self.assertEqual(Copied(done), [Q.HistoryName, Q.FileName])
        self.assertEqual(Q.PresetService(done).State(), self.Service.State())
        shutil.copyfile(os.path.join(Here, "mask_library_settings.example.json"), os.path.join(self.Folder, S.SettingsName))
        masks = S.MaskService(self.Folder)
        self.assertTrue(masks.Handle({"op": "new_mask", "change": 0, "id": "20260105-001-%d" % L.DammDigit("20260105001"),
                                      "design": "d-P", "revision": 1, "polarity": "P", "frame_name": "f", "frame_version": "1"})["ok"])
        both = ["history.jsonl", "library.json", Q.HistoryName, Q.FileName, S.SettingsName]
        self.assertEqual(Copied(S.Backup(self.Folder, Target(2))), both)
        for n, name, left in ((3, Q.FileName, both[:2] + both[4:]), (4, "library.json", both[2:])):
            path = os.path.join(self.Folder, name)
            with open(path, "rb") as f:
                good = f.read()
            with open(path, "wb") as f:
                f.write(b"{")
            with self.assertRaisesRegex(S.LibraryError, "not complete.*damaged"):
                S.Backup(self.Folder, Target(n))
            part, = os.listdir(Target(n))
            self.assertTrue(part.endswith(".part"))              # so nobody takes it for a good one
            self.assertEqual(Copied(os.path.join(Target(n), part)), left)
            os.remove(path)
            os.makedirs(path)                                    # there, but it cannot be read
            with self.assertRaisesRegex(S.LibraryError, "not complete.*%s" % name):
                S.Backup(self.Folder, Target(n + 10))
            part, = os.listdir(Target(n + 10))
            self.assertEqual(Copied(os.path.join(Target(n + 10), part)), left)
            os.rmdir(path)
            with open(path, "wb") as f:
                f.write(good)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(S.Main(["--library-dir", self.Folder, "--backup", Target(5)]), 0)
        self.assertIn("with masks (change 1) and presets (change 1)", out.getvalue())
        os.makedirs(os.path.join(self.Folder, "designs", "d-P"), exist_ok=True)
        for name in both[:2]:                                    # all records of the masks are gone, but their drawings are there
            os.remove(os.path.join(self.Folder, name))
        with self.assertRaisesRegex(S.LibraryError, "not complete.*missing"):
            S.Backup(self.Folder, Target(6))

    def test_backup_waits_for_a_change_under_way(self):
        self.Ok("save", preset=Preset())
        held = []

        class Watched(L.Lock):
            def __enter__(self):
                held.append(os.path.basename(self.Path))
                return super().__enter__()

            def __exit__(self, *a):
                held.append(None)
                return super().__exit__(*a)
        copy = shutil.copy2

        def Copy(source, target):
            self.assertEqual(held[-1], Q.FileName + ".lock", source)
            return copy(source, target)
        with unittest.mock.patch.object(L, "Lock", Watched), unittest.mock.patch.object(S.shutil, "copy2", Copy):
            S.Backup(self.Folder, os.path.join(self.Dir, "b"))


if __name__ == "__main__":
    unittest.main()
