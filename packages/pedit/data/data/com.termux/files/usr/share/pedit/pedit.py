#!/usr/bin/env python3
"""
pedit - a calm terminal code editor for learning Python.

Built for Termux on Android:
  * soft dark themes, line numbers, Python syntax colours
  * real VS Code style autocomplete (via jedi)
  * auto-indent and auto-closing brackets
  * one key to run the file, with real input() support
  * a single, clear confirmation before quitting with unsaved changes
  * an on-screen command menu, so no shortcut needs a modifier key

Two ways to reach every command:
  1. Tap Esc, then a letter, from the menu that appears. No Ctrl, no timeout.
  2. Or use Ctrl+S / Ctrl+Q / Ctrl+R / Ctrl+O / Ctrl+K / Ctrl+T / Ctrl+W.

Live syntax checking is off by default; start with --check to turn it on.
"""

from __future__ import annotations

import argparse
import builtins
import keyword
import os
import re
import shlex
import sys
import tempfile

VERSION = "3.1"
BUILD = "2026-12-13"

try:
    import jedi  # real completion engine, same family VS Code uses for Python
except Exception:  # pragma: no cover - jedi is optional
    jedi = None

from prompt_toolkit import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.document import Document
from prompt_toolkit.filters import Condition
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import (
    ConditionalContainer,
    Float,
    FloatContainer,
    FormattedTextControl,
    HSplit,
    Layout,
    VSplit,
    Window,
)
from prompt_toolkit.layout.controls import BufferControl
from prompt_toolkit.layout.margins import NumberedMargin, ScrollbarMargin
from prompt_toolkit.layout.menus import CompletionsMenu
from prompt_toolkit.layout.processors import (
    Processor,
    Transformation,
    TransformationInput,
)
from prompt_toolkit.lexers import PygmentsLexer
from prompt_toolkit.styles import DynamicStyle, Style
from pygments.lexers.python import PythonLexer

# --------------------------------------------------------------------------
# Themes: low-glare backgrounds, muted syntax colours, nothing neon.
# --------------------------------------------------------------------------

THEMES = {
    "slate": {
        "bg": "#1b1f23", "fg": "#c6cac7", "dim": "#6b7472",
        "keyword": "#b48ead", "string": "#a3be8c", "number": "#d08770",
        "func": "#88c0d0", "cls": "#8fbcbb", "op": "#81a1c1",
        "builtin": "#d6b26a", "gutter": "#4d5558",
        "status_bg": "#22272b", "status_fg": "#98a1a0",
        "accent": "#88c0d0", "warn": "#d08770",
        "menu_bg": "#22272b", "menu_sel": "#35404a", "menu_sel_fg": "#e8ecea",
        "cursor": "#3b4252", "selection": "#3d4a52",
        "error_bg": "#5a1a20", "error_fg": "#f0a0a8",
        "dialog_bg": "#2b3238", "dialog_fg": "#d8dcda",
    },
    "midnight": {
        "bg": "#0e1217", "fg": "#c9d1d9", "dim": "#5d6673",
        "keyword": "#ff8b82", "string": "#a5d6ff", "number": "#79c0ff",
        "func": "#d2a8ff", "cls": "#7ee787", "op": "#ffa657",
        "builtin": "#ffd580", "gutter": "#3d4652",
        "status_bg": "#161c23", "status_fg": "#8b98a5",
        "accent": "#79c0ff", "warn": "#ffa657",
        "menu_bg": "#161c23", "menu_sel": "#243040", "menu_sel_fg": "#e6edf3",
        "cursor": "#1f2937", "selection": "#1f3a52",
        "error_bg": "#5a1418", "error_fg": "#ff9a9a",
        "dialog_bg": "#1c2530", "dialog_fg": "#d7dee6",
    },
    "forest": {
        "bg": "#171d1a", "fg": "#c6d0c8", "dim": "#6b7a70",
        "keyword": "#b5a1d6", "string": "#9dc08b", "number": "#d9a05b",
        "func": "#7fb3b0", "cls": "#8fbf9f", "op": "#8fa8a0",
        "builtin": "#d4b46a", "gutter": "#46524a",
        "status_bg": "#1f2723", "status_fg": "#93a398",
        "accent": "#7fb3b0", "warn": "#d9a05b",
        "menu_bg": "#1f2723", "menu_sel": "#2e3a33", "menu_sel_fg": "#e3ece5",
        "cursor": "#26312b", "selection": "#2e3a33",
        "error_bg": "#561a1e", "error_fg": "#efa4ac",
        "dialog_bg": "#232c26", "dialog_fg": "#d5dfd7",
    },
}

