
# Sakhi – Your Everyday Money Companion 🌸

Sakhi is a multilingual, voice-first financial companion designed to make everyday money management easier and more accessible, especially for rural women and people who face language and literacy barriers.

Built for the Sarvam AI Year-End Hackathon 2026.

## 🌱 Problem

Many people face difficulties managing their everyday finances because of language barriers, limited financial literacy, and complicated financial applications.

Sakhi aims to make money management simpler through regional languages, voice interaction, and an easy-to-use interface.

## 💡 Solution

Sakhi provides a simple platform to record income and expenses, understand everyday money management, and work towards savings goals.

## ✨ Features

- User registration and login using phone number and password.
- Multilingual interface supporting eight Indian languages.
- Voice-based transaction entry.
- AI-powered transaction interpretation.
- Income, expenses, and balance tracking.
- Savings goals and progress tracking.
- Financial learning lessons.
- AI-powered Sakhi Mentor.
- Voice-based interaction with the AI Mentor.
- Account management and password updates.

## 🗣️ Supported Languages

- English
- Tamil
- Hindi
- Telugu
- Kannada
- Malayalam
- Bengali
- Marathi

## 🤖 Sarvam AI Integration

Sakhi uses Sarvam AI products:

1. **Sarvam 105B** – Powers the AI Mentor and natural-language transaction interpretation.
2. **Mayura / Sarvam Translate** – Supports multilingual translation.

These integrations help users interact with Sakhi using familiar Indian languages.

## 🛠️ Technology Stack

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Sarvam AI API
- Sarvam AI Python SDK

## 📂 Project Structure

```text
Sakhi/
│
├── app.py
├── requirements.txt
├── .gitignore
│
├── services/
│   ├── __init__.py
│   └── sarvam_service.py
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
└── templates/
    ├── index.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    └── account.html
```

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/akshaya718/Sakhi.git
cd Sakhi
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root.

Add:

```env
FLASK_SECRET_KEY=replace_with_a_secure_random_secret
SARVAM_API_KEY=your_sarvam_api_key
```

Never publish your actual API keys or secret values.

### 6. Run the application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## 🔐 Security

- API credentials are stored in environment variables.
- Passwords are stored using password hashing.
- Login-protected routes restrict access to user information.
- Users are reminded not to share PINs, OTPs, passwords, or bank credentials.

## 🎯 Hackathon Track

**Resolution 03 – Save More Money**

Sakhi helps people understand their everyday spending, track their savings goals, and develop better money-management habits.

## 👩‍💻 Developer

**Akshaya S**

GitHub: https://github.com/akshaya718

## 🌸 Our Vision

Making everyday financial knowledge accessible through simple conversations, familiar languages, and inclusive technology.
