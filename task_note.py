import glob
import os
import re
import time

import sublime
import sublime_plugin

SETTINGS = "TaskNotes.sublime-settings"
NEW_TOPIC = "+ new topic"
DEFAULT_DIRS = ["~/*/notes"]


def notes_dirs():
    dirs = []
    for pattern in sublime.load_settings(SETTINGS).get("notes_dirs") or DEFAULT_DIRS:
        path = os.path.normpath(os.path.expandvars(os.path.expanduser(pattern)))
        # a plain path is kept even if missing, it is created with the first note
        found = sorted(filter(os.path.isdir, glob.glob(path))) if "*" in path else [path]
        dirs += [d for d in found if d not in dirs]
    return dirs


def project(directory):
    name = os.path.basename(directory)
    return os.path.basename(os.path.dirname(directory)) if name == "notes" else name


def project_root(directory):
    return os.path.dirname(directory) if os.path.basename(directory) == "notes" else directory


def note_files(directory):
    return glob.glob(os.path.join(glob.escape(directory), "*.md"))


def last_change(directory):
    return max(map(os.path.getmtime, note_files(directory)), default=0)


class TaskNoteCommand(sublime_plugin.WindowCommand):
    def run(self):
        files = [f for d in notes_dirs() for f in note_files(d)]
        files.sort(key=os.path.getmtime, reverse=True)
        items = [NEW_TOPIC] + [
            "{} · {}".format(project(os.path.dirname(f)), os.path.basename(f)[:-3]) for f in files
        ]

        def done(i):
            if i == -1:
                return
            if i == 0:
                # the quick panel has to close before the next panel is shown
                sublime.set_timeout(self.ask_project, 0)
            else:
                self.window.open_file(files[i - 1])

        self.window.show_quick_panel(items, done, selected_index=0)

    def ask_project(self):
        dirs = sorted(notes_dirs(), key=last_change, reverse=True)
        if not dirs:
            sublime.status_message("TaskNotes: no notes directories found")
            return
        if len(dirs) == 1:
            self.ask_name(dirs[0])
            return

        def done(i):
            if i != -1:
                sublime.set_timeout(lambda: self.ask_name(dirs[i]), 0)

        current = self.current_dir(dirs)
        selected = dirs.index(current) if current else 0
        self.window.show_quick_panel([project(d) for d in dirs], done, selected_index=selected)

    def current_dir(self, dirs):
        view = self.window.active_view()
        paths = [view.file_name() if view else None] + self.window.folders()
        for path in filter(None, paths):
            inside = [d for d in dirs if (path + os.sep).startswith(project_root(d) + os.sep)]
            if inside:
                return max(inside, key=lambda d: len(project_root(d)))
        return None

    def ask_name(self, directory):
        caption = "{} topic:".format(project(directory))
        view = self.window.show_input_panel(
            caption, "", lambda name: self.create(directory, name), None, None
        )
        self.window.focus_view(view)

    def create(self, directory, name):
        # also drops characters that are not allowed in file names on Windows
        name = re.sub(r'[\s/\\<>:"|?*-]+', "-", name).strip("-")
        if not name:
            return
        for f in note_files(directory):
            if os.path.basename(f)[11:-3].lower() == name.lower():
                self.window.open_file(f)
                return
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, time.strftime("%Y-%m-%d_") + name + ".md")
        open(path, "a").close()
        self.window.open_file(path)
