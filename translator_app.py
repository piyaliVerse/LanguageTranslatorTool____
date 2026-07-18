import json
import math
import random
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from urllib import parse, request

try:
    import pyttsx3  # type: ignore
except ImportError:  # pragma: no cover - depends on environment
    pyttsx3 = None

try:
    import speech_recognition as sr  # type: ignore
except ImportError:  # pragma: no cover - optional voice input dependency
    sr = None

from app.utils.languages import SUPPORTED_LANGUAGES
from app.utils.text_preprocessing import validate_language_pair, validate_text


class TranslatorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AI Language Translator")
        self.root.geometry("1000x650")
        self.root.minsize(940, 610)
        self.root.configure(bg="#070320")
        self.dark_theme = True
        self.particles: list[list[float]] = []
        self.wave_phase = 0.0
        self.placeholder_active = True
        self.output_placeholder_active = True
        self.history_file = Path(__file__).with_name("translation_history.json")
        self.history_entries: list[dict[str, str]] = []
        self.nav_items: dict[str, tk.Frame] = {}
        self.current_view = "translate"

        self._configure_styles()
        self._load_history()
        self._build_ui()
        self._start_background_animation()

    def _configure_styles(self) -> None:
        self.root.option_add("*Font", "Arial 10")
        self.root.option_add("*TCombobox*Listbox*Font", "Arial 10")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Glass.TCombobox",
            arrowsize=14,
            bordercolor="#34305b",
            lightcolor="#34305b",
            darkcolor="#34305b",
            fieldbackground="#262546",
            background="#262546",
            foreground="#f8f5ff",
            padding=(12, 8),
            relief="flat",
        )
        style.map(
            "Glass.TCombobox",
            background=[("readonly", "#262546")],
            fieldbackground=[("readonly", "#262546")],
            foreground=[("readonly", "#f8f5ff")],
            arrowcolor=[("readonly", "#a8a0d7")],
        )

    def _build_ui(self) -> None:
        self.canvas = tk.Canvas(self.root, bg="#070320", highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)

        self.sidebar = tk.Frame(self.root, bg="#0c0b36", highlightthickness=0)
        self.sidebar.place(x=0, y=0, width=92, relheight=1)

        self.logo = tk.Label(
            self.sidebar,
            text="AI",
            bg="#7b3ff2",
            fg="#ffffff",
            font=("Arial", 21, "bold"),
            width=2,
            height=1,
        )
        self.logo.place(x=29, y=47, width=40, height=40)

        self._nav_item("T", "Translate", 130, active=True, command=self.show_translate_view)
        self._nav_item("H", "History", 214, command=self.show_history_view)
        self._nav_item("*", "Favorites", 286)
        self._nav_item("S", "Settings", 356)
        self._nav_item("i", "About", 426)

        self.dark_button = tk.Button(
            self.sidebar,
            text="Dark Mode",
            bg="#1d1a55",
            fg="#f4f0ff",
            activebackground="#2a266b",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            font=("Arial", 9, "bold"),
            command=self.toggle_theme,
        )
        self.dark_button.place(x=17, rely=1.0, y=-42, width=76, height=26, anchor="sw")

        self.header_title = tk.Label(
            self.root,
            text="AI Language Translator",
            bg="#070320",
            fg="#fc4d9a",
            font=("Arial", 29, "bold"),
            anchor="w",
        )
        self.header_title.place(x=116, y=70)
        self.header_title_prefix = tk.Label(
            self.root,
            text="AI Language",
            bg="#070320",
            fg="#635cff",
            font=("Arial", 29, "bold"),
            anchor="w",
        )
        self.header_title_prefix.place(x=116, y=70)
        self.header_subtitle = tk.Label(
            self.root,
            text="Break the language barrier with AI",
            bg="#070320",
            fg="#a69bc9",
            font=("Arial", 12),
            anchor="w",
        )
        self.header_subtitle.place(x=118, y=116)

        self.theme_button = tk.Button(
            self.root,
            text="Theme",
            bg="#15123a",
            fg="#f8f5ff",
            activebackground="#211c50",
            activeforeground="#ffffff",
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            relief="flat",
            font=("Arial", 9, "bold"),
            command=self.toggle_theme,
        )
        self.theme_button.place(relx=1.0, x=-14, y=70, anchor="ne", width=76, height=34)

        self.card = tk.Frame(self.root, bg="#1b1938", highlightbackground="#2f2a55", highlightthickness=1)
        self.card.place(relx=0.5, rely=0.51, x=92, y=40, anchor="center", width=592, height=380)

        self.card_inner = tk.Frame(self.card, bg="#1b1938")
        self.card_inner.place(x=20, y=18, width=552, height=344)

        self.top_row = tk.Frame(self.card_inner, bg="#1b1938")
        self.top_row.place(x=0, y=0, width=552, height=74)

        self._build_language_selector(self.top_row, "Source Language", 0, "en")
        self._build_language_selector(self.top_row, "Target Language", 1, "fr")

        self.swap_button = tk.Button(
            self.top_row,
            text="<->",
            bg="#8353ff",
            fg="#ffffff",
            activebackground="#fc4d9a",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            relief="flat",
            font=("Arial", 18, "bold"),
            command=self.swap_languages,
        )
        self.swap_button.place(relx=0.5, y=29, anchor="n", width=42, height=42)

        self.input_label = tk.Label(
            self.card_inner,
            text="Enter text",
            fg="#cfc6f3",
            bg="#1b1938",
            font=("Arial", 9, "bold"),
            anchor="w",
        )
        self.input_label.place(x=0, y=86)
        self.voice_button = tk.Button(
            self.card_inner,
            text="Voice",
            bg="#262546",
            fg="#cfc6f3",
            activebackground="#34305b",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            relief="flat",
            font=("Arial", 8, "bold"),
            command=self.listen_for_input,
        )
        self.voice_button.place(x=466, y=82, width=86, height=24)
        self.input_frame = tk.Frame(self.card_inner, bg="#242341", highlightbackground="#34305b", highlightthickness=1)
        self.input_frame.place(x=0, y=108, width=552, height=68)
        self.input_text = tk.Text(
            self.input_frame,
            height=3,
            font=("Arial", 10),
            wrap="word",
            bd=0,
            padx=13,
            pady=11,
            bg="#242341",
            fg="#918ab8",
            insertbackground="#ffffff",
            relief="flat",
        )
        self.input_text.place(x=0, y=0, width=552, height=68)
        self.input_text.insert("1.0", "Type or paste text here...")
        self.input_text.bind("<FocusIn>", self._clear_input_placeholder)
        self.input_text.bind("<FocusOut>", self._restore_input_placeholder)
        self.input_text.bind("<KeyRelease>", self._update_counter)

        self.counter_label = tk.Label(
            self.input_frame,
            text="0/5000",
            bg="#242341",
            fg="#837ca6",
            font=("Arial", 8),
        )
        self.counter_label.place(relx=1.0, x=-14, rely=1.0, y=-10, anchor="se")

        self.output_label = tk.Label(
            self.card_inner,
            text="Translated text",
            fg="#cfc6f3",
            bg="#1b1938",
            font=("Arial", 9, "bold"),
            anchor="w",
        )
        self.output_label.place(x=0, y=198)
        self.copy_button = tk.Button(
            self.card_inner,
            text="Copy",
            bg="#1b1938",
            fg="#a79ed3",
            activebackground="#2c294c",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            font=("Arial", 8, "bold"),
            command=self.copy_result,
        )
        self.copy_button.place(x=418, y=194, width=58, height=24)
        self.speak_button = tk.Button(
            self.card_inner,
            text="Speaker",
            bg="#1b1938",
            fg="#a79ed3",
            activebackground="#2c294c",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            font=("Arial", 8, "bold"),
            command=self.speak_translation,
        )
        self.speak_button.place(x=482, y=194, width=70, height=24)
        self.output_frame = tk.Frame(self.card_inner, bg="#242341", highlightbackground="#34305b", highlightthickness=1)
        self.output_frame.place(x=0, y=220, width=552, height=70)
        self.output_text = tk.Text(
            self.output_frame,
            height=3,
            font=("Arial", 10),
            wrap="word",
            bd=0,
            padx=13,
            pady=12,
            bg="#242341",
            fg="#918ab8",
            insertbackground="#ffffff",
            relief="flat",
        )
        self.output_text.place(x=0, y=0, width=552, height=70)
        self.output_text.insert("1.0", "Your translation will appear here...")
        self.output_text.configure(state="disabled")

        self.translate_button = tk.Button(
            self.card_inner,
            text="Translate",
            bg="#fc4d9a",
            fg="#ffffff",
            activebackground="#6b5cff",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            relief="flat",
            font=("Arial", 10, "bold"),
            command=self.translate_text,
        )
        self.translate_button.place(x=0, y=304, width=552, height=40)

        self.history_panel = tk.Frame(self.root, bg="#1b1938", highlightbackground="#2f2a55", highlightthickness=1)
        self.history_title = tk.Label(
            self.history_panel,
            text="Translation History",
            bg="#1b1938",
            fg="#f8f5ff",
            font=("Arial", 16, "bold"),
            anchor="w",
        )
        self.history_title.place(x=20, y=18, width=330, height=28)
        self.history_hint = tk.Label(
            self.history_panel,
            text="Successful translations will appear here.",
            bg="#1b1938",
            fg="#a69bc9",
            font=("Arial", 9),
            anchor="w",
        )
        self.history_hint.place(x=20, y=48, width=360, height=22)
        self.back_button = tk.Button(
            self.history_panel,
            text="Back",
            bg="#262546",
            fg="#f8f5ff",
            activebackground="#34305b",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            font=("Arial", 9, "bold"),
            command=self.show_translate_view,
        )
        self.back_button.place(x=492, y=20, width=76, height=30)
        self.clear_history_button = tk.Button(
            self.history_panel,
            text="Clear",
            bg="#4b164c",
            fg="#ffffff",
            activebackground="#633062",
            activeforeground="#ffffff",
            bd=0,
            cursor="hand2",
            font=("Arial", 9, "bold"),
            command=self.clear_history,
        )
        self.clear_history_button.place(x=410, y=20, width=70, height=30)
        self.history_list = tk.Frame(self.history_panel, bg="#1b1938")
        self.history_list.place(x=20, y=84, width=548, height=272)

        self.root.bind("<Configure>", self._on_resize)

    def _nav_item(self, icon: str, label: str, y: int, active: bool = False, command=None) -> None:
        bg = "#27146c" if active else "#0c0b36"
        fg = "#ff5ba8" if active else "#8f89b8"
        item = tk.Frame(self.sidebar, bg=bg, highlightthickness=0)
        item.place(x=14, y=y, width=68, height=50)
        icon_label = tk.Label(item, text=icon, bg=bg, fg=fg, font=("Arial", 17, "bold"))
        icon_label.pack(pady=(5, 0))
        text_label = tk.Label(item, text=label, bg=bg, fg=fg, font=("Arial", 8))
        text_label.pack()
        self.nav_items[label.lower()] = item
        if command is not None:
            for widget in (item, icon_label, text_label):
                widget.configure(cursor="hand2")
                widget.bind("<Button-1>", lambda _event, callback=command: callback())

    def _set_active_nav(self, name: str) -> None:
        for key, frame in self.nav_items.items():
            active = key == name
            bg = "#27146c" if active else "#0c0b36"
            fg = "#ff5ba8" if active else "#8f89b8"
            frame.configure(bg=bg)
            for child in frame.winfo_children():
                child.configure(bg=bg, fg=fg)

    def show_translate_view(self) -> None:
        self.current_view = "translate"
        self._set_active_nav("translate")
        self.history_panel.place_forget()
        self.card.place(relx=0.5, rely=0.51, x=92, y=40, anchor="center", width=592, height=380)

    def show_history_view(self) -> None:
        self.current_view = "history"
        self._set_active_nav("history")
        self.card.place_forget()
        self.history_panel.place(relx=0.5, rely=0.51, x=92, y=40, anchor="center", width=592, height=380)
        self.refresh_history()

    def _extract_code(self, display_value: str) -> str:
        if "(" in display_value and display_value.endswith(")"):
            return display_value.rsplit("(", 1)[1][:-1]
        return display_value

    def _build_language_selector(self, parent: tk.Frame, label_text: str, column: int, default_code: str) -> None:
        frame_width = 232
        x = 0 if column == 0 else 320
        frame = tk.Frame(parent, bg="#1b1938")
        frame.place(x=x, y=0, width=frame_width, height=74)
        tk.Label(frame, text=label_text, fg="#cfc6f3", bg="#1b1938", font=("Arial", 9, "bold")).pack(anchor="w", pady=(0, 6))
        values = [(code, name) for code, name in SUPPORTED_LANGUAGES.items() if code != "auto"]
        options = [f"{name} ({code})" for code, name in values]
        codes = [code for code, _ in values]
        combo = ttk.Combobox(frame, state="readonly", values=options, style="Glass.TCombobox")
        combo.pack(fill="x", ipady=5)
        combo.set(options[codes.index(default_code) if default_code in codes else 0])

        if column == 0:
            self.src_var = tk.StringVar(value=default_code)
            self.src_combo = combo
            combo.bind("<<ComboboxSelected>>", lambda _event: self.src_var.set(self._extract_code(combo.get())))
        else:
            self.tgt_var = tk.StringVar(value=default_code)
            self.tgt_combo = combo
            combo.bind("<<ComboboxSelected>>", lambda _event: self.tgt_var.set(self._extract_code(combo.get())))

    def _clear_input_placeholder(self, _event: tk.Event | None = None) -> None:
        if self.placeholder_active:
            self.input_text.delete("1.0", "end")
            self.input_text.configure(fg="#f8f5ff")
            self.placeholder_active = False

    def _restore_input_placeholder(self, _event: tk.Event | None = None) -> None:
        if not self.input_text.get("1.0", "end").strip():
            self.input_text.insert("1.0", "Type or paste text here...")
            self.input_text.configure(fg="#918ab8")
            self.placeholder_active = True
        self._update_counter()

    def _set_output(self, text: str, placeholder: bool = False) -> None:
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", text)
        self.output_text.configure(fg="#918ab8" if placeholder else "#f8f5ff")
        self.output_text.configure(state="disabled")
        self.output_placeholder_active = placeholder

    def _set_input(self, text: str) -> None:
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", text)
        self.input_text.configure(fg="#f8f5ff")
        self.placeholder_active = False
        self._update_counter()

    def _update_counter(self, _event: tk.Event | None = None) -> None:
        text = "" if self.placeholder_active else self.input_text.get("1.0", "end-1c")
        self.counter_label.configure(text=f"{len(text)}/5000")

    def listen_for_input(self) -> None:
        if sr is None:
            messagebox.showinfo(
                "Voice Input",
                "Voice input needs the speech_recognition package. Install SpeechRecognition and PyAudio, then try again.",
            )
            return
        self.voice_button.configure(text="Listening...", state="disabled", bg="#4b164c")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self) -> None:
        try:
            recognizer = sr.Recognizer()
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.6)
                audio = recognizer.listen(source, timeout=6, phrase_time_limit=12)
            spoken_text = recognizer.recognize_google(audio)
            self.root.after(0, lambda: self._finish_voice_input(spoken_text))
        except Exception as exc:  # noqa: BLE001
            self.root.after(0, lambda error=exc: self._voice_input_failed(error))

    def _finish_voice_input(self, spoken_text: str) -> None:
        self._set_input(spoken_text)
        self.voice_button.configure(text="Voice", state="normal", bg="#262546")

    def _voice_input_failed(self, exc: Exception) -> None:
        self.voice_button.configure(text="Voice", state="normal", bg="#262546")
        messagebox.showerror("Voice Input", f"Could not read your voice: {exc}")

    def _translate_via_api(self, text: str, source_lang: str, target_lang: str) -> str:
        url = "https://translate.googleapis.com/translate_a/single"
        params = {
            "client": "gtx",
            "sl": source_lang,
            "tl": target_lang,
            "dt": "t",
            "q": text,
        }
        req = request.Request(f"{url}?{parse.urlencode(params)}")
        with request.urlopen(req, timeout=20) as response:
            payload = json.load(response)
        translated_parts = []
        if isinstance(payload, list) and payload:
            for part in payload[0]:
                if isinstance(part, list) and part:
                    translated_parts.append(part[0])
                elif isinstance(part, str):
                    translated_parts.append(part)
        translated_text = "".join(translated_parts).strip()
        if not translated_text:
            raise RuntimeError("No translation returned by the API.")
        return translated_text

    def translate_text(self) -> None:
        try:
            text = "" if self.placeholder_active else self.input_text.get("1.0", "end")
            normalized_text = validate_text(text, max_length=5000)
            source_lang = self._extract_code(self.src_combo.get())
            target_lang = self._extract_code(self.tgt_combo.get())
            source_lang, target_lang = validate_language_pair(source_lang, target_lang)
            translated = self._translate_via_api(normalized_text, source_lang, target_lang)
            self._set_output(translated)
            self.add_history_entry(normalized_text, translated, source_lang, target_lang)
            self._animate_glow()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Translation Error", str(exc))

    def clear_fields(self) -> None:
        self.input_text.delete("1.0", "end")
        self.placeholder_active = False
        self._restore_input_placeholder()
        self._set_output("Your translation will appear here...", placeholder=True)

    def copy_result(self) -> None:
        result = "" if self.output_placeholder_active else self.output_text.get("1.0", "end").strip()
        if not result:
            messagebox.showinfo("Copy", "There is no translated text to copy.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(result)
        messagebox.showinfo("Copy", "Translated text copied to clipboard.")

    def swap_languages(self) -> None:
        src_value = self.src_combo.get()
        tgt_value = self.tgt_combo.get()
        if src_value and tgt_value:
            self.src_combo.set(tgt_value)
            self.tgt_combo.set(src_value)
            self.src_var.set(self._extract_code(self.src_combo.get()))
            self.tgt_var.set(self._extract_code(self.tgt_combo.get()))

    def speak_translation(self) -> None:
        result = "" if self.output_placeholder_active else self.output_text.get("1.0", "end").strip()
        if not result:
            messagebox.showinfo("Speech", "Translate something first before speaking it.")
            return
        if pyttsx3 is None:
            messagebox.showinfo("Speech", "Text-to-speech is unavailable in this environment. Install pyttsx3 to enable it.")
            return
        try:
            engine = pyttsx3.init()
            engine.say(result)
            engine.runAndWait()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Speech Error", f"Text-to-speech failed: {exc}")

    def add_history_entry(self, source_text: str, translated_text: str, source_lang: str, target_lang: str) -> None:
        entry = {
            "source_text": source_text,
            "translated_text": translated_text,
            "source_lang": source_lang,
            "target_lang": target_lang,
        }
        self.history_entries.insert(0, entry)
        self.history_entries = self.history_entries[:20]
        self._save_history()
        if self.current_view == "history":
            self.refresh_history()

    def refresh_history(self) -> None:
        for child in self.history_list.winfo_children():
            child.destroy()
        if not self.history_entries:
            empty = tk.Label(
                self.history_list,
                text="No translations yet.",
                bg="#1b1938",
                fg="#a69bc9",
                font=("Arial", 11, "bold"),
            )
            empty.place(relx=0.5, rely=0.45, anchor="center")
            return

        for index, entry in enumerate(self.history_entries[:5]):
            y = index * 48
            item = tk.Frame(self.history_list, bg="#242341", highlightbackground="#34305b", highlightthickness=1)
            item.place(x=0, y=y, width=548, height=40)
            lang_label = f"{entry['source_lang']} -> {entry['target_lang']}"
            source_preview = self._shorten(entry["source_text"], 34)
            translated_preview = self._shorten(entry["translated_text"], 34)
            tk.Label(
                item,
                text=lang_label,
                bg="#242341",
                fg="#ff7add",
                font=("Arial", 8, "bold"),
                anchor="w",
            ).place(x=10, y=4, width=76, height=14)
            tk.Label(
                item,
                text=f"{source_preview}  ->  {translated_preview}",
                bg="#242341",
                fg="#f8f5ff",
                font=("Arial", 9),
                anchor="w",
            ).place(x=92, y=5, width=330, height=28)
            open_button = tk.Button(
                item,
                text="Open",
                bg="#8353ff",
                fg="#ffffff",
                activebackground="#fc4d9a",
                activeforeground="#ffffff",
                bd=0,
                cursor="hand2",
                font=("Arial", 8, "bold"),
                command=lambda chosen=entry: self.open_history_entry(chosen),
            )
            open_button.place(x=476, y=7, width=56, height=24)

    def open_history_entry(self, entry: dict[str, str]) -> None:
        self.show_translate_view()
        self._set_input(entry["source_text"])
        self._set_output(entry["translated_text"])
        self._set_combo_by_code(self.src_combo, entry["source_lang"])
        self._set_combo_by_code(self.tgt_combo, entry["target_lang"])

    def clear_history(self) -> None:
        self.history_entries.clear()
        self._save_history()
        self.refresh_history()

    def _load_history(self) -> None:
        if not self.history_file.exists():
            return
        try:
            payload = json.loads(self.history_file.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                return
            valid_entries = []
            for entry in payload:
                if not isinstance(entry, dict):
                    continue
                if {"source_text", "translated_text", "source_lang", "target_lang"} <= set(entry):
                    valid_entries.append(
                        {
                            "source_text": str(entry["source_text"]),
                            "translated_text": str(entry["translated_text"]),
                            "source_lang": str(entry["source_lang"]),
                            "target_lang": str(entry["target_lang"]),
                        }
                    )
            self.history_entries = valid_entries[:20]
        except Exception:
            self.history_entries = []

    def _save_history(self) -> None:
        try:
            self.history_file.write_text(json.dumps(self.history_entries, indent=2), encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            messagebox.showwarning("History", f"Could not save history: {exc}")

    def _set_combo_by_code(self, combo: ttk.Combobox, code: str) -> None:
        for value in combo["values"]:
            if str(value).endswith(f"({code})"):
                combo.set(value)
                break

    def _shorten(self, text: str, limit: int) -> str:
        compact = " ".join(text.split())
        if len(compact) <= limit:
            return compact
        return f"{compact[: limit - 3]}..."

    def _animate_glow(self) -> None:
        self.root.after(90, lambda: self.translate_button.configure(bg="#6b5cff"))
        self.root.after(190, lambda: self.translate_button.configure(bg="#ba54db"))
        self.root.after(290, lambda: self.translate_button.configure(bg="#fc4d9a"))

    def toggle_theme(self) -> None:
        self.dark_theme = not self.dark_theme
        if self.dark_theme:
            self.root.configure(bg="#070320")
            self.canvas.configure(bg="#070320")
            self.dark_button.configure(text="Dark Mode", bg="#1d1a55", fg="#f4f0ff")
            self.theme_button.configure(bg="#15123a", fg="#f8f5ff")
        else:
            self.root.configure(bg="#f5f3ff")
            self.canvas.configure(bg="#f5f3ff")
            self.dark_button.configure(text="Light Mode", bg="#ddd6fe", fg="#24123f")
            self.theme_button.configure(bg="#ede9fe", fg="#24123f")
        self._draw_background()

    def _start_background_animation(self) -> None:
        width = max(self.root.winfo_width(), 1000)
        height = max(self.root.winfo_height(), 650)
        self.particles = []
        for _ in range(58):
            self.particles.append(
                [
                    random.uniform(105, width - 25),
                    random.uniform(50, height - 80),
                    random.uniform(0.9, 1.9),
                    random.uniform(-0.08, 0.08),
                    random.uniform(-0.05, 0.05),
                    random.uniform(0.6, 1.6),
                ]
            )
        self._animate_background()

    def _draw_gradient(self, width: int, height: int) -> None:
        if self.dark_theme:
            top = (7, 3, 32)
            bottom = (14, 5, 44)
        else:
            top = (245, 243, 255)
            bottom = (231, 229, 255)
        steps = 70
        for i in range(steps):
            ratio = i / max(steps - 1, 1)
            r = int(top[0] + (bottom[0] - top[0]) * ratio)
            g = int(top[1] + (bottom[1] - top[1]) * ratio)
            b = int(top[2] + (bottom[2] - top[2]) * ratio)
            y0 = int(height * i / steps)
            y1 = int(height * (i + 1) / steps) + 1
            self.canvas.create_rectangle(92, y0, width, y1, fill=f"#{r:02x}{g:02x}{b:02x}", outline="")

    def _draw_background(self) -> None:
        self.canvas.delete("all")
        width = max(self.root.winfo_width(), 1000)
        height = max(self.root.winfo_height(), 650)
        self._draw_gradient(width, height)
        self.canvas.create_rectangle(0, 0, 92, height, fill="#0c0b36" if self.dark_theme else "#ede9fe", outline="")

        if self.dark_theme:
            self.canvas.create_oval(560, -120, width + 130, 380, fill="#100631", outline="")
            self.canvas.create_oval(width - 240, 70, width + 80, 305, fill="#23073f", outline="", stipple="gray25")
        else:
            self.canvas.create_oval(560, -120, width + 130, 380, fill="#ede9fe", outline="")
            self.canvas.create_oval(width - 240, 70, width + 80, 305, fill="#ddd6fe", outline="")

        self._draw_wave(width, 119, "#7334ff", 0.18)
        self._draw_wave(width, 458, "#7830df", 0.35)

        for particle in self.particles:
            x, y, radius, _, _, twinkle = particle
            alpha_color = "#ffffff" if self.dark_theme else "#8b5cf6"
            self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=alpha_color, outline="")
            if twinkle > 1.2 and self.dark_theme:
                self.canvas.create_oval(x - 3.5, y - 3.5, x + 3.5, y + 3.5, outline="#4b43ff")

    def _draw_wave(self, width: int, base_y: int, color: str, speed: float) -> None:
        for line in range(13):
            points = []
            for x in range(92, width + 10, 14):
                offset = math.sin((x * 0.018) + self.wave_phase * speed + line * 0.32)
                y = base_y + offset * (16 + line * 0.6) + line * 2.2
                if base_y < 200:
                    y += (x - 620) * -0.028
                else:
                    y += (x - 430) * 0.035
                points.extend([x, y])
            self.canvas.create_line(points, fill=color, width=1, smooth=True, stipple="gray50")


    def _animate_background(self) -> None:
        if not self.root.winfo_exists():
            return
        width = max(self.root.winfo_width(), 1000)
        height = max(self.root.winfo_height(), 650)
        for particle in self.particles:
            particle[0] += particle[3]
            particle[1] += particle[4]
            if particle[0] < 98:
                particle[0] = width - 12
            elif particle[0] > width + 12:
                particle[0] = 104
            if particle[1] < 10:
                particle[1] = height - 10
            elif particle[1] > height + 10:
                particle[1] = 12
        self.wave_phase += 1.0
        self._draw_background()
        self.root.after(45, self._animate_background)

    def _on_resize(self, _event: tk.Event | None = None) -> None:
        self.root.after_idle(self._draw_background)


def main() -> None:
    root = tk.Tk()
    TranslatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
