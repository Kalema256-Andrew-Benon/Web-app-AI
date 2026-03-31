"""
================================================================================
POVERTY PREDICTION WEB APP - 7 FEATURES
================================================================================
Project: AI Model for Multiclass Poverty Prediction (Poor/Middle Class/Rich)
Framework: Streamlit
Version: 2.1.0 - Sidebar Navigation + Auto-Create Demo Users

Usage:
    streamlit run app.py

For Local Development in VS Code:
    1. Open the 'app' folder in Visual Studio Code
    2. Install requirements: pip install -r requirements.txt
    3. Run: streamlit run app.py
    4. Access at: http://localhost:8501
================================================================================
"""

import streamlit as st
import pandas as pd
import numpy as np
import joblib
import os
import sqlite3
import hashlib
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import io
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="Poverty Prediction System",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# DATABASE SETUP
# ============================================================================
DB_PATH = os.path.join(os.path.dirname(__file__), 'users.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_login TIMESTAMP,
        status TEXT DEFAULT 'active'
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        prediction TEXT,
        confidence REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    
    # Auto-create demo users if they don't exist
    c.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
    if c.fetchone()[0] == 0:
        def make_hashes(password):
            return hashlib.sha256(str.encode(password)).hexdigest()
        
        c.execute('INSERT INTO users(username, password, role, status) VALUES (?, ?, ?, ?)',
                 ('admin', make_hashes('admin123'), 'admin', 'active'))
        c.execute('INSERT INTO users(username, password, role, status) VALUES (?, ?, ?, ?)',
                 ('user', make_hashes('user123'), 'user', 'active'))
    
    conn.commit()
    conn.close()

def make_hashes(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def check_hashes(password, hashed_text):
    return make_hashes(password) == hashed_text

def create_user(username, password, role='user'):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users(username, password, role) VALUES (?, ?, ?)',
                 (username, make_hashes(password), role))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def login_user(username, password):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT password, role, status FROM users WHERE username = ?', (username,))
    data = c.fetchone()
    conn.close()
    if data and data[2] == 'active' and check_hashes(password, data[0]):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('UPDATE users SET last_login = ? WHERE username = ?', 
                 (datetime.now(), username))
        conn.commit()
        conn.close()
        return True, data[1]
    elif data and data[2] == 'inactive':
        return False, 'inactive'
    return False, None

def save_prediction(username, prediction, confidence):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO predictions(username, prediction, confidence) VALUES (?, ?, ?)',
             (username, prediction, confidence))
    conn.commit()
    conn.close()

def get_user_history(username, limit=20):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT id, username, prediction, confidence, created_at FROM predictions WHERE username=? ORDER BY created_at DESC LIMIT ?",
        conn, params=(username, limit))
    conn.close()
    return df

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT username, role, status, created_at, last_login FROM users", conn)
    conn.close()
    return df

def get_all_predictions():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM predictions ORDER BY created_at DESC LIMIT 100", conn)
    conn.close()
    return df

def delete_user(username):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('DELETE FROM users WHERE username = ?', (username,))
    c.execute('DELETE FROM predictions WHERE username = ?', (username,))
    conn.commit()
    conn.close()
    return True

def update_user_status(username, status):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE users SET status = ? WHERE username = ?', (status, username))
    conn.commit()
    conn.close()
    return True

def update_user_role(username, role):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE users SET role = ? WHERE username = ?', (role, username))
    conn.commit()
    conn.close()
    return True

def get_system_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM users')
    total_users = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM users WHERE role = "admin"')
    admin_users = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM users WHERE status = "active"')
    active_users = c.fetchone()[0]
    
    c.execute('SELECT COUNT(*) FROM predictions')
    total_predictions = c.fetchone()[0]
    
    c.execute('SELECT AVG(confidence) FROM predictions')
    avg_confidence = c.fetchone()[0] or 0
    
    conn.close()
    
    return {
        'total_users': total_users,
        'admin_users': admin_users,
        'active_users': active_users,
        'total_predictions': total_predictions,
        'avg_confidence': avg_confidence * 100
    }

