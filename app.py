import os
import joblib
import numpy as np
import pandas as pd
from flask import Flask, request, render_template, jsonify
from flask_cors import CORS
from ollama import Client

app = Flask(__name__)
CORS(app)

# Load ML model + scaler
model = joblib.load("diabetes_model.pkl")
scaler = joblib.load("scaler.pkl")

# Load normal ranges
normal_ranges = pd.read_csv("normal_ranges.csv")

# Initialize Ollama client
ollama_client = Client(host='http://localhost:11434')


# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- LEARN MORE ----------------
@app.route('/learn_more')
def learn_more():
    return render_template('separate.html')


# ---------------- PREDICT ----------------
@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Get form values as floats
        features = [float(x) for x in request.form.values()]
        feature_names = list(normal_ranges['Feature'])

        # Create DataFrame with column names for scaler
        input_df = pd.DataFrame([features], columns=feature_names)

        # Scale features
        features_scaled = scaler.transform(input_df)

        # Predict
        prediction = model.predict(features_scaled)[0]
        probability = model.predict_proba(features_scaled)[0][1] * 100

        # ---------------- Feature summary ----------------
        feature_summary = [{"name": name, "value": val} for name, val in zip(feature_names, features)]

        return render_template(
            "result.html",
            prediction=prediction,
            probability=round(probability, 2),
            features=feature_summary,
            normal_ranges=normal_ranges
        )

    except Exception as e:
        return f"Error during prediction: {str(e)}"


# ---------------- EXPLAIN (short AI for predict) ----------------
@app.route('/explain', methods=['POST'])
def explain():
    try:
        data = request.json
        features = data['features']
        prediction = data['prediction']
        probability = data['probability']

        # Prepare feature summary
        feature_summary = "\n".join([f"{f['name']}: {f['value']}" for f in features])

        # Short AI prompt
        ai_prompt = (
            f"Patient features:\n{feature_summary}\n"
            f"Prediction: {'High risk' if prediction == 1 else 'Low risk'} of diabetes "
            f"with probability {probability}%. "
            f"Give ONE short explanation (1-2 sentences) and ONE food/lifestyle tip."
        )

        ai_response = ollama_client.chat(
            model=os.getenv("OLLAMA_MODEL", "llama3"),
            messages=[{"role": "user", "content": ai_prompt}]
        )

        ai_text = ai_response.get("message", {}).get("content", "No explanation available.")
        return jsonify({"explanation": ai_text})

    except Exception as e:
        return jsonify({"explanation": f"Error: {str(e)}"})


# ---------------- ASK ROUTE (concise answers, multiple questions) ----------------
@app.route('/ask', methods=['POST'])
def ask():
    try:
        user_question = request.json.get("question", "")

        if not user_question.strip():
            return jsonify({"answer": "Please enter a valid question."})

        ai_prompt = (
            f"Answer the following question concisely and specifically:\n"
            f"Question: {user_question}\n"
            f"Give only a short, focused answer."
        )

        response = ollama_client.chat(
            model=os.getenv("OLLAMA_MODEL", "llama3"),
            messages=[{"role": "user", "content": ai_prompt}]
        )

        answer = response.get("message", {}).get("content", "No response from the AI model.")
        return jsonify({"answer": answer})

    except Exception as e:
        return jsonify({"answer": f"Error: {str(e)}"})


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