_styles: dict[str, Style] = {}


def build_style(t: dict[str, str]) -> Style:
    return Style.from_dict({
        "": f"bg:{t['bg']} fg:{t['fg']}",
        "text-area": f"bg:{t['bg']} fg:{t['fg']}",
        "line-number": f"bg:{t['bg']} fg:{t['gutter']}",
        "line-number.current": f"bg:{t['bg']} fg:{t['fg']} bold",
        "cursor-line": f"bg:{t['cursor']}",
        "scrollbar.background": f"bg:{t['bg']}",
        "scrollbar.button": f"bg:{t['gutter']}",
        "status": f"bg:{t['status_bg']} fg:{t['status_fg']}",
        "status.file": f"bg:{t['status_bg']} fg:{t['accent']} bold",
        "status.dirty": f"bg:{t['status_bg']} fg:{t['warn']} bold",
        "status.hint": f"bg:{t['status_bg']} fg:{t['dim']}",
        "status.msg": f"bg:{t['status_bg']} fg:{t['warn']} bold",
        "status.error": f"bg:{t['status_bg']} fg:{t['error_fg']} bold",
        "error-line": f"bg:{t['error_bg']}",
        "dialog": f"bg:{t['dialog_bg']} fg:{t['dialog_fg']}",
        "dialog.title": f"bg:{t['dialog_bg']} fg:{t['warn']} bold",
        "dialog.key": f"bg:{t['dialog_bg']} fg:{t['accent']} bold",
        "promptbar": f"bg:{t['menu_bg']} fg:{t['accent']} bold",
        "promptbar.input": f"bg:{t['menu_bg']} fg:{t['fg']}",
        "completion-menu.completion": f"bg:{t['menu_bg']} fg:{t['fg']}",
        "completion-menu.completion.current": f"bg:{t['menu_sel']} fg:{t['menu_sel_fg']} bold",
        "completion-menu.meta.completion": f"bg:{t['menu_bg']} fg:{t['dim']}",
        "completion-menu.meta.completion.current": f"bg:{t['menu_sel']} fg:{t['menu_sel_fg']}",
        "pygments.comment": f"fg:{t['dim']} italic",
        "pygments.keyword": f"fg:{t['keyword']} bold",
        "pygments.keyword.type": f"fg:{t['keyword']}",
        "pygments.string": f"fg:{t['string']}",
        "pygments.string.doc": f"fg:{t['string']} italic",
        "pygments.number": f"fg:{t['number']}",
        "pygments.operator": f"fg:{t['op']}",
        "pygments.punctuation": f"fg:{t['dim']}",
        "pygments.name.function": f"fg:{t['func']}",
        "pygments.name.class": f"fg:{t['cls']} bold",
        "pygments.name.builtin": f"fg:{t['builtin']}",
        "pygments.name.decorator": f"fg:{t['func']} italic",
        "pygments.name.namespace": f"fg:{t['cls']}",
        "pygments.generic.error": "fg:#bf616a bold",
        "selection": f"bg:{t['selection']}",
    })


# --------------------------------------------------------------------------
# Completion
# --------------------------------------------------------------------------

BUILTIN_NAMES = set(dir(builtins)) | set(keyword.kwlist) | {
    "self", "True", "False", "None", "match", "case",
}

FALLBACK_METHODS = {
    ".": ["append", "clear", "copy", "count", "extend", "index", "insert",
          "pop", "remove", "reverse", "sort", "keys", "values", "items",
          "get", "update", "setdefault", "split", "join", "strip", "replace",
          "format", "upper", "lower", "title", "startswith", "endswith",
          "read", "readlines", "write", "close", "encode", "decode",
          "add", "discard", "union", "intersection", "difference"],
}


