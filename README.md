# Local Wallpaper

This is a Ulauncher extension to search and set local wallpapers.

## Table of Contents

- [Local Wallpaper](#local-wallpaper)
  - [Screenshot](#screenshot)
  - [Installation](#installation)
    - [Requirements](#requirements)
    - [Ulauncher's GUI](#ulaunchers-gui)
    - [Manually from source](#manually-from-source)
  - [Configuration](#configuration)
  - [Usage](#usage)
  - [License](#license)

## Screenshot

![Screenshot](images/screenshot.png)

## Installation

### Requirements

- Pillow

### Ulauncher's GUI

1. Open Ulauncher's settings and the "Extensions" tab
2. Click "Add extension" button
3. Paste this URL: `https://github.com/iguruspain/ulauncher-local-wallpaper`
4. Click "Add" button – the extension will be installed

### Manually from source

The extensions' directory is located at: `$HOME/.local/share/ulauncher/extensions`

Go to that location, and while being inside, just `git clone` this repository.

## Configuration

In Ulauncher's settings, you can custom some settings:
- Keyword
  - default: `lw`
- Result Limit
  - default: `10`
- Wallpaper Directory
  - default: `~/Pictures/Wallpapers`
- Desktop Environment
  - default: `KDE Plasma`
- Custom Command
  - default: ``

## Usage

To search for a wallpaper, use the keyword (default is `lw`), then type/paste to search one particular wallpaper.

The first word allow you to search through your wallpapers name.
If no more text is given, default arguments are used to run the script. If not, use the text given as arguments.

Just click/press ENTER to set the wallpaper and trigger the custom command.

## License

[MIT License](LICENSE)
