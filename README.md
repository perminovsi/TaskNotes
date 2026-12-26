# TaskNotes

Плагин для Sublime Text 4: заметки по задачам вместо несохранённых безымянных вкладок.

*Sublime Text plugin: `Ctrl+N` opens a topic note or a timestamped scratch file instead of an untitled tab.*

## Как работает

`Ctrl+N` (на macOS `Cmd+N`) открывает список:

| Выбор | Что происходит |
|---|---|
| `+ new topic` | Внизу появляется поле для названия, создаётся файл с датой. Если такая тема уже есть, открывается она |
| `~ temporary` | Создаётся файл без темы |
| Существующая тема | Открывается её файл. Темы идут после двух первых пунктов, свежие сверху |

При открытии выделен `+ new topic`, поэтому новая тема создаётся так: `Ctrl+N`, `Enter`, название, `Enter`.

Название новой темы вводится в нижнее поле, а не в строку поиска списка: она только фильтрует темы.

| Что | Где по умолчанию | Имя файла |
|---|---|---|
| Темы | `~/.notes/tasks` | `2026-12-26_nginx-proxy.md` |
| Временное | `~/.notes/scratch` | `2026-12-26_221530.md` |

Пробелы и символы, недопустимые в именах файлов, заменяются на `-`. Плагин ничего не удаляет.

Файл создаётся сразу, но набранный текст нужно сохранять (`Ctrl+S`).

## Установка

Откройте папку пакетов (`Preferences → Browse Packages`) и склонируйте в неё репозиторий. Имя папки должно быть `TaskNotes`.

```bash
# Linux
git clone https://github.com/perminovsi/TaskNotes.git ~/.config/sublime-text/Packages/TaskNotes
```

Обновление: `git pull` в этой папке.

Вариант через Package Control: команда `Package Control: Add Repository` с адресом репозитория, затем `Package Control: Install Package`.

## Настройки

`Preferences → Package Settings → TaskNotes → Settings`:

```json
{
    "tasks_dir": "~/.notes/tasks",
    "scratch_dir": "~/.notes/scratch"
}
```

Свои значения хранятся в `Packages/User` и при обновлении не теряются.

## Клавиши

Плагин занимает `Ctrl+N`. Обычная пустая вкладка остаётся доступна через `File → New File`.

## Что не делает

Заметки не синхронизируются и не копируются. Настройте это отдельно.

## Тесты

```bash
python3 -m unittest discover -s tests
```

## Лицензия

MIT
