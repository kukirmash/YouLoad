#!/usr/bin/python3
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango


QUALITIES = ("Максимальное", "До 1080p", "До 720p", "До 480p", "До 360p")
HEIGHTS = (None, 1080, 720, 480, 360)
FORMATS = ("MKV", "MP4")
CSS = b"""
window.youload { background: #202021; color: #eeeae4; }
.brand { font-size: 19px; font-weight: 750; letter-spacing: -0.5px; }
.card { padding: 8px; }
.caption { color: #bab7b3; font-size: 13px; }
button.location { color: #dedad4; background: #252526; border: 1px solid #484849;
  border-radius: 14px; padding: 8px 13px; box-shadow: none; }
button.location:hover { background: #303031; }
.youload entry, .youload dropdown > button {
  color: #f0ede8; background: #252526; border: 1px solid #484849;
  border-radius: 14px; min-height: 38px; padding: 0 13px; box-shadow: none;
}
.youload entry { font-family: monospace; }
.youload entry:focus-within, .youload dropdown > button:focus-visible { outline: 2px solid #bcb8ae; outline-offset: -2px; }
.youload entry placeholder { color: #92908e; }
.youload checkbutton { color: #dedad4; }
.youload separator { background: #39393a; min-height: 1px; }
button.download { background: #eeeae4; color: #19191a; border: 0; border-radius: 24px; min-height: 40px; font-weight: bold; box-shadow: none; }
button.download:hover { background: #fffdf8; }
button.download:active { background: #d3cfc8; }
.status { color: #d9d5ce; font-size: 13px; }
.status.error { color: #ffada6; }
.youload progressbar trough { background: #363637; min-height: 4px; }
.youload progressbar progress { background: #d9d5cc; min-height: 4px; }
"""


def video_url(text):
    text = text.strip()
    if "://" not in text:
        text = "https://" + text
    try:
        url = urlsplit(text)
        host = url.hostname
    except ValueError:
        host = None
    video_id = ""
    if host and url.scheme in ("https", "http"):
        parts = url.path.strip("/").split("/")
        if host in ("youtu.be", "www.youtu.be"):
            video_id = parts[0]
        elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
            if parts == ["watch"]:
                video_id = parse_qs(url.query).get("v", [""])[0]
            elif len(parts) == 2 and parts[0] in ("shorts", "live", "embed"):
                video_id = parts[1]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{11}", video_id):
        raise ValueError("Вставьте ссылку на видео YouTube или Shorts.")
    return "https://www.youtube.com/watch?v=" + video_id


def seconds(text):
    text = text.strip()
    if not text:
        return None
    if not re.fullmatch(r"[0-9]{1,6}(?::[0-5][0-9]){0,2}", text):
        raise ValueError("Укажите время в формате ЧЧ:ММ:СС, ММ:СС или в секундах.")
    total = 0
    for part in text.split(":"):
        total = total * 60 + int(part)
    return total


def download_args(url, start, end, height, container, exact, folder):
    url = video_url(url)
    start, end = seconds(start), seconds(end)
    if end is not None and end <= (start or 0):
        raise ValueError("Конец фрагмента должен быть позже начала.")
    limit = f"[height<={height}]" if height else ""
    suffix = f" [{height}p]" if height else " [max]"
    args = [
        "yt-dlp", "--ignore-config", "--no-playlist", "--no-simulate",
        "--newline", "--no-quiet", "--progress", "--progress-delta", "0.5", "--color", "never",
        "--progress-template", "download:YL_PERCENT:%(progress._percent_str)s",
        "--print", "after_move:YL_FILE:%(filepath)j",
        "-f", f"bv{limit}+ba/b{limit}", "--merge-output-format", container,
        "--remux-video", container, "-P", str(folder),
    ]
    if start is not None or end is not None:
        stop = end if end is not None else "inf"
        args.extend(["--download-sections", f"*{start or 0}-{stop}"])
        suffix += f" [{start or 0}-{stop}]"
        if exact:
            args.append("--force-keyframes-at-cuts")
            suffix += " [exact]"
    # Keep intermediate downloads for different container choices separate, too.
    template = f"%(title).100B [%(id)s]{suffix} [{container}].%(ext)s"
    return [*args, "-o", template, "--", url]


def field(caption, widget):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    label = Gtk.Label(label=caption, xalign=0)
    label.add_css_class("caption")
    label.set_mnemonic_widget(widget)
    box.append(label)
    box.append(widget)
    return box


