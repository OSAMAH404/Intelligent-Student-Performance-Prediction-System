# 🎓 Student Academic Performance Analytics Dashboard

A comprehensive Streamlit-based dashboard for analyzing university student academic performance, with predictive capabilities using machine learning (XGBoost).

## ⚠️ Data Privacy Notice

> **IMPORTANT**: The data files (CSV, XLSX) are **NOT included** in this repository due to university privacy policies and data sensitivity regulations. The dataset contains personally identifiable information (PII) including student names, IDs, grades, and academic records that cannot be shared publicly.

All screenshots in this documentation have been **blurred** to protect sensitive student information.

---

## 📋 Project Overview

This project provides an interactive dashboard for academic advisors and administrators to:

- **Analyze individual student performance** across semesters
- **Track course-level metrics** including success rates and grade distributions
- **Compare departments/majors** and their academic outcomes
- **Predict student outcomes** using a trained XGBoost machine learning model

---

## ✨ Features

### 📊 Dashboard Pages

| Page | Description |
|------|-------------|
| **Main** | Data upload, file management, and plan editor |
| **Students** | Individual student analytics with GPA trends |
| **Courses** | Course-level analysis, instructor performance |
| **Major** | Department-wide statistics and comparisons |
| **Predictor** | ML-based student outcome prediction |

---

## 🖥️ Dashboard Screenshots

### Main Page
Upload data files and manage academic plans.

![Main Page](screenshots/main_page.png)

---

### Students Analytics
Track individual student performance with GPA trends, attendance, and course completion.

![Students Page](screenshots/students_page.png)

**Charts & Visualizations:**

![Students Charts](screenshots/students_charts.png)

---

### Courses Analytics
Analyze course-level performance including grade distributions and instructor comparisons.

![Courses Page](screenshots/courses_page.png)

**Grade Distribution & Attendance:**

![Courses Charts](screenshots/courses_charts.png)

---

### Major Analytics
Department-wide analysis with performance categories and level-based breakdowns.

![Major Page](screenshots/major_page.png)

**Performance Distribution:**

![Major Charts](screenshots/major_charts.png)

---

### Predictor (ML Model)
Predict student outcomes using the trained XGBoost model.

![Predictor Page](screenshots/predictor_page.png)

---

## 🔬 Data Processing Pipeline

### Data Cleaning (`Preproccessing.ipynb`)

The preprocessing notebook handles:

1. **Raw Data Extraction**
   - Extracts student marks and section data from Excel files
   - Uses the `Cleaner` class to parse university-formatted reports

2. **Data Merging**
   - Combines marks data with section information
   - Handles multiple semesters and academic terms

3. **Feature Engineering**
   - Creates derived features for ML training
   - Calculates GPA trends, failure rates, attendance patterns

4. **Data Export**
   - Outputs cleaned CSV files for the dashboard

### Key Cleaning Functions (`cleaner.py`)

| Class | Function | Description |
|-------|----------|-------------|
| `Cleaner` | `file_extract_marks()` | Extracts student grades from raw files |
| `Cleaner` | `file_extract_sections()` | Parses section/schedule data |
| `Cleaner` | `extract_cleaned_file()` | Merges and exports final dataset |
| `PlanCleaner` | `get_plans()` | Processes academic plan files |

---

## 🤖 Machine Learning Model

### Model: XGBoost Classifier

**Objective**: Predict whether a student will pass (مجتاز) or fail (غير مجتاز) a course.

### Training Process (`Predictor.ipynb`)

1. **Feature Engineering**
   ```
   - GPA trends (cumulative vs semester)
   - Course difficulty scores
   - Student risk profiles (failures, withdrawals, absences)
   - Credit load indicators
   - Historical success rates
   ```

2. **Model Pipeline**
   - Preprocessing with standard scaling
   - Label encoding for categorical features
   - XGBoost classification with optimized threshold

3. **Features Used**
   - Previous semester GPA
   - Course failure rates
   - Attendance patterns
   - Credit hours registered
   - Academic warnings/alerts

### Model Output
- **Prediction**: Pass/Fail status
- **Confidence Score**: Probability-based confidence
- **Threshold**: Optimized for balanced precision/recall

---

## 🛠️ Installation & Usage

### Prerequisites

```bash
Python 3.8+
pip (Python package manager)
```

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/student-analytics-dashboard.git
   cd student-analytics-dashboard
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Or manually install:
   ```bash
   pip install streamlit pandas numpy plotly scikit-learn xgboost joblib openpyxl
   ```

3. **Run the dashboard**
   ```bash
   streamlit run Main.py
   ```

4. **Access the app**
   Open your browser at `http://localhost:8501`

### Data Requirements

To use this dashboard, you need to provide:
- Student marks Excel files (الدرجات format)
- Section data Excel files (الشعب format)
- Academic plan CSV files

---

## 📁 Project Structure

```
├── Main.py                 # Main Streamlit app entry point
├── pages/
│   ├── 1_Students.py       # Student analytics page
│   ├── 2_Courses.py        # Course analytics page
│   ├── 3_Major.py          # Major/department analytics
│   └── 4_Predictor.py      # ML prediction interface
├── cleaner.py              # Data cleaning utilities
├── dataProcessor.py        # Data processing functions
├── Preproccessing.ipynb    # Data preprocessing notebook
├── Predictor.ipynb         # Model training notebook
├── Plans/                  # Academic plan files
├── screenshots/            # Dashboard screenshots
└── README.md               # This file
```

---

## 📚 Technology Stack

| Category | Technologies |
|----------|-------------|
| **Frontend** | Streamlit, Plotly |
| **Backend** | Python, Pandas, NumPy |
| **ML/AI** | XGBoost, Scikit-learn |
| **Data Processing** | OpenPyXL, Joblib |
| **Visualization** | Plotly Express, Plotly Graph Objects |

---

## 🔒 Privacy & Ethics

This project was developed with privacy-first principles:
- No actual student data is included in the repository
- All example screenshots have PII blurred
- The system is designed for authorized academic use only

---

## 📝 License

This project is for educational and academic purposes.

---

## 👤 Author

Developed for university academic performance analysis.