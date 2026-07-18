# AI Language Translator

A desktop language translator app built with Python and Tkinter. It includes a dark AI-style interface, language selection, text translation, text-to-speech, voice input, and saved translation history.

## Features

- Translate text between supported languages
- Swap source and target languages
- Voice input for typing by speech
- Speaker button to read translated text aloud
- Copy translated text to clipboard
- Translation history with open and clear actions
- Dark themed desktop UI

## Requirements

- Python 3.10 or newer
- Internet connection for translation and speech recognition
- Microphone access for voice input

Install dependencies:

```bash
pip install -r "requirements (1).txt"
```

If `PyAudio` fails to install on Windows, install it separately using a compatible wheel or your Python package manager, then run the command again.

## Run The App

```bash
python translator_app.py
```

If `python` is not recognized, run it from your IDE or use the full path to your installed Python executable.

## Project Structure

```text
translator_app.py          Main Tkinter desktop app
text_preprocessing.py      Text validation and preprocessing helpers
languages.py               Supported language definitions
config.py                  App configuration helpers
exceptions.py              Custom exceptions
logging_config.py          Logging setup
test_text_preprocessing.py Tests for preprocessing logic
app/                       Utility package used by the app
```

## Notes

The app creates `translation_history.json` automatically to save translation history. This file is local user data and should not be committed to GitHub.

Recommended `.gitignore` entries:

```gitignore
venv/
.venv/
__pycache__/
*.pyc
translation_history.json
.env
```