def saved_folder(config):
    try:
        value = json.loads(config.read_text(encoding="utf-8"))
        if isinstance(value, str) and Path(value).is_absolute():
            return Path(value)
    except (OSError, ValueError):
        pass
    return Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_VIDEOS)
                or Path.home() / "Videos")


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="YouLoad")
        self.add_css_class("youload")
        self.set_default_size(620, -1)
        self.process = None
        self.pulse_id = 0
        self.closing = False
        self.config = Path(GLib.get_user_config_dir()) / "youload" / "folder.json"
        self.folder = saved_folder(self.config)

        self.set_titlebar(Gtk.Box(visible=False))
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        card.add_css_class("card")
        self.set_child(card)

        header = Gtk.WindowHandle()
        row = Gtk.Box()
        row.append(Gtk.WindowControls(side=Gtk.PackType.START))
        brand = Gtk.Box(spacing=8, hexpand=True)
        logo = Gtk.Image.new_from_icon_name("youload")
        logo.set_pixel_size(32)
        brand.append(logo)
        name = Gtk.Label(label="YouLoad")
        name.add_css_class("brand")
        brand.append(name)
        row.append(brand)
        row.append(Gtk.WindowControls(side=Gtk.PackType.END))
        header.set_child(row)
        card.append(header)
        self.form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card.append(self.form)
        self.url = Gtk.Entry(placeholder_text="https://www.youtube.com/watch?v=…")
        self.url.set_input_purpose(Gtk.InputPurpose.URL)
        self.url.connect("activate", lambda *_: self.download())
        self.form.append(field("Ссылка на YouTube", self.url))

        grid = Gtk.Grid(column_spacing=12, row_spacing=14, column_homogeneous=True)
        self.start = Gtk.Entry(placeholder_text="00:00:00")
        self.end = Gtk.Entry(placeholder_text="До конца видео")
        self.quality = Gtk.DropDown.new_from_strings(QUALITIES)
        self.container = Gtk.DropDown.new_from_strings(FORMATS)
        for i, (caption, widget) in enumerate((
            ("Начало фрагмента", self.start), ("Конец фрагмента", self.end),
            ("Качество", self.quality), ("Формат", self.container),
        )):
            grid.attach(field(caption, widget), i % 2, i // 2, 1, 1)
        self.form.append(grid)
        self.exact = Gtk.CheckButton(label="Точная обрезка с перекодированием")
        self.exact.set_sensitive(False)
        for entry in (self.start, self.end):
            entry.connect("changed", self.range_changed)
        self.form.append(self.exact)

        location = Gtk.Box(spacing=8)
        location.append(Gtk.Image.new_from_icon_name("folder-symbolic"))
        self.folder_label = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE)
        location.append(self.folder_label)
        location.append(Gtk.Image.new_from_icon_name("document-open-symbolic"))
        self.folder_button = Gtk.Button(child=location)
        self.folder_button.add_css_class("location")
        self.folder_button.connect("clicked", self.choose_folder)
        self.show_folder()
        self.form.append(field("Папка назначения", self.folder_button))
        card.append(Gtk.Separator())
        self.status = Gtk.Label(wrap=True, xalign=0, selectable=True, visible=False)
        self.status.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.status.set_max_width_chars(58)
        self.status.add_css_class("status")
        card.append(self.status)
        self.bar = Gtk.ProgressBar(visible=False)
        card.append(self.bar)
        self.button = Gtk.Button(label="Скачать")
        self.button.add_css_class("download")
        self.button.connect("clicked", self.clicked)
        card.append(self.button)
        self.connect("close-request", self.close_requested)

    def show_folder(self):
        display_path = self.folder
        if self.folder.is_relative_to(Path.home()):
            display_path = Path("~") / self.folder.relative_to(Path.home())
        self.folder_label.set_label(str(display_path))
        self.folder_button.set_tooltip_text(f"Выбрать папку · {self.folder}")

    def choose_folder(self, *_):
        dialog = Gtk.FileDialog(title="Выберите папку назначения", accept_label="Выбрать")
        initial = self.folder if self.folder.is_dir() else Path.home()
        dialog.set_initial_folder(Gio.File.new_for_path(str(initial)))
        dialog.select_folder(self, None, self.folder_chosen)

    def folder_chosen(self, dialog, result):
        try:
            selected = dialog.select_folder_finish(result)
        except GLib.Error as exc:
            if not exc.matches(Gtk.DialogError.quark(), Gtk.DialogError.DISMISSED):
                self.message(f"Не удалось выбрать папку: {exc.message}", error=True)
            return
        path = selected.get_path()
        if path is None:
            self.message("Выберите папку на подключённом диске.", error=True)
            return
        self.folder = Path(path)
        self.show_folder()
        self.status.set_visible(False)
        try:
            self.config.parent.mkdir(parents=True, exist_ok=True)
            GLib.file_set_contents(str(self.config), json.dumps(path).encode())
        except (OSError, GLib.Error) as exc:
            self.message(f"Папка выбрана, но не запомнена: {exc}", error=True)

    def range_changed(self, *_):
        self.exact.set_sensitive(bool(self.start.get_text().strip() or self.end.get_text().strip()))

    def message(self, text, error=False):
        self.status.set_label(text)
        self.status.set_visible(True)
        if error:
            self.status.add_css_class("error")
        else:
            self.status.remove_css_class("error")

    def clicked(self, *_):
        if self.process is None:
            self.download()
        else:
            self.cancel()

    def download(self):
        if self.process is not None:
            return
        try:
            args = download_args(self.url.get_text(), self.start.get_text(), self.end.get_text(),
                                 HEIGHTS[self.quality.get_selected()],
                                 FORMATS[self.container.get_selected()].lower(),
                                 self.exact.get_active(), self.folder)
            for program in ("yt-dlp", "ffmpeg", "ffprobe"):
                if not shutil.which(program):
                    raise ValueError(f"Не найден {program}. Установите пакеты yt-dlp и ffmpeg.")
            self.folder.mkdir(parents=True, exist_ok=True)
            self.process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            text=True, errors="replace", start_new_session=True,
                                            stdin=subprocess.DEVNULL)
        except (ValueError, OSError) as exc:
            self.message(str(exc), error=True)
            return
        self.cancelled = False
        self.form.set_sensitive(False)
        self.button.set_label("Отменить")
        self.message("Получаем информацию о видео…")
        self.bar.set_visible(True)
        self.pulse_id = GLib.timeout_add(120, self.pulse)
        threading.Thread(target=self.monitor, args=(self.process,), daemon=True).start()

    def pulse(self):
        self.bar.pulse()
        return True

    def stop_pulse(self):
        if self.pulse_id:
            GLib.source_remove(self.pulse_id)
            self.pulse_id = 0

    def monitor(self, process):
        filename = ""
        detail = ""
        with process.stdout as output:
            for line in output:
                line = line.strip()
                if line.startswith("YL_FILE:"):
                    filename = json.loads(line.removeprefix("YL_FILE:"))
                elif line.startswith("YL_PERCENT:"):
                    match = re.search(r"(\d+(?:\.\d+)?)%", line)
                    if match:
                        GLib.idle_add(self.progress, float(match[1]))
                elif "ERROR:" in line:
                    detail = line.partition("ERROR:")[2].strip()
                elif line.startswith("[download] Destination:"):
                    GLib.idle_add(self.stage, "Скачиваем видео…")
                elif line.startswith(("[Merger]", "[VideoRemuxer]")):
                    GLib.idle_add(self.stage, "Сохраняем файл…")
        result = process.wait()
        GLib.idle_add(self.finished, result, filename, detail)

    def stage(self, text):
        if not self.cancelled:
            self.message(text)
            if not self.pulse_id:
                self.pulse_id = GLib.timeout_add(120, self.pulse)

    def progress(self, percent):
        if not self.cancelled:
            self.stop_pulse()
            self.bar.set_fraction(min(1.0, percent / 100))
            self.message(f"Скачиваем видео… {percent:.0f}%")

    def cancel(self):
        self.cancelled = True
        self.button.set_sensitive(False)
        self.message("Отменяем загрузку…")
        try:
            os.killpg(self.process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass

    def finished(self, result, filename, detail):
        self.process = None
        self.stop_pulse()
        if self.closing:
            self.close()
            return
        self.bar.set_visible(False)
        self.form.set_sensitive(True)
        self.button.set_sensitive(True)
        self.button.set_label("Скачать")
        if self.cancelled:
            self.message("Загрузка отменена.")
        elif result == 0 and filename and Path(filename).is_file():
            self.message(f"Сохранено: {Path(filename).name}")
        else:
            self.message("Не удалось скачать видео. " + (detail or "Проверьте ссылку и подключение."),
                         error=True)

    def close_requested(self, *_):
        if self.process is not None:
            self.closing = True
            self.cancel()
            return True
        return False


def activate(app):
    if window := app.get_active_window():
        window.present()
        return
    Gtk.Settings.get_default().set_property("gtk-interface-color-scheme", Gtk.InterfaceColorScheme.DARK)
    Gtk.Window.set_default_icon_name("youload")
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), provider,
                                              Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    Window(app).present()


if __name__ == "__main__":
    GLib.set_application_name("YouLoad")
    app = Gtk.Application(application_id="io.github.youload.YouLoad",
                          flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    app.connect("activate", activate)
    sys.exit(app.run(sys.argv))
