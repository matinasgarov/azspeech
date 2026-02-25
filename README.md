# 🎙️ AzSpeech — PDF to Azerbaijani Voice

A desktop application that reads text from a PDF file and converts it to natural **Azerbaijani speech** using Microsoft Edge Neural TTS voices.

Built with Python and Tkinter. No paid API keys required.

---

## ✨ Features

- 📄 Upload any PDF and extract its text instantly
- ✏️ **Editable text area** — delete, modify or add text before converting
- 🔊 Two native Azerbaijani neural voices:
  - `Babək` — Male (`az-AZ-BabekNeural`)
  - `Banu` — Female (`az-AZ-BanuNeural`)
- 💾 Save output as an `.mp3` file
- ▶️ Play audio directly in the app (non-blocking)
- 🖤 Clean dark UI with gray tones

---

## 🖥️ Screenshot

> Coming soon

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/matinasgarov/azspeech.git
cd azspeech
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the app

```bash
python azerbaijani_pdf_tts.py
```

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `pypdf` | Extract text from PDF files |
| `edge-tts` | Microsoft Edge Neural TTS engine |
| `pygame` | Audio playback |

> ⚠️ An **internet connection** is required for voice synthesis — Microsoft's servers process the text-to-speech conversion.

---

## 🗣️ Available Voices

| Name | Gender | Voice ID |
|---|---|---|
| Babək | Male | `az-AZ-BabekNeural` |
| Banu | Female | `az-AZ-BanuNeural` |

---

## 📋 How to Use

1. Click **"PDF Yüklə"** and select your PDF file
2. The extracted text will appear in the editor
3. Edit the text if needed (remove unwanted parts, fix errors)
4. Select a voice from the dropdown
5. Click **"Nitqə Çevir"** to generate the MP3
6. Click **"MP3 Saxla"** to save it, or **"Oxu"** to listen immediately

---

## 🌐 Language Support

This app is specifically built for **Azerbaijani (az-AZ)**. The UI labels are in Azerbaijani. Voice synthesis supports the full Azerbaijani alphabet including characters like `ə`, `ğ`, `ı`, `ö`, `ü`, `ç`, `ş`.

---

## 📄 License

MIT License — feel free to use, modify and distribute.

---

## 👤 Author

**Matin Asgarov**
GitHub: [@matinasgarov](https://github.com/matinasgarov)
