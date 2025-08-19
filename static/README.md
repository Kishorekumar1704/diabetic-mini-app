# 🧠 Diabetes Prediction Web App with PDF Report & AI Explanation

This web app predicts whether a person is diabetic based on medical parameters. It uses a machine learning model, provides AI-powered explanations, generates professional PDF reports, and stores all prediction entries in a CSV file.

---

## 📦 Features

- 🧮 ML-based Diabetes Prediction
- 🧠 Local LLM (via Ollama) for medical report explanations
- 📄 Downloadable PDF health reports (professionally formatted)
- 💡 Lifestyle suggestions based on prediction
- 📊 Auto-logging of each submission in a CSV file (`entries.csv`)
- 🤖 Ask any health-related question (chat with local AI)

---

## 🛠️ Technologies Used

- Python 3.10+
- Flask (Web Framework)
- Scikit-learn (ML model)
- Pandas (Data handling)
- ReportLab (PDF generation)
- Requests (API call to LLM)
- Ollama (local LLM server)

---

## 🚀 Setup Instructions

1. **Clone the Repository**

```bash
git clone https://github.com/your-username/diabetes-predictor.git
cd diabetes-predictor


# Setup

1. Install dependencies:
   pip install -r requirements.txt

2. Create .env file:
   cp .env.example .env
   # Add your Ollama API key

3. Download model & scaler files:
   - diabetes_model.pkl
   - scaler.pkl
   Place them in the project root.

4. Run the app:
   python app.py
