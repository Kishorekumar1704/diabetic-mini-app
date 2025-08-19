from flask import Flask, render_template, request, jsonify, send_file
import joblib
import pandas as pd
import os
import requests
from io import BytesIO
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__, template_folder=os.path.abspath('templates'))

# === File paths ===
MODEL_FILE = "C:/Users/kishorekumar/Desktop/mod/diabetes_model.pkl"
SCALER_FILE = "C:/Users/kishorekumar/Desktop/mod/scaler.pkl"
NORMAL_RANGES_FILE = "C:/Users/kishorekumar/Desktop/mod/normal_ranges.csv"
ENTRIES_CSV = "C:/Users/kishorekumar/Desktop/mod/entries.csv"

# === Load ML model & scaler ===
model = joblib.load(MODEL_FILE) if os.path.exists(MODEL_FILE) else None
scaler = joblib.load(SCALER_FILE) if os.path.exists(SCALER_FILE) else None
if model is None or scaler is None:
    print("❌ Error: Model or scaler files missing!")

# === Load normal ranges CSV ===
normal_ranges = pd.read_csv(NORMAL_RANGES_FILE, index_col=0) if os.path.exists(NORMAL_RANGES_FILE) else None

# === Model input features ===
feature_names = [
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"
]

# === Local LLM via Ollama API ===
def call_local_llm(prompt):
    try:
        response = requests.post(
            'http://localhost:11434/api/generate',
            json={"model": "mistral", "prompt": prompt, "stream": False},
            timeout=5
        )
        return response.json().get('response', '').strip()
    except Exception:
        return None  # Return None if Ollama is not reachable

# === Fallback medical explanation ===
def generate_fallback_explanation(comparison, result):
    abnormal_params = [f for f, info in comparison.items() if info["status"] == "Abnormal"]
    if abnormal_params:
        return f"Your test results indicate {result.lower()} with abnormal readings in: {', '.join(abnormal_params)}."
    else:
        return f"Your test results indicate {result.lower()} with all parameters within normal ranges."

# === Health suggestions ===
def generate_suggestions(user_df, prediction):
    suggestions = []
    glucose = user_df["Glucose"].values[0]
    bmi = user_df["BMI"].values[0]
    age = user_df["Age"].values[0]

    if glucose > 140:
        suggestions.append("⚠️ High glucose detected. Consider consulting a doctor.")
    if bmi > 30:
        suggestions.append("⚠️ BMI suggests obesity. A balanced diet and exercise are recommended.")
    if age > 45:
        suggestions.append("ℹ️ You're above 45. Regular health checkups are important.")
    if prediction == 1:
        suggestions.append("🔴 Predicted as diabetic. Consult a healthcare professional.")
    else:
        suggestions.append("🟢 Non-diabetic. Maintain a healthy lifestyle.")

    return suggestions

# === Save entry to CSV ===
def save_entry(user_df, result, explanation_source):
    data = user_df.to_dict(orient="records")[0]
    data["Result"] = result
    data["ExplanationSource"] = explanation_source
    data["Timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    file_exists = os.path.exists(ENTRIES_CSV)
    df = pd.DataFrame([data])
    df.to_csv(ENTRIES_CSV, mode='a', header=not file_exists, index=False)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/learn-more')
def learn_more():
    return render_template('separate.html')

@app.route('/predict', methods=['POST'])
def predict():
    try:
        if model is None or scaler is None:
            return jsonify({"error": "Model or scaler files are missing."})

        user_data = request.form
        missing_fields = [f for f in feature_names if f not in user_data or user_data[f] == '']
        if missing_fields:
            return jsonify({"error": f"Missing fields: {', '.join(missing_fields)}"})

        # Prepare user data
        user_values = [float(user_data[f]) for f in feature_names]
        user_df = pd.DataFrame([user_values], columns=feature_names)

        # Prediction
        scaled = scaler.transform(user_df)
        prediction = model.predict(scaled)[0]
        result = "Diabetic" if prediction == 1 else "Non-Diabetic"

        # Comparison table
        comparison = {}
        summary_lines = []
        if normal_ranges is not None:
            for f in feature_names:
                val = user_df[f].values[0]
                if f in normal_ranges.index:
                    n_min = normal_ranges.loc[f, "Normal_Min"]
                    n_max = normal_ranges.loc[f, "Normal_Max"]
                    status = "Normal" if n_min <= val <= n_max else "Abnormal"
                    comparison[f] = {
                        "value": val,
                        "status": status,
                        "normal_range": f"{n_min} - {n_max}"
                    }
                    summary_lines.append(f"{f}: {val} ({status})")

        # Try Ollama
        explanation_source = "Ollama AI"
        prompt = (
            "You are a medical assistant. Explain the following lab report in simple terms:\n"
            + "\n".join(summary_lines)
            + f"\nPrediction: {result}."
        )
        explanation = call_local_llm(prompt)
        if not explanation:
            explanation = generate_fallback_explanation(comparison, result)
            explanation_source = "Fallback"

        # Suggestions
        suggestions = generate_suggestions(user_df, prediction)

        # Save entry
        save_entry(user_df, result, explanation_source)

        return render_template('result.html',
                               result=result,
                               comparison=comparison,
                               explanation=explanation,
                               suggestions=suggestions)

    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/ask', methods=['POST'])
def ask():
    try:
        data = request.get_json()
        user_msg = data.get("message", "")
        if not user_msg:
            return jsonify({"error": "No message provided."})
        reply = call_local_llm(user_msg) or "Unable to connect to AI assistant."
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/result-download', methods=['POST'])
def result_download():
    try:
        data = request.json
        result = data.get("result", "Unknown")
        explanation = data.get("explanation", "")
        suggestions = data.get("suggestions", [])
        comparison = data.get("comparison", {})

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(f"Prediction Result: <b>{result}</b>", styles['Title']))
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("📊 Feature Comparison", styles['Heading2']))
        for feature, info in comparison.items():
            line = f"{feature}: {info['value']} ({info['status']}) - Normal Range: {info['normal_range']}"
            elements.append(Paragraph(line, styles['Normal']))

        elements.append(Spacer(1, 12))
        elements.append(Paragraph("💡 Explanation", styles['Heading2']))
        elements.append(Paragraph(explanation, styles['Normal']))

        elements.append(Spacer(1, 12))
        elements.append(Paragraph("📝 Suggestions", styles['Heading2']))
        for tip in suggestions:
            elements.append(Paragraph(f"• {tip}", styles['Normal']))

        doc.build(elements)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="health_report.pdf", mimetype='application/pdf')

    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == '__main__':
    app.run(debug=True)
