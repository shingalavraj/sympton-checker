
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
import joblib
import os
from sklearn.metrics import accuracy_score

data = pd.read_csv('symptom_history_large.csv')


data['symptoms'] = data['symptoms'].str.split(', ')

all_symptoms = sorted(set(symptom for sublist in data['symptoms'] for symptom in sublist))

for symptom in all_symptoms:
    data[symptom] = data['symptoms'].apply(lambda x: int(symptom in x))


X = data[all_symptoms]
y = data['predicted_condition']

model = KNeighborsClassifier(n_neighbors=1)
model.fit(X, y)

os.makedirs('ml_model', exist_ok=True)
joblib.dump(model, 'ml_model/symptom_checker_model_knn.pkl')

with open('ml_model/symptom_list.pkl', 'w') as f:
    for symptom in all_symptoms:
        f.write(symptom + '\n')

print("✅ KNN model trained and saved successfully.")

