<p align="center"><img src="https://raw.githubusercontent.com/kukirmash/YouLoad/e08c39f3f0f67717158f1d95b6ad4927a406a7d3/youload.svg" width="80" height="80" alt="YouLoad"></p>
<h1 align="center">YouLoad</h1>
<p align="center"><a href="#english">English</a> · <a href="#русский">Русский</a></p>

<p align="center"><img src="https://raw.githubusercontent.com/kukirmash/YouLoad/e08c39f3f0f67717158f1d95b6ad4927a406a7d3/docs/youload.png" width="620" alt="YouLoad window with clip times, quality, format and destination folder."></p>

## English

Download a full YouTube video or save just the part you need. Paste a link, choose a format and save the result to your folder. The app’s interface is in Russian.

### System Requirements

- A Linux desktop. YouLoad has been tested on CachyOS with Hyprland.
- An internet connection and enough free space in the destination folder for the video and temporary files.

### Required Dependencies

| Software | Used for |
| --- | --- |
| Python 3, PyGObject, GTK 4.20 or later | Running the app and displaying its window |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp), yt-dlp-ejs, Deno | Getting video and audio streams from YouTube |
| [FFmpeg](https://ffmpeg.org/) (`ffmpeg` and `ffprobe`) | Reading media information, cutting clips and merging video with audio |
| Git | Cloning the repository for installation |

On CachyOS or Arch Linux, install the packages with:

```sh
sudo pacman -S --needed git python python-gobject gtk4 yt-dlp yt-dlp-ejs deno ffmpeg
```

### Manual Installation

```sh
git clone https://github.com/kukirmash/YouLoad.git
cd YouLoad
./install.sh
```

The installer runs as your user. Launch `~/.local/bin/youload` directly, or open **YouLoad** from the applications menu if `~/.local/bin` is in your desktop session’s `PATH`.

### Download a Video

1. Paste a YouTube video or Shorts link. Short `youtu.be` links work too.
2. Leave both time fields empty for the full video. For a clip, enter a start and end time (for example, `01:20` to `01:45`), or set just one boundary.
3. Choose **MKV** or **MP4**. Keep the highest available quality or limit the resolution to 1080p, 720p, 480p or 360p.
4. Click **Папка назначения** (destination folder) to choose where to save the file. YouLoad remembers your choice.
5. Click **Скачать** (download). The same button lets you cancel a download in progress.

**Need a precise cut?** Enable **Точная обрезка с перекодированием** to re-encode the clip. This takes longer, but lets the clip start between keyframes.

---

## Русский

Скачайте видео с YouTube целиком или сохраните нужный фрагмент. Вставьте ссылку, выберите формат и укажите папку для сохранения.

### Системные требования

- Linux с графическим окружением. Приложение проверено на CachyOS с Hyprland.
- Подключение к интернету и свободное место в папке назначения для видео и временных файлов.

### Необходимые зависимости

| Компонент | Для чего нужен |
| --- | --- |
| Python 3, PyGObject, GTK версии 4.20 или новее | Запуск приложения и отображение окна |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp), yt-dlp-ejs, Deno | Получение видео и звука с YouTube |
| [FFmpeg](https://ffmpeg.org/) (`ffmpeg` и `ffprobe`) | Чтение сведений о видео, обрезка и объединение видео со звуком |
| Git | Клонирование репозитория для установки |

Команда для CachyOS и Arch Linux:

```sh
sudo pacman -S --needed git python python-gobject gtk4 yt-dlp yt-dlp-ejs deno ffmpeg
```

### Самоустановка

```sh
git clone https://github.com/kukirmash/YouLoad.git
cd YouLoad
./install.sh
```

Установщик запускается от имени текущего пользователя. Откройте приложение командой `~/.local/bin/youload` или выберите **YouLoad** в меню приложений, если `~/.local/bin` входит в `PATH` графической сессии.

### Как скачать видео

1. Вставьте ссылку на видео или Shorts. Короткие ссылки `youtu.be` тоже подходят.
2. Оставьте оба поля времени пустыми для загрузки целиком. Для фрагмента укажите начало и конец, например `01:20` и `01:45`. Можно задать только одну границу.
3. Выберите **MKV** или **MP4**. Оставьте максимальное доступное качество или ограничьте разрешение до 1080p, 720p, 480p или 360p.
4. Нажмите **«Папка назначения»**, чтобы выбрать, куда сохранить файл. YouLoad запомнит выбор.
5. Нажмите **«Скачать»**. Во время загрузки эта же кнопка позволяет её отменить.

**Нужна точная обрезка?** Включите **«Точная обрезка с перекодированием»**, если фрагмент должен начинаться между ключевыми кадрами. Сохранение займёт больше времени.