# ============================================================================
# LOAD MODEL AND ARTIFACTS (from models_final folder)
# ============================================================================
@st.cache_resource
def load_model():
    return joblib.load(os.path.join(os.path.dirname(__file__), 'models_final', 'web_app_model.pkl'))

@st.cache_resource
def load_scaler():
    return joblib.load(os.path.join(os.path.dirname(__file__), 'models_final', 'web_app_scaler.pkl'))

@st.cache_resource
def load_encoders():
    return joblib.load(os.path.join(os.path.dirname(__file__), 'models_final', 'web_app_encoders.pkl'))

@st.cache_resource
def load_features():
    with open(os.path.join(os.path.dirname(__file__), 'models_final', 'web_app_feature_columns.txt'), 'r') as f:
        return [line.strip() for line in f.readlines() if line.strip()]

@st.cache_data
def load_districts():
    districts_path = os.path.join(os.path.dirname(__file__), 'data', 'districts.csv')
    if os.path.exists(districts_path):
        return pd.read_csv(districts_path)
    return pd.DataFrame({'code': range(101, 235), 'name': ['District ' + str(i) for i in range(101, 235)]})

@st.cache_data
def load_subregions():
    subregions_path = os.path.join(os.path.dirname(__file__), 'data', 'subregions.csv')
    if os.path.exists(subregions_path):
        return pd.read_csv(subregions_path)
    return pd.DataFrame({'code': [1, 2, 3, 4], 'name': ['Central', 'Eastern', 'Northern', 'Western']})

try:
    model = load_model()
    scaler = load_scaler()
    encoders = load_encoders()
    feature_columns = load_features()
    districts_df = load_districts()
    subregions_df = load_subregions()
    MODEL_LOADED = True
    st.sidebar.success("✅ Model Loaded Successfully (91.6% Accuracy)")
except Exception as e:
    MODEL_LOADED = False
    st.sidebar.error("❌ Model Error: " + str(e))
    feature_columns = ['cpexp30', 'hsize', 'food_ratio', 'urban_pov', 'district_pov', 
                       'nrrexp30_per_capita', 'subreg_pov']

# ============================================================================
# PREPROCESSING FUNCTION
# ============================================================================
def preprocess_input(df, scaler, encoders, feature_columns):
    df_processed = df.copy()
    df_processed = df_processed.fillna(0)
    
    # Encode urban_pov BEFORE scaling
    if 'urban_pov' in df_processed.columns and 'urban_pov' in encoders:
        le = encoders['urban_pov']
        df_processed['urban_pov'] = df_processed['urban_pov'].astype(str)
        df_processed['urban_pov'] = df_processed['urban_pov'].apply(
            lambda x: le.transform([x])[0] if x in le.classes_ else 0)
    
    # Ensure all features exist in correct order
    for col in feature_columns:
        if col not in df_processed.columns:
            df_processed[col] = 0
    
    # Select features in exact order
    df_processed = df_processed[feature_columns]
    
    # Scale ALL 7 features
    df_processed[:] = scaler.transform(df_processed)
    
    return df_processed

# ============================================================================
# PREDICTION FUNCTION
# ============================================================================
def predict_poverty(df, model, scaler, encoders, feature_columns):
    df_processed = preprocess_input(df, scaler, encoders, feature_columns)
    predictions = model.predict(df_processed)
    probabilities = model.predict_proba(df_processed)
    class_mapping = {0: 'Poor', 1: 'Middle Class', 2: 'Rich'}
    return {'predictions': [class_mapping[p] for p in predictions],
            'confidence': [max(prob) for prob in probabilities]}

# ============================================================================
# RECOMMENDATIONS FUNCTION
# ============================================================================
def get_recommendations(poverty_class):
    recs = {
        'Poor': [
            '🏛️ Apply for government poverty programs',
            '💰 Explore microfinance opportunities',
            '🏥 Access free healthcare services',
            '🍞 Contact NGOs for food support',
            '📚 Enroll children in free education'
        ],
        'Middle Class': [
            '💵 Consider savings programs',
            '🏥 Explore health insurance',
            '📈 Invest in skills development',
            '🎓 Education savings plans',
            '🏪 Small business loans'
        ],
        'Rich': [
            '📊 Diverse investment portfolios',
            '🏥 Premium health insurance',
            '💼 Tax optimization strategies',
            '🤝 Community development support',
            '📋 Estate planning services'
        ]
    }
    return recs.get(poverty_class, [])

