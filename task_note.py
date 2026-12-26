import glob
import os
import re
import time

import sublime
import sublime_plugin

SETTINGS = "TaskNotes.sublime-settings"
NEW_TOPIC = "+ new topic"
TEMPORARY = "~ temporary"


def folder(key, default):
    value = sublime.load_settings(SETTINGS).get(key) or default
    return os.path.expandvars(os.path.expanduser(value))


def tasks_dir():
    return folder("tasks_dir", "~/.notes/tasks")


def scratch_dir():
    return folder("scratch_dir", "~/.notes/scratch")


def task_files():
    return glob.glob(os.path.join(glob.escape(tasks_dir()), "*.md"))


class TaskNoteCommand(sublime_plugin.WindowCommand):
    def run(self):
        os.makedirs(tasks_dir(), exist_ok=True)
        files = sorted(task_files(), key=os.path.getmtime, reverse=True)
        items = [NEW_TOPIC, TEMPORARY] + [os.path.basename(f)[:-3] for f in files]

        def done(i):
            if i == -1:
                return
            if i == 0:
                # the quick panel has to close before the input panel is shown
                sublime.set_timeout(self.ask_name, 0)
            elif i == 1:
                self.temporary()
            else:
                self.window.open_file(files[i - 2])

        self.window.show_quick_panel(items, done, selected_index=0)

    def ask_name(self):
        view = self.window.show_input_panel("Topic:", "", self.create, None, None)
        self.window.focus_view(view)

    def create(self, name):
        # also drops characters that are not allowed in file names on Windows
        name = re.sub(r'[\s/\\<>:"|?*-]+', "-", name).strip("-")
        if not name:
            return
        for f in task_files():
            if os.path.basename(f)[11:-3].lower() == name.lower():
                self.window.open_file(f)
                return
        self.open(os.path.join(tasks_dir(), time.strftime("%Y-%m-%d_") + name + ".md"))

    def temporary(self):
        os.makedirs(scratch_dir(), exist_ok=True)
        self.open(os.path.join(scratch_dir(), time.strftime("%Y-%m-%d_%H%M%S.md")))

    def open(self, path):
        open(path, "a").close()
        self.window.open_file(path)
