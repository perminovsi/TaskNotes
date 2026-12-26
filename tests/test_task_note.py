import glob
import os
import shutil
import sys
import tempfile
import time
import types
import unittest

SETTINGS = {}

sublime = types.ModuleType("sublime")
sublime.load_settings = lambda name: SETTINGS
sublime.set_timeout = lambda callback, delay: callback()
sys.modules["sublime"] = sublime

sublime_plugin = types.ModuleType("sublime_plugin")


class WindowCommand:
    def __init__(self, window):
        self.window = window


sublime_plugin.WindowCommand = WindowCommand
sys.modules["sublime_plugin"] = sublime_plugin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import task_note  # noqa: E402


class Window:
    def __init__(self):
        self.opened = []

    def open_file(self, path):
        self.opened.append(path)

    def show_quick_panel(self, items, done, selected_index=-1):
        self.items, self.done, self.selected = items, done, selected_index

    def show_input_panel(self, caption, text, submit, change, cancel):
        self.submit = submit

    def focus_view(self, view):
        pass


class TaskNoteTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        # brackets check that the folder name is not treated as a glob pattern
        SETTINGS["tasks_dir"] = os.path.join(self.root, "[vault]", "tasks")
        SETTINGS["scratch_dir"] = os.path.join(self.root, "[vault]", "scratch")
        self.window = Window()
        self.command = task_note.TaskNoteCommand(self.window)

    def new_topic(self, name):
        self.command.run()
        self.window.done(self.window.items.index(task_note.NEW_TOPIC))
        self.window.submit(name)

    def files(self):
        return glob.glob(os.path.join(glob.escape(SETTINGS["tasks_dir"]), "*.md"))

    def test_new_topic_gets_date_and_dashes(self):
        self.new_topic("  план - на   неделю ")
        expected = time.strftime("%Y-%m-%d_") + "план-на-неделю.md"
        self.assertEqual(os.path.basename(self.window.opened[-1]), expected)
        self.assertTrue(os.path.isfile(self.window.opened[-1]))

    def test_forbidden_characters_are_replaced(self):
        self.new_topic('nginx/proxy: "502"?')
        self.assertTrue(self.window.opened[-1].endswith("_nginx-proxy-502.md"))

    def test_existing_topic_is_reopened_and_kept(self):
        self.new_topic("calypso restore")
        path = self.window.opened[-1]
        with open(path, "w") as f:
            f.write("data")
        self.new_topic("Calypso   Restore")
        self.assertEqual(self.window.opened[-1], path)
        self.assertEqual(len(self.files()), 1)
        with open(path) as f:
            self.assertEqual(f.read(), "data")

    def test_empty_name_and_escape_do_nothing(self):
        self.new_topic("  / ")
        self.command.run()
        self.window.done(-1)
        self.assertEqual(self.window.opened, [])

    def test_recently_changed_topic_is_first(self):
        self.new_topic("old")
        old = self.window.opened[-1]
        self.new_topic("new")
        os.utime(old, (time.time() - 100, time.time() - 100))
        self.command.run()
        self.assertEqual(self.window.items[:2], [task_note.NEW_TOPIC, task_note.TEMPORARY])
        self.assertEqual(self.window.selected, 0)
        self.assertTrue(self.window.items[2].endswith("_new"))
        self.window.done(3)
        self.assertEqual(self.window.opened[-1], old)

    def test_temporary_file_is_not_listed(self):
        self.command.run()
        self.window.done(self.window.items.index(task_note.TEMPORARY))
        self.assertEqual(os.path.dirname(self.window.opened[-1]), SETTINGS["scratch_dir"])
        self.command.run()
        self.assertEqual(self.window.items, [task_note.NEW_TOPIC, task_note.TEMPORARY])


if __name__ == "__main__":
    unittest.main()