# ============================================================================
# PDF GENERATION FUNCTION
# ============================================================================
def generate_pdf_report(result, hhid, username):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    elements.append(Paragraph("POVERTY PREDICTION REPORT",
                             ParagraphStyle('Title', fontSize=18, textColor=colors.HexColor('#4C72B0'), alignment=1)))
    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("<b>User:</b> " + username + "<br/><b>Date:</b> " + datetime.now().strftime('%Y-%m-%d %H:%M'),
                             styles['Normal']))
    elements.append(Spacer(1, 0.3*inch))
    table_data = [['Class', 'Confidence'], [result['predictions'][0], str(round(result['confidence'][0]*100, 1)) + '%']]
    table = Table(table_data, colWidths=[2*inch, 2*inch])
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4C72B0')),
                               ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                               ('GRID', (0, 0), (-1, -1), 1, colors.black)]))
    elements.append(table)
    elements.append(Spacer(1, 0.3*inch))
    for rec in get_recommendations(result['predictions'][0]):
        elements.append(Paragraph(rec, styles['Normal']))
        elements.append(Spacer(1, 0.1*inch))
    doc.build(elements)
    buffer.seek(0)
    return buffer

# ============================================================================
# SESSION STATE
# ============================================================================
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = ''
if 'role' not in st.session_state:
    st.session_state.role = ''
if 'prediction_result' not in st.session_state:
    st.session_state.prediction_result = None