class PythonCompleter(Completer):
    """jedi-backed completion, with a keyword/word fallback if jedi is absent."""

    def __init__(self, editor: "Editor") -> None:
        self.editor = editor

    def get_completions(self, document: Document, complete_event):
        word = document.get_word_before_cursor()
        if len(document.text) > 300_000:
            yield from self._fallback(document, word)
            return

        produced = False
        if jedi is not None:
            try:
                script = jedi.Script(code=document.text, path=self.editor.path)
                completions = script.complete(
                    document.cursor_position_row + 1, document.cursor_position_col
                )
            except Exception:
                completions = []
            for c in completions[:80]:
                try:
                    start = -c.get_completion_prefix_length()
                except Exception:
                    start = -len(word)
                yield Completion(
                    c.name,
                    start_position=start,
                    display_meta=(c.type or "")[:12],
                )
                produced = True

        if not produced:
            yield from self._fallback(document, word)

    def _fallback(self, document: Document, word: str):
        if not word:
            return
        candidates = set(BUILTIN_NAMES)
        candidates.update(re.findall(r"[A-Za-z_]\w{1,}", document.text))
        candidates.update(FALLBACK_METHODS["."])
        for name in sorted(candidates):
            if name != word and name.startswith(word):
                yield Completion(name, start_position=-len(word))


# --------------------------------------------------------------------------
# Error highlighting
# --------------------------------------------------------------------------


def set_line(buffer: Buffer, row: int, new_line: str,
             cursor_col: int | None = None) -> None:
    """Replace one line and keep the cursor on that line."""
    doc = buffer.document
    lines = list(doc.lines)
    lines[row] = new_line
    start = sum(len(l) + 1 for l in doc.lines[:row])
    col = len(new_line) if cursor_col is None else cursor_col
    buffer.document = Document(
        "\n".join(lines),
        cursor_position=start + max(0, min(col, len(new_line))),
    )


class ErrorLineProcessor(Processor):
    """Tint the line the interpreter complains about."""

    def __init__(self, editor: "Editor") -> None:
        self.editor = editor

    def apply_transformation(self, ti: TransformationInput) -> Transformation:
        line = self.editor.error_line
        if line is not None and ti.lineno == line:
            return Transformation([
                (style + " class:error-line", text) for style, text in ti.fragments
            ])
        return Transformation(ti.fragments)


# --------------------------------------------------------------------------
# Editor
# --------------------------------------------------------------------------


