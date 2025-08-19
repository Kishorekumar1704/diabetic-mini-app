import joblib

model = joblib.load("diabetes_model.pkl")
print(type(model))