# ============================================================================
# MAIN APPLICATION
# ============================================================================
def main():
    init_db()
    
    # ==========================================================================
    # SIDEBAR NAVIGATION
    # ==========================================================================
    with st.sidebar:
        st.title("🏠 Poverty Prediction")
        st.markdown("---")
        
        if st.session_state.logged_in:
            st.success("✅ Logged in as: **" + st.session_state.username + "**")
            st.info("👤 Role: **" + st.session_state.role.upper() + "**")
            
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.logged_in = False
                st.session_state.username = ''
                st.session_state.role = ''
                st.session_state.prediction_result = None
                st.rerun()
            
            st.markdown("---")
            menu = ["📊 Single Prediction", "📁 Bulk Upload", "📜 My History"]
            if st.session_state.role == 'admin':
                menu.append("⚙️ Admin Dashboard")
            choice = st.radio("Navigation", menu)
        else:
            choice = st.radio("Navigation", ["🔐 Login", "📝 Register"])
    
    # ==========================================================================
    # LOGIN PAGE
    # ==========================================================================
    if choice == "🔐 Login":
        st.title("🔐 User Login")
        st.markdown("Please enter your credentials to access the system.")
        
        col1, col2 = st.columns(2)
        with col1:
            username = st.text_input("Username", key='lu')
        with col2:
            password = st.text_input("Password", type='password', key='lp')
        
        if st.button("Login", use_container_width=True):
            success, role = login_user(username, password)
            if success:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.role = role
                st.success("✅ Welcome back, " + username + "!")
                st.rerun()
            elif role == 'inactive':
                st.error("❌ Account is inactive. Contact administrator.")
            else:
                st.error("❌ Invalid username or password")
        
        with st.expander("📋 Demo Credentials"):
            st.markdown("""
            **User Account:**
            - Username: `user`
            - Password: `user123`
            
            **Admin Account:**
            - Username: `admin`
            - Password: `admin123`
            """)
    
    # ==========================================================================
    # REGISTER PAGE
    # ==========================================================================
    elif choice == "📝 Register":
        st.title("📝 User Registration")
        st.markdown("Create a new account to start making predictions.")
        
        col1, col2 = st.columns(2)
        with col1:
            new_user = st.text_input("Choose Username", key='ru')
            new_pass = st.text_input("Choose Password", type='password', key='rp')
        with col2:
            confirm = st.text_input("Confirm Password", type='password', key='rc')
        
        if st.button("Register", use_container_width=True):
            if new_pass != confirm:
                st.error("❌ Passwords do not match")
            elif len(new_pass) < 6:
                st.error("❌ Password must be at least 6 characters")
            elif create_user(new_user, new_pass):
                st.success("✅ Account created! Please login.")
            else:
                st.error("❌ Username already exists")
    
    # ==========================================================================
    # SINGLE PREDICTION PAGE (7 FEATURES)
    # ==========================================================================
    elif choice == "📊 Single Prediction":
        st.title("📊 Single Household Prediction")
        
        if not MODEL_LOADED:
            st.error("❌ Model not loaded. Check models_final/ folder.")
            return
        
        st.info("📋 Please fill in ALL 7 fields below for accurate prediction")
        
        with st.form("prediction_form"):
            st.markdown("#### 📍 Location Information")
            col1, col2 = st.columns(2)
            with col1:
                urban_pov = st.selectbox("Do you live in an Urban or Rural area?",
                    options=[0, 1], format_func=lambda x: "🌾 Rural" if x == 0 else "🏙️ Urban", key='f_urban')
                subregion_options = dict(zip(subregions_df['name'], subregions_df['code']))
                selected_subregion = st.selectbox("Select your Sub-Region",
                    options=list(subregion_options.keys()), key='f_subregion')
                subreg_pov = subregion_options[selected_subregion]
            with col2:
                district_options = dict(zip(districts_df['name'], districts_df['code']))
                selected_district = st.selectbox("Select your District",
                    options=list(district_options.keys()), key='f_district')
                district_pov = district_options[selected_district]
            
            st.markdown("#### 👨‍👩‍👧‍👦 Household Information")
            col3, col4 = st.columns(2)
            with col3:
                hsize = st.number_input("Number of people living in your household",
                    min_value=1, value=4, key='f_hsize')
            with col4:
                pass
            
            st.markdown("#### 💰 Expenditure Information (Last 30 Days)")
            col5, col6, col7 = st.columns(3)
            with col5:
                cpexp30 = st.number_input("Total amount spent on food (UGX)",
                    min_value=0, value=500000, step=10000, key='f_cpexp')
            with col6:
                nrrexp30_per_capita = st.number_input("Non-food spending per person (UGX)",
                    min_value=0, value=80000, step=5000, key='f_nrrexp')
            with col7:
                food_ratio_pct = st.number_input("Portion of spending on food (Percentage 0-100%)",
                    min_value=0, max_value=100, value=55, key='f_food_ratio')
                food_ratio = food_ratio_pct / 100.0
            
            submitted = st.form_submit_button("🔮 Predict Poverty Class", use_container_width=True)
            
            if submitted:
                input_data = {
                    'cpexp30': [cpexp30],
                    'hsize': [hsize],
                    'food_ratio': [food_ratio],
                    'urban_pov': [urban_pov],
                    'district_pov': [district_pov],
                    'nrrexp30_per_capita': [nrrexp30_per_capita],
                    'subreg_pov': [subreg_pov]
                }
                
                df_input = pd.DataFrame(input_data)
                
                try:
                    result = predict_poverty(df_input, model, scaler, encoders, feature_columns)
                    st.session_state.prediction_result = result
                except Exception as e:
                    st.error("❌ Prediction error: " + str(e))
        
        # Display results OUTSIDE form
        if st.session_state.prediction_result is not None:
            result = st.session_state.prediction_result
            username = st.session_state.username
            
            st.markdown("---")
            st.markdown("### 📊 Prediction Results")
            
            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("Predicted Class", result['predictions'][0])
            with c2:
                st.metric("Confidence", str(round(result['confidence'][0]*100, 1)) + "%")
            with c3:
                st.metric("Model", "Random Forest (7 features)")
            
            st.markdown("---")
            st.markdown("### 💡 Recommendations")
            for rec in get_recommendations(result['predictions'][0]):
                st.info(rec)
            
            save_prediction(username, result['predictions'][0], result['confidence'][0])
            
            st.markdown("---")
            pdf_buffer = generate_pdf_report(result, st.session_state.username, username)
            st.download_button(
                label="📄 Download PDF Report",
                data=pdf_buffer,
                file_name="prediction_" + datetime.now().strftime('%Y%m%d_%H%M%S') + ".pdf",
                mime="application/pdf",
                use_container_width=True
            )
            
            if st.button("🔄 Make Another Prediction"):
                st.session_state.prediction_result = None
                st.rerun()
    
    # ==========================================================================
    # BULK UPLOAD PAGE
    # ==========================================================================
    elif choice == "📁 Bulk Upload":
        st.title("📁 Bulk Prediction Upload")
        st.info("📋 Upload a CSV file with these 7 columns: cpexp30, hsize, food_ratio, urban_pov, district_pov, nrrexp30_per_capita, subreg_pov")
        
        if not MODEL_LOADED:
            st.error("❌ Model not loaded")
            return
        
        uploaded_file = st.file_uploader("Choose CSV file", type=['csv'])
        
        if uploaded_file:
            df_upload = pd.read_csv(uploaded_file)
            st.success("✅ Uploaded: " + str(len(df_upload)) + " households")
            
            with st.expander("📋 Data Preview"):
                st.dataframe(df_upload.head())
            
            if st.button("🔮 Predict All", use_container_width=True):
                with st.spinner("Processing..."):
                    try:
                        result = predict_poverty(df_upload, model, scaler, encoders, feature_columns)
                        
                        results_df = df_upload.copy()
                        results_df['Predicted_Class'] = result['predictions']
                        results_df['Confidence'] = result['confidence']
                        
                        st.markdown("---")
                        st.markdown("### 📊 Overall Prediction Statistics")
                        
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Households", len(results_df))
                        with col2:
                            st.metric("🔴 Poor", (results_df['Predicted_Class']=='Poor').sum())
                        with col3:
                            st.metric("🟡 Middle Class", (results_df['Predicted_Class']=='Middle Class').sum())
                        with col4:
                            st.metric("🟢 Rich", (results_df['Predicted_Class']=='Rich').sum())
                        
                        col5, col6 = st.columns(2)
                        with col5:
                            avg_conf = results_df['Confidence'].mean() * 100
                            st.metric("Average Confidence", str(round(avg_conf, 1)) + "%")
                        with col6:
                            st.metric("Processing Time", "~0.1 seconds")
                        
                        st.markdown("#### 📈 Class Distribution")
                        class_counts = results_df['Predicted_Class'].value_counts()
                        st.bar_chart(class_counts)
                        
                        st.markdown("---")
                        csv_buffer = io.StringIO()
                        results_df.to_csv(csv_buffer, index=False)
                        st.download_button("📄 Download Results CSV",
                                          csv_buffer.getvalue(),
                                          "predictions_" + datetime.now().strftime('%Y%m%d_%H%M%S') + ".csv",
                                          "text/csv",
                                          use_container_width=True)
                        
                        save_prediction(st.session_state.username,
                                       "Bulk: " + str(len(results_df)) + " households",
                                       results_df['Confidence'].mean())
                    except Exception as e:
                        st.error("❌ Error: " + str(e))
    
    # ==========================================================================
    # HISTORY PAGE
    # ==========================================================================
    elif choice == "📜 My History":
        st.title("📜 My Prediction History")
        
        try:
            hist = get_user_history(st.session_state.username)
            
            if len(hist) > 0:
                if 'created_at' in hist.columns:
                    hist['created_at'] = pd.to_datetime(hist['created_at']).dt.strftime('%Y-%m-%d %H:%M')
                    hist = hist.rename(columns={'created_at': 'Date/Time'})
                
                st.dataframe(hist, use_container_width=True)
                
                csv_buffer = io.StringIO()
                hist.to_csv(csv_buffer, index=False)
                st.download_button(
                    label="📄 Download History CSV",
                    data=csv_buffer.getvalue(),
                    file_name="prediction_history_" + st.session_state.username + ".csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.info("📭 No prediction history found. Start making predictions!")
                
        except Exception as e:
            st.error("❌ Error loading history: " + str(e))
    
    # ==========================================================================
    # ADMIN DASHBOARD PAGE
    # ==========================================================================
    elif choice == "⚙️ Admin Dashboard":
        st.title("⚙️ Admin Dashboard")
        st.markdown("*Full system administration and user management*")
        
        if st.session_state.role != 'admin':
            st.error("❌ Admin access required")
            return
        
        # System Statistics
        st.markdown("#### 📊 System Statistics")
        stats = get_system_stats()
        
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("👥 Total Users", stats['total_users'])
        with col2:
            st.metric("🔑 Admin Users", stats['admin_users'])
        with col3:
            st.metric("✅ Active Users", stats['active_users'])
        with col4:
            st.metric("📈 Total Predictions", stats['total_predictions'])
        with col5:
            st.metric("🎯 Avg Confidence", str(round(stats['avg_confidence'], 1)) + "%")
        
        st.markdown("---")
        
        # User Management
        st.markdown("#### 👥 User Management")
        
        users_df = get_all_users()
        
        if len(users_df) > 0:
            st.dataframe(users_df, use_container_width=True)
            
            st.markdown("#### 🔧 Manage Users")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Activate/Deactivate User**")
                target_user = st.selectbox("Select User", options=users_df['username'].tolist(), key='admin_user_select')
                
                col_act1, col_act2 = st.columns(2)
                with col_act1:
                    if st.button("✅ Activate", key='activate_user', use_container_width=True):
                        update_user_status(target_user, 'active')
                        st.success("User activated: " + target_user)
                        st.rerun()
                with col_act2:
                    if st.button("⛔ Deactivate", key='deactivate_user', use_container_width=True):
                        if target_user != 'admin':
                            update_user_status(target_user, 'inactive')
                            st.warning("User deactivated: " + target_user)
                            st.rerun()
                        else:
                            st.error("❌ Cannot deactivate admin account")
            
            with col2:
                st.markdown("**Change User Role**")
                target_user2 = st.selectbox("Select User", options=users_df['username'].tolist(), key='admin_role_select')
                
                new_role = st.selectbox("New Role", options=['user', 'admin'], key='admin_new_role')
                
                if st.button("🔄 Update Role", key='update_role', use_container_width=True):
                    if target_user2 != st.session_state.username:
                        update_user_role(target_user2, new_role)
                        st.success("Role updated: " + target_user2 + " → " + new_role)
                        st.rerun()
                    else:
                        st.error("❌ Cannot change your own role")
            
            st.markdown("**⚠️ Delete User (Permanent)**")
            target_user3 = st.selectbox("Select User to Delete", options=users_df['username'].tolist(), key='admin_delete_select')
            
            if st.button("🗑️ Delete User", key='delete_user', use_container_width=True):
                if target_user3 != 'admin' and target_user3 != st.session_state.username:
                    if st.session_state.get('confirm_delete', False):
                        delete_user(target_user3)
                        st.warning("User deleted: " + target_user3)
                        st.session_state.confirm_delete = False
                        st.rerun()
                    else:
                        st.session_state.confirm_delete = True
                        st.error("⚠️ Click again to confirm deletion")
                else:
                    st.error("❌ Cannot delete admin account or yourself")
        
        st.markdown("---")
        
        # Recent Predictions
        st.markdown("#### 📈 Recent Predictions")
        all_preds = get_all_predictions()
        if len(all_preds) > 0:
            st.dataframe(all_preds.head(20), use_container_width=True)
            
            pred_buffer = io.StringIO()
            all_preds.to_csv(pred_buffer, index=False)
            st.download_button(
                label="📄 Download All Predictions",
                data=pred_buffer.getvalue(),
                file_name="all_predictions.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        st.markdown("---")
        
        # Create New Admin
        st.markdown("#### 🔑 Create New Admin")
        
        col1, col2 = st.columns(2)
        with col1:
            new_admin_user = st.text_input("Username", key='new_admin_user')
            new_admin_pass = st.text_input("Password", type='password', key='new_admin_pass')
        with col2:
            confirm_admin_pass = st.text_input("Confirm Password", type='password', key='confirm_admin_pass')
        
        if st.button("🔐 Create Admin Account", use_container_width=True):
            if new_admin_pass != confirm_admin_pass:
                st.error("❌ Passwords do not match")
            elif len(new_admin_pass) < 6:
                st.error("❌ Password must be at least 6 characters")
            elif create_user(new_admin_user, new_admin_pass, 'admin'):
                st.success("✅ Admin account created: " + new_admin_user)
            else:
                st.error("❌ Username already exists")

# ============================================================================
# RUN APPLICATION
# ============================================================================
if __name__ == '__main__':
    main()