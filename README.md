# 🌍 Budget Guide — AI Travel Itinerary Planner

An intelligent, budget-aware travel planner powered by Django and the OpenTripMap API. Budget Guide dynamically creates personalized, multi-day itineraries tailored to daily financial limits, user interests, and dietary preferences.

---

## ✨ Features

- **🎒 Intelligent Budget Filtering**: Automatically categorized attractions into **Free**, **Affordable**, and **Skipped** based on daily spending limits.
- **🗺️ Live Geocoding & OpenTripMap API**: Fetches real-time geographical data and attractions worldwide, with robust fallbacks for offline demo reliability.
- **📊 Agent Profile Integration**: Reads traveler profiles directly from Excel data (`Agent Data.xlsx`), mapping individual budgets, allergies, and specific interests (History, Art, Nature, Anime, Tech, Food, etc.).
- **⚡ Dynamic UI & API Output**: Seamless interactive web interface with modern animations, plus native JSON REST API support (`?format=json`).

---

## 🛠️ Tech Stack

- **Backend**: Python 3, Django 4.2+
- **Data Processing**: OpenPyXL (Excel parsing), Requests
- **Frontend**: HTML5, Vanilla CSS3 (Glassmorphism & Modern Styling), JavaScript
- **External APIs**: OpenTripMap REST API, Nominatim Geocoding

---

## 🚀 Getting Started

### Prerequisites
- Python 3.9+ installed on your system.

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/budget_guide.git
cd budget_guide
```

### 2. Set Up Virtual Environment
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Variables (Optional)
Copy the template environment file:
```bash
# On Windows PowerShell
Copy-Item .env.example .env

# On macOS / Linux
cp .env.example .env
```
*Note: The project includes a free fallback API key out of the box so you can run it instantly without mandatory setup!*

### 5. Run the Application
```bash
python manage.py runserver
```

Visit **http://127.0.0.1:8000/** in your browser to start planning itineraries!

---

## 📡 API Usage

You can fetch itinerary data programmatically in structured JSON format by passing `format=json`:

```http
GET /generate/?destination=Tokyo&budget=50&days=3&interests=anime,food&format=json
```

### Sample Response:
```json
{
  "outcome": {
    "status": "success",
    "destination": "Tokyo",
    "daily_budget_usd": 50.0,
    "days": 3,
    "itinerary": [
      {
        "day": 1,
        "theme": "Anime & Cultural Exploration",
        "attractions": [
          {
            "name": "Senso-ji Temple",
            "category": "Free",
            "estimated_cost_usd": 0.0,
            "description": "Tokyo's oldest temple in Asakusa."
          }
        ],
        "daily_total_usd": 18.0
      }
    ]
  }
}
```

---

## 📁 Project Structure

```text
budget_guide/
├── budget_guide/       # Django project configuration & settings
├── planner/            # Main itinerary planning application
│   ├── Static/         # Excel agent data & static assets
│   ├── templates/      # Modern HTML interface
│   ├── agents.py       # Excel spreadsheet parsing & agent profiling
│   ├── services.py     # OpenTripMap API & itinerary builder logic
│   └── views.py        # Web views & JSON API endpoints
├── manage.py           # Django command-line utility
├── requirements.txt    # Python package dependencies
├── .env.example        # Template for environment configuration
└── .gitignore          # Git exclusion rules
```

---

## 📄 License

This project is open-source and available under the MIT License.
