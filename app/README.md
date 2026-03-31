# Poverty Prediction Web App

## Overview
AI-powered web application for multiclass poverty prediction.
Uses 7 key features for fast, accurate predictions.

## Model Information
- Model: Random Forest Classifier
- Features: 7 (cpexp30, hsize, food_ratio, urban_pov, district_pov, nrrexp30_per_capita, subreg_pov)
- Accuracy: 91.6%
- Classes: Poor, Middle Class, Rich

## Run Locally in VS Code

### 1. Open Folder
Open this `app` folder in Visual Studio Code

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the App
```bash
streamlit run app.py
```

### 4. Access
Open browser to: http://localhost:8501

## Demo Credentials
| Role | Username | Password |
|------|----------|----------|
| User | `user` | `user123` |
| Admin | `admin` | `admin123` |

## 7 Input Features
1. Total amount spent on food in the last 30 days (UGX)
2. Number of people living in your household
3. Portion of spending on food (Percentage 0-100%)
4. Do you live in an Urban or Rural area?
5. Select your District
6. Non-food spending per person (UGX)
7. Select your Sub-Region

## Folder Structure
```
app/
├── app.py
├── requirements.txt
├── README.md
├── users.db
├── models_final/
├── data/
├── test_files/
└── assets/
```