class Editor:
    def __init__(self, path: str | None = None, theme: str = "slate",
                 check: bool = False, input=None, output=None) -> None:
        self._input = input
        self._output = output
        self.path = os.path.abspath(os.path.expanduser(path)) if path else None
        self.theme_name = theme if theme in THEMES else "slate"
        self.check_syntax = check
        self.menu_open = False
        self.modified = False
        self.message = ""
        self.prompt_mode: str | None = None
        self.dialog: str | None = None
        self.quit_after_save = False
        self.error_line: int | None = None
        self.error_msg = ""
        self.app: Application | None = None

        text = ""
        if self.path and os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError as exc:
                self.message = f"Could not open: {exc}"
        elif self.path:
            self.message = f"New file: {os.path.basename(self.path)}"

        self.buffer = Buffer(
            name="main",
            multiline=True,
            completer=PythonCompleter(self),
            complete_while_typing=True,
            enable_history_search=False,
            document=Document(text),
        )
        self.buffer.on_text_changed += self._on_text_changed
        self.buffer.on_cursor_position_changed += lambda _buf: self.invalidate()

        self.prompt_buffer = Buffer(
            name="prompt", multiline=False, accept_handler=self._accept_prompt
        )

        self._build_ui()
        self._recheck_syntax()

    # -- ui ---------------------------------------------------------------
    def _build_ui(self) -> None:
        kb = self._key_bindings()

        main_control = BufferControl(
            buffer=self.buffer,
            lexer=PygmentsLexer(PythonLexer),
            key_bindings=kb,
            input_processors=(
                [ErrorLineProcessor(self)] if self.check_syntax else None
            ),
            search_buffer_control=None,
        )
        self.main_window = Window(
            content=main_control,
            left_margins=[NumberedMargin(relative=False)],
            right_margins=[ScrollbarMargin(display_arrows=False)],
            wrap_lines=True,
            style="class:text-area",
        )

        self._prompt_label = FormattedTextControl(text="", style="class:promptbar")
        self.prompt_window = ConditionalContainer(
            content=VSplit([
                Window(self._prompt_label, width=14, height=1,
                       style="class:promptbar", align="RIGHT"),
                Window(
                    BufferControl(buffer=self.prompt_buffer,
                                  key_bindings=self._prompt_bindings()),
                    height=1,
                    style="class:promptbar.input",
                ),
            ]),
            filter=Condition(lambda: self.prompt_mode is not None),
        )

        self._dialog_control = FormattedTextControl(
            self._dialog_text,
            key_bindings=self._dialog_bindings(),
            focusable=True,
            show_cursor=False,
        )
        self.dialog_window = ConditionalContainer(
            content=Window(self._dialog_control, height=2, style="class:dialog"),
            filter=Condition(lambda: self.dialog is not None),
        )

        self._menu_control = FormattedTextControl(
            self._menu_text,
            key_bindings=self._menu_bindings(),
            focusable=True,
            show_cursor=False,
        )
        self.menu_window = ConditionalContainer(
            content=Window(self._menu_control, height=4, style="class:dialog"),
            filter=Condition(lambda: self.menu_open),
        )

        status = Window(
            content=FormattedTextControl(self._status_fragments),
            height=1,
            style="class:status",
        )

        body = FloatContainer(
            content=HSplit([self.main_window, self.prompt_window,
                            self.dialog_window, self.menu_window, status]),
            floats=[
                Float(
                    xcursor=True,
                    ycursor=True,
                    content=CompletionsMenu(max_height=8, scroll_offset=1),
                ),
            ],
        )
        self.layout = Layout(body, focused_element=self.main_window)
        self.style = DynamicStyle(self._current_style)
        self.app = Application(
            layout=self.layout,
            style=self.style,
            mouse_support=True,
            full_screen=True,
            include_default_pygments_style=False,
            key_bindings=KeyBindings(),  # all real bindings live on the control
            input=self._input,
            output=self._output,
        )
        # Escape alone is only delivered after this timeout; 0.5s feels stuck.
        self.app.ttimeoutlen = 0.25

    def _current_style(self) -> Style:
        if self.theme_name not in _styles:
            _styles[self.theme_name] = build_style(THEMES[self.theme_name])
        return _styles[self.theme_name]

    def invalidate(self) -> None:
        if self.app:
            self.app.invalidate()

    def _width(self) -> int:
        if self.app is not None:
            try:
                return self.app.output.get_size().columns
            except Exception:
                pass
        return 80

    def _status_fragments(self):
        doc = self.buffer.document
        name = os.path.basename(self.path) if self.path else "untitled.py"
        width = self._width()
        frags = [
            ("class:status.file", f" {name} "),
            ("class:status.dirty" if self.modified else "class:status",
             "\u25cf " if self.modified else "\u2502 "),
            ("class:status", f"Ln {doc.cursor_position_row + 1}, "
                             f"Col {doc.cursor_position_col + 1} "),
        ]
        if width >= 52:
            frags.append(("class:status.hint", f" {self.theme_name} "))

        if self.check_syntax and self.error_msg:
            frags.append(("class:status.error", f" \u26a0 {self.error_msg}"))
        elif self.message:
            frags.append(("class:status.msg", f" {self.message}"))
        else:
            frags.append(("class:status.hint", self._hint()))
        return frags

    def _hint(self) -> str:
        width = self._width()
        if width < 46:
            return " ^S ^Q ^R ^O"
        if width < 66:
            return " ^S save ^Q quit ^R run"
        return "  ^S save  ^Q quit  ^R run  ^O open  ^K comment  ^T theme"

    # -- syntax checking --------------------------------------------------
    def _recheck_syntax(self) -> None:
        """Compile the buffer silently and remember the first bad line."""
        self.error_line = None
        self.error_msg = ""
        if not self.check_syntax:
            return
        text = self.buffer.document.text
        if not text.strip() or len(text) > 200_000:
            return
        try:
            compile(text, self.path or "<pedit>", "exec")
        except SyntaxError as exc:  # includes IndentationError and TabError
            self.error_line = max(0, (exc.lineno or 1) - 1)
            msg = (exc.msg or "invalid syntax").strip()
            self.error_msg = f"line {exc.lineno}: {msg}"
        except ValueError as exc:  # e.g. source code with null bytes
            self.error_msg = str(exc)

    # -- actions ----------------------------------------------------------
    def _write_file(self, target: str) -> bool:
        try:
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(self.buffer.document.text)
        except OSError as exc:
            self.message = f"Save failed: {exc.strerror or exc}"
            self.quit_after_save = False
            return False
        self.modified = False
        return True

    def save(self) -> None:
        if not self.path:
            self.start_prompt("saveas", "untitled.py")
            return
        if self._write_file(self.path):
            self.message = f"Saved {os.path.basename(self.path)}"
            if self.quit_after_save:
                self.app.exit()
        self.invalidate()

    def start_prompt(self, mode: str, default: str = "") -> None:
        self.prompt_mode = mode
        self._prompt_label.text = " Save as: " if mode == "saveas" else " Open file: "
        self.prompt_buffer.reset()
        if default:
            self.prompt_buffer.insert_text(default)
        if self.app:
            self.app.layout.focus(self.prompt_buffer)
        self.invalidate()

    def cancel_prompt(self) -> None:
        self.prompt_mode = None
        self.quit_after_save = False
        if self.app:
            self.app.layout.focus(self.main_window)
        self.invalidate()

    def _accept_prompt(self, buf: Buffer) -> None:
        text = buf.text.strip()
        mode = self.prompt_mode
        self.prompt_mode = None
        self.message = ""
        if self.app:
            self.app.layout.focus(self.main_window)
        if not text:
            self.quit_after_save = False
            self.invalidate()
            return

        target = os.path.abspath(os.path.expanduser(text))
        if mode == "saveas":
            self.path = target
            self.save()
            return

        if not os.path.exists(target):
            self.message = f"No such file: {text}"
            self.invalidate()
            return
        try:
            with open(target, "r", encoding="utf-8", errors="replace") as fh:
                self.buffer.set_document(Document(fh.read()), bypass_readonly=True)
        except OSError as exc:
            self.message = f"Open failed: {exc.strerror or exc}"
        else:
            self.path = target
            self.modified = False
            self.message = f"Opened {os.path.basename(target)}"
            self._recheck_syntax()
        self.invalidate()

    def cycle_theme(self) -> None:
        names = list(THEMES)
        self.theme_name = names[(names.index(self.theme_name) + 1) % len(names)]
        self.message = f"Theme: {self.theme_name}"
        self.invalidate()

    # -- quit flow --------------------------------------------------------
    def quit(self) -> None:
        """One confirmation, only when there is something to lose."""
        if not self.modified:
            self.app.exit()
            return
        self.dialog = "quit"
        self.layout.focus(self._dialog_control)
        self.invalidate()

    def _save_and_quit(self) -> None:
        self.dialog = None
        self.quit_after_save = True
        self.layout.focus(self.main_window)
        if self.path:
            self.save()
        else:
            self.start_prompt("saveas", "untitled.py")

    def _discard_and_quit(self) -> None:
        self.dialog = None
        self.quit_after_save = False
        self.app.exit()

    def _cancel_dialog(self) -> None:
        self.dialog = None
        self.quit_after_save = False
        self.layout.focus(self.main_window)
        self.invalidate()

    def _dialog_text(self):
        return [
            ("class:dialog.title", "  Unsaved changes \u2014 what should I do?  \n"),
            ("class:dialog", "  "),
            ("class:dialog.key", "[S]"), ("class:dialog", " save and quit     "),
            ("class:dialog.key", "[D]"), ("class:dialog", " discard and quit     "),
            ("class:dialog.key", "[C]"), ("class:dialog", " cancel "),
        ]

    def _dialog_bindings(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("s")
        @kb.add("y")
        @kb.add("enter")
        def _save(event):
            self._save_and_quit()

        @kb.add("d")
        @kb.add("n")
        def _discard(event):
            self._discard_and_quit()

        @kb.add("c")
        @kb.add("escape")
        @kb.add("c-c")
        def _cancel(event):
            self._cancel_dialog()

        return kb

    # -- running the code -------------------------------------------------
    def run_code(self) -> None:
        if self.app is None:
            return
        self.app.create_background_task(self._run_code_async())

    async def _run_code_async(self) -> None:
        text = self.buffer.document.text
        if not text.strip():
            self.message = "Nothing to run"
            self.invalidate()
            return

        if self.path:
            if not self._write_file(self.path):
                self.invalidate()
                return
            target = self.path
            workdir = os.path.dirname(target) or os.getcwd()
            label = os.path.basename(target)
        else:
            target = os.path.join(tempfile.gettempdir(), "pedit_run.py")
            try:
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(text)
            except OSError as exc:
                self.message = f"Could not write temp file: {exc}"
                self.invalidate()
                return
            workdir = os.getcwd()
            label = "pedit_run.py"

        python = sys.executable or "python3"
        command = (
            f"cd {shlex.quote(workdir)} && "
            f"{shlex.quote(python)} {shlex.quote(target)}"
        )
        try:
            await self.app.run_system_command(
                command,
                wait_for_enter=True,
                display_before_text=f"\n--- running {label} ---\n",
                wait_text="Press ENTER to go back to the editor",
            )
            self.message = f"Ran {label}"
        except Exception as exc:
            self.message = f"Run failed: {exc}"
        finally:
            self.layout.focus(self.main_window)
            self._recheck_syntax()
            self.invalidate()

    # -- command menu -----------------------------------------------------
    def open_menu(self) -> None:
        # a stale suggestion list must not swallow the key press
        if self.buffer.complete_state:
            self.buffer.cancel_completion()
        self.menu_open = True
        self.layout.focus(self._menu_control)
        self.invalidate()

    def close_menu(self) -> None:
        self.menu_open = False
        self.layout.focus(self.main_window)
        self.invalidate()

    def _menu_text(self):
        return [
            ("class:dialog.title", "  Command menu \u2014 press a letter  \n"),
            ("class:dialog.key", " [S]"), ("class:dialog", " save    "),
            ("class:dialog.key", "[Q]"), ("class:dialog", " quit    "),
            ("class:dialog.key", "[R]"), ("class:dialog", " run    "),
            ("class:dialog.key", "[O]"), ("class:dialog", " open   \n"),
            ("class:dialog.key", " [W]"), ("class:dialog", " save as   "),
            ("class:dialog.key", "[K]"), ("class:dialog", " comment   "),
            ("class:dialog.key", "[T]"), ("class:dialog", " theme  \n"),
            ("class:dialog.key", " [Esc]"), ("class:dialog", " close "),
        ]

    def _menu_bindings(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("s")
        @kb.add("y")
        def _save(event):
            self.close_menu()
            self.save()

        @kb.add("q")
        def _quit(event):
            self.close_menu()
            self.quit()

        @kb.add("r")
        @kb.add("f")
        def _run_code(event):
            self.close_menu()
            self.run_code()

        @kb.add("o")
        def _open(event):
            self.close_menu()
            self.start_prompt("open")

        @kb.add("w")
        def _saveas(event):
            self.close_menu()
            self.start_prompt(
                "saveas",
                os.path.basename(self.path) if self.path else "untitled.py",
            )

        @kb.add("k")
        def _comment(event):
            self.close_menu()
            self.toggle_comment()

        @kb.add("t")
        def _theme(event):
            self.close_menu()
            self.cycle_theme()

        @kb.add("escape")
        @kb.add("c-c")
        def _close(event):
            self.close_menu()

        return kb

    def toggle_comment(self) -> None:
        buffer = self.buffer
        doc = buffer.document
        row = doc.cursor_position_row
        line = doc.lines[row]
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if stripped.startswith("#"):
            new = line[:indent] + stripped[1:].lstrip(" ")
        else:
            new = line[:indent] + "# " + stripped
        set_line(buffer, row, new, min(doc.cursor_position_col, len(new)))
        self.invalidate()

    # -- events -----------------------------------------------------------
    def _on_text_changed(self, _buf: Buffer) -> None:
        self.modified = True
        self.message = ""
        self._recheck_syntax()
        self.invalidate()

    # -- key bindings -----------------------------------------------------
    def _key_bindings(self) -> KeyBindings:
        kb = KeyBindings()
        ed = self

        def _insert_pair(buffer: Buffer, opener: str, closer: str) -> None:
            doc = buffer.document
            if doc.selection:
                buffer.insert_text(opener + doc.selection + closer)
                return
            buffer.insert_text(opener + closer)
            buffer.cursor_left(1)

        def _typed_closer(buffer: Buffer, ch: str) -> None:
            if buffer.document.current_char == ch:
                buffer.cursor_right(1)
            else:
                buffer.insert_text(ch)

        @kb.add("c-s")
        @kb.add("f2")
        def _save(event):
            ed.save()

        @kb.add("c-q")
        def _quit(event):
            ed.quit()

        @kb.add("c-o")
        def _open(event):
            ed.start_prompt("open")

        @kb.add("c-t")
        def _theme(event):
            ed.cycle_theme()

        @kb.add("c-w")
        def _saveas(event):
            ed.start_prompt(
                "saveas",
                os.path.basename(ed.path) if ed.path else "untitled.py",
            )

        @kb.add("c-r")
        @kb.add("f5")
        def _run(event):
            ed.run_code()

        @kb.add("c-c")
        def _ctrl_c(event):
            ed.message = "Use Ctrl+Q to quit"
            ed.invalidate()

        @kb.add("enter")
        def _enter(event):
            buffer = event.current_buffer
            state = buffer.complete_state
            if state and state.current_completion:
                buffer.apply_completion(state.current_completion)
                return
            if state:
                buffer.cancel_completion()
            line = buffer.document.current_line_before_cursor
            indent = re.match(r"[ \t]*", line).group(0)
            if line.rstrip().endswith(":"):
                indent += "    "
            buffer.insert_text("\n" + indent)

        @kb.add("tab")
        def _tab(event):
            buffer = event.current_buffer
            state = buffer.complete_state
            if state:
                buffer.complete_next()
                return
            buffer.insert_text("    ")

        @kb.add("s-tab")
        def _backtab(event):
            buffer = event.current_buffer
            doc = buffer.document
            row = doc.cursor_position_row
            line = doc.lines[row]
            indent = len(line) - len(line.lstrip(" "))
            n = min(4, indent)
            if n:
                set_line(buffer, row, line[n:],
                          max(0, doc.cursor_position_col - n))

        @kb.add("backspace")
        def _backspace(event):
            buffer = event.current_buffer
            doc = buffer.document
            pair = doc.char_before_cursor + (doc.current_char or "")
            if pair in ("()", "[]", "{}", '""', "''"):
                buffer.delete_before_cursor(1)
                buffer.delete(1)
                return
            buffer.delete_before_cursor(1)

        @kb.add("(")
        def _paren(event):
            _insert_pair(event.current_buffer, "(", ")")

        @kb.add("[")
        def _bracket(event):
            _insert_pair(event.current_buffer, "[", "]")

        @kb.add("{")
        def _brace(event):
            _insert_pair(event.current_buffer, "{", "}")

        @kb.add(")")
        def _close_paren(event):
            _typed_closer(event.current_buffer, ")")

        @kb.add("]")
        def _close_bracket(event):
            _typed_closer(event.current_buffer, "]")

        @kb.add("}")
        def _close_brace(event):
            _typed_closer(event.current_buffer, "}")

        @kb.add('"')
        def _dquote(event):
            buffer = event.current_buffer
            nxt = buffer.document.current_char
            if nxt == '"':
                buffer.cursor_right(1)
            elif nxt in (None, "", " ", "\t", ")", "]", "}", ",", ":"):
                _insert_pair(buffer, '"', '"')
            else:
                buffer.insert_text('"')

        @kb.add("'")
        def _squote(event):
            buffer = event.current_buffer
            nxt = buffer.document.current_char
            if nxt == "'":
                buffer.cursor_right(1)
            elif nxt in (None, "", " ", "\t", ")", "]", "}", ",", ":"):
                _insert_pair(buffer, "'", "'")
            else:
                buffer.insert_text("'")

        @kb.add("c-k")
        def _comment(event):
            ed.toggle_comment()

        @kb.add("escape")
        def _escape(event):
            """Esc always opens the command menu (it never types a letter)."""
            ed.open_menu()

        return kb

    def _prompt_bindings(self) -> KeyBindings:
        kb = KeyBindings()

        @kb.add("escape")
        @kb.add("c-c")
        def _cancel(event):
            self.cancel_prompt()

        return kb

    # -- run --------------------------------------------------------------
    def run(self) -> None:
        self.app.run()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pedit", description="A calm terminal editor for learning Python."
    )
    parser.add_argument("file", nargs="?", help="file to open or create")
    parser.add_argument("--theme", default="slate", choices=list(THEMES),
                        help="colour theme (default: slate)")
    parser.add_argument("--check", action="store_true",
                        help="tint the line that would crash Python")
    parser.add_argument("--version", action="version",
                        version=f"pedit {VERSION} (build {BUILD})")
    args = parser.parse_args(argv)

    if not sys.stdout.isatty():
        print("pedit needs a real terminal. Run it directly in Termux.",
              file=sys.stderr)
        return 2

    if jedi is None:
        print("pedit: jedi not found - using basic completion "
              "(install with: pip install jedi)", file=sys.stderr)

    Editor(path=args.file, theme=args.theme, check=args.check).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
