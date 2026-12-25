# Intro

Mix is a font for English text.
Mix shows silent letters in a pale color.
Mix shows the first letter of each word in bold.
Copy and search give the exact text that you type.
Letter widths do not change.

![Mix font example in dark mode](assets/mix-dark.jpg)

## Table of contents

- [Why](#why)
- [Variance](#variance)
- [Installation](#installation)
- [Acknowledgment](#acknowledgment)
- [License](#license)

# Why

Some letters have no sound.
The letter k has no sound in "knight".
The letter g has no sound in "sign".
The letter e has no sound at the end of "virtue".

A reader must know the sound of each word.
Pale silent letters help the reader.
A bold first letter shows the start of a word.
The reader finds the start of each word fast.

The font uses OpenType rules.
The browser or the editor applies the rules.
No JavaScript is necessary.
The text stays normal text.
You can copy the text and paste the text.
You get the exact words that you typed.

# Variance

The font has six settings.
Settings 1 to 4 use a light background.
Settings 5 and 6 use a dark background.

## 1. Mix, light

Silent letters are pale.
The first letter of each word is bold.

![Mix in light mode](assets/mix-light.jpg)

## 2. Fade only, light

Silent letters are pale.
No letter is bold.

![Fade only in light mode](assets/fade-light.jpg)

## 3. Fast only, light

The first letter of each word is bold.
Silent letters have the normal color.

![Fast only in light mode](assets/fast-light.jpg)

## 4. Base, light

No effect is active.
The text has the normal color and weight.

![Base font in light mode](assets/base-light.jpg)

## 5. Mix, dark

Silent letters are pale.
The first letter of each word is bold.
The colors are correct on a dark background.

![Mix in dark mode](assets/mix-dark.jpg)

## 6. Base, dark

No effect is active.
The colors are correct on a dark background.

![Base font in dark mode](assets/base-dark.jpg)

# Installation

## For a web page

1. Copy `Mix-web_mix.ttf` to your web server.
2. Copy `build/fonts/OFL.txt` to your web server.
3. Add this code to your CSS:

```css
@font-face {
    font-family: 'Mix';
    src: url('Mix-web_mix.ttf') format('truetype');
    font-display: swap;
}

@font-palette-values --mix-light {
    font-family: 'Mix';
    base-palette: 0;
    override-colors: 0 rgb(30 30 30 / 0.45);
}

@font-palette-values --mix-dark {
    font-family: 'Mix';
    base-palette: 0;
    override-colors: 0 rgb(224 224 224 / 0.45);
}

body {
    font-family: 'Mix', sans-serif;
    font-palette: --mix-light;
    font-feature-settings: "calt" 1, "fast" 1, "kern" 1, "locl" 1, "liga" 0, "clig" 0;
}
```

4. Use the dark palette value on dark backgrounds.

Notes:

- `"calt" 1` turns on the silent-letter fade.
- `"fast" 1` turns on the bold first letters.
- Set a value to `0` to turn off that effect.

## For a desktop computer

1. Download one font file from the `build/fonts` folder.
   - `Mix.ttf` gives both effects.
   - `FadeOnly.ttf` gives pale silent letters only.
   - `FastOnly.ttf` gives bold first letters only.
2. Install the font file with your operating system:
   - Windows: right-click the file. Select "Install".
   - macOS: open the file. Select "Install Font".
   - Linux: copy the file to `~/.local/share/fonts`. Run `fc-cache -f`.
3. Select the font in your editor.

Desktop apps use the `calt` feature for both effects.
Web pages can also use the separate `fast` feature.

## To build from source

You need Python 3.12 or later.
You need the `fontTools` package.

1. Clone this repository.
2. Download Geist Regular and Geist Bold from the Geist project. See Acknowledgment.
3. Put the two Geist files in the `build/fonts` folder.
4. Set the `PYTHONPATH` variable to `src`:
   - Windows PowerShell: `$env:PYTHONPATH='src'`
   - Linux and macOS: `export PYTHONPATH=src`
5. Run one command:

```sh
python -m pipeline build --profile web_mix
```

Profiles:

- `web_mix` builds `Mix-web_mix.ttf` for web pages.
- `mix_desktop` builds `Mix.ttf` for desktop computers.
- `fade_only` builds `FadeOnly.ttf`.
- `fast_only` builds `FastOnly.ttf`.

To see the specimen page, run `python start_server.py`.
Open `http://localhost:8080/specimen/index.html` in your browser.

# Acknowledgment

Mix uses two projects as masters and data sources.

- Geist font — the base typeface for Mix.
  Regular and Bold outlines come from Geist.
  Project: https://github.com/vercel/geist-font
- CMUdict — the pronunciation dictionary of Carnegie Mellon University.
  The dictionary file is in `data/cmudict-0.7b.txt`.
  Project: https://github.com/cmusphinx/cmudict
  Dictionary page: https://www.speech.cs.cmu.edu/cmu_lex/0.7b/
- SIL International — the author of the Open Font License.
  License text: https://openfontlicense.org
- OpenBionic — an open project with the same reading idea.
  Mix takes the idea only.
  Mix does not copy code or font files from OpenBionic.
  Project: https://github.com/qwerzl/OpenBionic

Bionic Reading is a trademark of its owner.
This project has no connection with that owner.
This project does not use the Bionic Reading font or method.

# License

This repository has three licenses.
Each file set has its own license.

- Code and specimen pages: MIT License. See the `LICENSE` file.
- Font files in `build/fonts`: SIL Open Font License, Version 1.1.
  See `licenses/OFL.txt`.
  The license permits use and modification of the font.
  The license requires a new name for a modified font.
  The new name is Mix.
- Dictionary data in `data/cmudict-0.7b.txt`: CMUdict license from
  Carnegie Mellon University. See `licenses/CMUdict-LICENSE.txt`.

You can use, study, modify, and share this project.
You must keep the license texts with the files.
