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
sublime.status_message = lambda message: None
sys.modules["sublime"] = sublime

sublime_plugin = types.ModuleType("sublime_plugin")


class WindowCommand:
    def __init__(self, window):
        self.window = window


sublime_plugin.WindowCommand = WindowCommand
sys.modules["sublime_plugin"] = sublime_plugin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import task_note  # noqa: E402


class View:
    def __init__(self, path):
        self.path = path

    def file_name(self):
        return self.path


class Window:
    def __init__(self):
        self.opened = []
        self.view = None
        self.open_folders = []

    def open_file(self, path):
        self.opened.append(path)

    def show_quick_panel(self, items, done, selected_index=-1):
        self.items, self.done, self.selected = items, done, selected_index

    def show_input_panel(self, caption, text, submit, change, cancel):
        self.caption, self.submit = caption, submit

    def focus_view(self, view):
        pass

    def active_view(self):
        return self.view

    def folders(self):
        return self.open_folders


class TaskNoteTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        # brackets check that the folder name is not treated as a glob pattern
        self.vault = os.path.join(self.root, "[vault]")
        self.gpn = os.path.join(self.vault, "gpn", "notes")
        self.psu = os.path.join(self.vault, "psu", "notes")
        self.extra = os.path.join(self.vault, "extra")
        os.makedirs(self.gpn)
        os.makedirs(self.psu)
        pattern = os.path.join(glob.escape(self.vault), "*", "notes")
        SETTINGS["notes_dirs"] = [pattern, self.extra]
        self.window = Window()
        self.command = task_note.TaskNoteCommand(self.window)

    def new_topic(self, name, project="gpn"):
        self.command.run()
        self.window.done(0)
        self.window.done(self.window.items.index(project))
        self.window.submit(name)

    def age(self, path, seconds):
        os.utime(path, (time.time() - seconds, time.time() - seconds))

    def test_new_topic_is_saved_in_chosen_project(self):
        self.new_topic("  план - на   неделю ", "psu")
        expected = os.path.join(self.psu, time.strftime("%Y-%m-%d_") + "план-на-неделю.md")
        self.assertEqual(self.window.opened, [expected])
        self.assertTrue(os.path.isfile(expected))
        self.assertEqual(self.window.caption, "psu topic:")

    def test_missing_plain_directory_is_created(self):
        self.new_topic("laptop", "extra")
        self.assertEqual(os.path.dirname(self.window.opened[-1]), self.extra)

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
        self.assertEqual(os.listdir(self.gpn), [os.path.basename(path)])
        with open(path) as f:
            self.assertEqual(f.read(), "data")

    def test_same_topic_in_another_project_is_separate(self):
        self.new_topic("backup", "gpn")
        self.new_topic("backup", "psu")
        self.assertEqual(len(set(self.window.opened)), 2)

    def test_empty_name_and_escape_do_nothing(self):
        self.new_topic("  / ")
        self.command.run()
        self.window.done(-1)
        self.command.run()
        self.window.done(0)
        self.window.done(-1)
        self.assertEqual(self.window.opened, [])

    def test_notes_of_all_projects_recent_first(self):
        self.new_topic("old", "gpn")
        old = self.window.opened[-1]
        self.new_topic("new", "psu")
        self.age(old, 100)
        self.command.run()
        self.assertEqual(self.window.items[0], task_note.NEW_TOPIC)
        self.assertEqual(self.window.selected, 0)
        self.assertTrue(self.window.items[1].startswith("psu · "))
        self.assertTrue(self.window.items[2].startswith("gpn · "))
        self.window.done(2)
        self.assertEqual(self.window.opened[-1], old)

    def test_recently_used_project_is_first(self):
        self.new_topic("old", "gpn")
        self.age(self.window.opened[-1], 100)
        self.new_topic("new", "psu")
        self.command.run()
        self.window.done(0)
        self.assertEqual(self.window.items, ["psu", "gpn", "extra"])
        self.assertEqual(self.window.selected, 0)

    def test_project_of_active_file_is_selected(self):
        self.window.view = View(os.path.join(self.vault, "psu", "repos", "main.py"))
        self.command.run()
        self.window.done(0)
        self.assertEqual(self.window.items[self.window.selected], "psu")

    def test_project_of_window_folder_is_selected(self):
        self.window.view = View(None)
        self.window.open_folders = [os.path.join(self.vault, "psu")]
        self.command.run()
        self.window.done(0)
        self.assertEqual(self.window.items[self.window.selected], "psu")

    def test_single_directory_skips_project_choice(self):
        SETTINGS["notes_dirs"] = [self.extra]
        self.command.run()
        self.window.done(0)
        self.window.submit("solo")
        self.assertEqual(os.path.dirname(self.window.opened[-1]), self.extra)


if __name__ == "__main__":
    unittest.main()
