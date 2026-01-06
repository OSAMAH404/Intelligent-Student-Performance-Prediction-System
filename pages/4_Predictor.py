import streamlit as st
import pandas as pd
import numpy as np
import os
import joblib
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px
from sklearn.metrics import confusion_matrix, classification_report

st.set_page_config(page_title="Predictor", layout="wide")

# Initialize session state for storing semester data
if 'semester_data' not in st.session_state:
    st.session_state.semester_data = None
if 'data_processed' not in st.session_state:
    st.session_state.data_processed = False

@st.cache_data
def load_data(file):
    return pd.read_csv(file) if file else None

@st.cache_resource
def load_pipeline():
    """Load the XGBoost pipeline dictionary"""
    pipeline_path = Path("student_prediction_pipeline_XGBoost_20251028.pkl")
    if not pipeline_path.exists():
        st.error(f"Pipeline file not found at: {pipeline_path}")
        st.stop()
    
    pipeline = joblib.load(pipeline_path)
    return pipeline

def create_engineered_features(df_input):
    """
    Create meaningful derived features from existing data
    Only uses columns that exist in the dataframe
    """
    df = df_input.copy()
    
    # Helper function to safely create features
    def safe_divide(numerator, denominator, default=0):
        """Safely divide, returning default if denominator is 0"""
        return numerator / (denominator + 1e-5)
    
    # 1. Academic Performance Trends
    if 'المعدل التراكمي السابق' in df.columns and 'المعدل الفصلي السابق' in df.columns:
        df['gpa_change'] = df['المعدل التراكمي السابق'] - df['المعدل الفصلي السابق']
        df['gpa_improving'] = (df['gpa_change'] > 0).astype(int)
        df['gpa_stability'] = abs(df['gpa_change'])
        df['gpa_gap'] = df['المعدل الفصلي السابق'] - df['المعدل التراكمي السابق']
        df['consistent_performer'] = (abs(df['gpa_gap']) < 0.3).astype(int)
    
    # 2. Course Difficulty Composite
    if 'prev_Cfail_rate' in df.columns and 'prev_Lfail_rate' in df.columns:
        df['course_difficulty_score'] = df['prev_Cfail_rate'] * (1 + df['prev_Lfail_rate'])
    
    if 'prev_Cavg_success' in df.columns and 'prev_Lavg_success' in df.columns:
        df['course_lecturer_synergy'] = df['prev_Cavg_success'] * df['prev_Lavg_success']
    
    # 3. Student Risk Profile
    risk_components = []
    if 'إجمالي الرسوب السابق' in df.columns:
        risk_components.append(df['إجمالي الرسوب السابق'] * 2)
    if 'إجمالي الانسحابات السابقة' in df.columns:
        risk_components.append(df['إجمالي الانسحابات السابقة'] * 1.5)
        df['total_failures'] = df.get('إجمالي الرسوب السابق', 0) + df['إجمالي الانسحابات السابقة']
    if 'إجمالي محرومات المقرر السابقة' in df.columns:
        risk_components.append(df['إجمالي محرومات المقرر السابقة'] * 2.5)
        df['total_failures'] = df.get('total_failures', 0) + df['إجمالي محرومات المقرر السابقة']
    if 'prev_avg_absent' in df.columns:
        risk_components.append(df['prev_avg_absent'] * 10)
    
    if risk_components:
        df['risk_score'] = sum(risk_components)
    
    # 4. Study Progress Indicators
    if 'معدل إتمام الخطة' in df.columns:
        df['completion_rate'] = df['معدل إتمام الخطة']
        df['on_track'] = (df['completion_rate'] >= 0.8).astype(int)
    
    if 'ساعات الخطة الدراسية' in df.columns and 'إجمالي_الساعات السابق' in df.columns:
        df['hours_remaining'] = df['ساعات الخطة الدراسية'] - df['إجمالي_الساعات السابق']
        
        if 'مجموع الساعات المسجلة ( فصلي )' in df.columns:
            df['semesters_to_graduate'] = safe_divide(
                df['hours_remaining'], 
                df['مجموع الساعات المسجلة ( فصلي )']
            )
    
    # 5. Course Load Indicators
    if 'مجموع الساعات المسجلة ( فصلي )' in df.columns:
        if 'المعدل التراكمي السابق' in df.columns:
            df['credit_load_ratio'] = safe_divide(
                df['مجموع الساعات المسجلة ( فصلي )'],
                df['المعدل التراكمي السابق']
            )
        df['overloaded'] = (df['مجموع الساعات المسجلة ( فصلي )'] > 15).astype(int)
    
    # 6. Interaction Features
    if 'المعدل التراكمي السابق' in df.columns and 'prev_Cfail_rate' in df.columns:
        df['gpa_x_difficulty'] = df['المعدل التراكمي السابق'] * (1 - df['prev_Cfail_rate'])
    
    if 'prev_avg_absent' in df.columns and 'prev_Cfail_rate' in df.columns:
        df['absence_x_difficulty'] = df['prev_avg_absent'] * df['prev_Cfail_rate']
    
    if 'risk_score' in df.columns and 'course_difficulty_score' in df.columns:
        df['risk_x_difficulty'] = df['risk_score'] * df['course_difficulty_score']
    
    # 7. Success Probability Indicators
    if 'مجموع الساعات المحتسبة ( فصلي ) السابق' in df.columns and 'مجموع الساعات المسجلة ( فصلي ) السابق' in df.columns:
        df['historical_success_rate'] = safe_divide(
            df['مجموع الساعات المحتسبة ( فصلي ) السابق'],
            df['مجموع الساعات المسجلة ( فصلي ) السابق']
        )
    
    # 8. Course-Specific Risk
    if 'prev_Cfail_rate' in df.columns and 'المعدل التراكمي السابق' in df.columns:
        df['course_risk_for_student'] = safe_divide(
            df['prev_Cfail_rate'] * (5 - df['المعدل التراكمي السابق']),
            5
        )
    
    return df

tab_1, tab_2, tab_3 = st.tabs(["👤 Student", "🏫 All", "📄 Add Files"])

if os.path.isfile("forTraining.csv"):
    numeric_columns = ["عدد الساعات","مجموع الساعات المسجلة ( فصلي )","المعدل الفصلي السابق","المعدل التراكمي السابق",
                    "مجموع الساعات المسجلة ( فصلي ) السابق","مجموع الساعات المحتسبة ( فصلي ) السابق","مجموع النقاط ( فصلي ) السابق",
                    "إجمالي النقاط السابق","prev_avg_absent","إجمالي_الساعات السابق","عدد المقررات المنسحبة في الفصل السابق",
                    "إجمالي انسحاب فصل السابقة","إجمالي الانسحابات السابقة","عدد المقررات الراسبة في الفصل السابقة","إجمالي الرسوب السابق"
                    ,"عدد المقررات المحرومة في الفصل السابقة","إجمالي محرومات المقرر السابقة","prev_Cavg_success","prev_Cfail_rate",
                    "prev_Lavg_success","prev_Lfail_rate","ساعات الخطة الدراسية","معدل إتمام الخطة"]
    
    categorical_columns = ["تدريب","تمارين","عملي","محاضرة","مشروع","التخصص","مستوى المقرر","الفئة","المجموعة","الفصل","نظام الفصول","مقرر من قسم","is_dropped"]
    target_column = "حالة المقرر"

    with st.spinner("Loading data..."):
        df = load_data("forTraining.csv")[["رقم الطالب","اسم الطالب","رمز المقرر","اسم المقرر","الفصل الدراسي"] + numeric_columns + categorical_columns + [target_column]]
        dfs = df[df["الفصل الدراسي"] >= 461]
    
    with tab_1:
        # Controls
        semesters = dfs["الفصل الدراسي"].dropna().unique()
        semester_input = st.selectbox("Semester:", sorted(semesters),key=1)
        ID = st.text_input("Enter Student ID 👇", max_chars=9)
        predict_clicked = st.button("Predict",key=2)

        st.divider()

        if ID:
            # Filter by ID + selected semester
            try:
                sid = int(ID)
            except ValueError:
                st.error("Student ID must be numeric.")
                st.stop()

            categorical_to_encode = [col for col in categorical_columns 
                                    if col not in ["تدريب","تمارين","عملي","محاضرة","مشروع","is_dropped"]]
            
            dfq = pd.get_dummies(df, 
                                columns=categorical_to_encode, 
                                dtype=int)
            dfq = dfq[(dfq["رقم الطالب"] == sid) & (dfq['الفصل الدراسي'] == int(semester_input))]
            if dfq.empty:
                st.warning("⚠️ No records found for this student ID in the selected semester.")
                st.stop()
                
            st.metric("اسم الطالب: ", value=dfq["اسم الطالب"].unique()[0])
            
            # Apply feature engineering
            with st.spinner("Applying feature engineering..."):
                dfq_engineered = create_engineered_features(dfq)
                
            X_test = dfq_engineered.drop("حالة المقرر", axis=1)
            y_test = dfq_engineered["حالة المقرر"].astype(str).apply(lambda x: "مجتاز" if x == "مجتاز" else "غير مجتاز").tolist()

            # Load pipeline
            with st.spinner("Loading XGBoost pipeline..."):
                pipeline = load_pipeline()
            
            # Transform and predict
            X_processed = pipeline['preprocessor'].transform(X_test)
            X_processed = pd.DataFrame(X_processed, columns=pipeline['feature_names'], index=X_test.index)
            
            try:
                if pipeline['model_type'] == 'DeepLearning':
                    prob_raw = pipeline['model'].predict(X_processed)
                    prob_pass = prob_raw.flatten()
                else:
                    proba = pipeline['model'].predict_proba(X_processed)
                    prob_pass = proba[:, 1]
                
                predictions = (prob_pass > pipeline['optimal_threshold']).astype(int)
                y_pred_lbl = pipeline['label_encoder'].inverse_transform(predictions)
                conf = np.array([abs(p - 0.5) * 2 for p in prob_pass])
                    
            except Exception as e:
                st.error(f"Error during prediction: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
                st.stop()

            # Get course info
            courses_code = dfq["رمز المقرر"].tolist()
            courses_name = dfq["اسم المقرر"].tolist()
            n = min(len(courses_code), len(y_test), len(y_pred_lbl))
            
            if n == 0:
                st.warning("No course rows to display.")
                st.stop()

            # Create tabs
            tab1, tab2 = st.tabs(["📋 Predictions", "📊 Analysis"])
            
            with tab1:
                st.markdown("### Course Predictions")
                header = st.columns([5, 3, 3, 2])
                header[0].markdown("**Course**")
                header[1].markdown("**Actual**")
                header[2].markdown("**Predicted**")
                header[3].markdown("**Conf.**")

                for i in range(n):
                    cols = st.columns([5, 3, 3, 2])
                    cols[0].markdown(f"**{courses_code[i]}**<br><span style='color:#666;'>{courses_name[i]}</span>", unsafe_allow_html=True)
                    
                    actual = y_test[i]
                    cols[1].markdown(f"<span style='font-size:16px'>{actual}</span>", unsafe_allow_html=True)
                    
                    if predict_clicked:
                        pred = str(y_pred_lbl[i])
                        if pred not in ["مجتاز", "غير مجتاز"]:
                            pred = "مجتاز" if pred in ["1", "pass", "Pass"] else "غير مجتاز"
                        
                        color = "#2e7d32" if pred == "مجتاز" else "#c62828"
                        cols[2].markdown(f"<span style='font-size:16px; color:{color}'>{pred}</span>", unsafe_allow_html=True)
                        if conf[i] is not None:
                            cols[3].markdown(f"{conf[i]*100:.1f}%")
                    else:
                        cols[2].markdown("—")
                        cols[3].markdown("—")
                
            
            with tab2:
                if predict_clicked:
                    st.markdown("### Prediction Analysis")
                    
                    y_pred_normalized = [str(p) if p in ["مجتاز", "غير مجتاز"] 
                                    else ("مجتاز" if p in ["1", "pass", "Pass"] else "غير مجتاز") 
                                    for p in y_pred_lbl]
                    
                    cm = confusion_matrix(y_test, y_pred_normalized, labels=["مجتاز", "غير مجتاز"])
                    
                    col1, col2, col3 = st.columns(3)
                    accuracy = (cm[0,0] + cm[1,1]) / cm.sum()
                    precision_pass = cm[0,0] / (cm[0,0] + cm[1,0]) if (cm[0,0] + cm[1,0]) > 0 else 0
                    recall_pass = cm[0,0] / (cm[0,0] + cm[0,1]) if (cm[0,0] + cm[0,1]) > 0 else 0
                    
                    col1.metric("Accuracy", f"{accuracy*100:.1f}%")
                    col2.metric("Precision (Pass)", f"{precision_pass*100:.1f}%")
                    col3.metric("Recall (Pass)", f"{recall_pass*100:.1f}%")
                    
                    fig = go.Figure(data=go.Heatmap(
                        z=cm,
                        x=["Predicted: مجتاز", "Predicted: غير مجتاز"],
                        y=["Actual: مجتاز", "Actual: غير مجتاز"],
                        text=cm,
                        texttemplate="%{text}",
                        textfont={"size": 20},
                        colorscale='Blues',
                        showscale=True
                    ))
                    
                    fig.update_layout(
                        title="Confusion Matrix",
                        xaxis_title="Predicted",
                        yaxis_title="Actual",
                        height=500,
                        font=dict(size=14)
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    st.markdown("### Prediction Breakdown")
                    breakdown_col1, breakdown_col2 = st.columns(2)
                    
                    with breakdown_col1:
                        st.markdown("**Actual Distribution**")
                        actual_counts = pd.Series(y_test).value_counts()
                        fig_actual = px.pie(
                            values=actual_counts.values,
                            names=actual_counts.index,
                            title="Actual Outcomes",
                            color_discrete_map={"مجتاز": "#2e7d32", "غير مجتاز": "#c62828"}
                        )
                        st.plotly_chart(fig_actual, use_container_width=True)
                    
                    with breakdown_col2:
                        st.markdown("**Predicted Distribution**")
                        pred_counts = pd.Series(y_pred_normalized).value_counts()
                        fig_pred = px.pie(
                            values=pred_counts.values,
                            names=pred_counts.index,
                            title="Predicted Outcomes",
                            color_discrete_map={"مجتاز": "#2e7d32", "غير مجتاز": "#c62828"}
                        )
                        st.plotly_chart(fig_pred, use_container_width=True)
                    
                    st.markdown("### Detailed Classification Report")
                    report = classification_report(y_test, y_pred_normalized, output_dict=True)
                    report_df = pd.DataFrame(report).transpose()
                    st.dataframe(report_df.style.format("{:.2f}"), use_container_width=True)
                    
                else:
                    st.info("👆 Click the 'Predict' button to see analysis")

            st.divider()
        if not predict_clicked or not ID:
            st.info("👆 Click the 'Predict' button to see analysis")
    
    with tab_2:
        semesters = dfs["الفصل الدراسي"].dropna().unique()
        semester_input = st.selectbox("Semester:", sorted(semesters),key=3)
        predict_clicked2 = st.button("Predict",key=4)

        st.divider()    
        categorical_to_encode = [col for col in categorical_columns 
                                    if col not in ["تدريب","تمارين","عملي","محاضرة","مشروع","is_dropped"]]
            
        dfq = pd.get_dummies(df, 
                                columns=categorical_to_encode, 
                                dtype=int)
        
        dfq = dfq[(dfq["الفصل الدراسي"] == semester_input)]    
        if dfq.empty:
            st.warning("⚠️ No records found for this student ID in the selected semester.")
            st.stop()
                            
        with st.spinner("Applying feature engineering..."):
            dfq_engineered = create_engineered_features(dfq)
                
        X_test = dfq_engineered.drop("حالة المقرر", axis=1)
        y_test = dfq_engineered["حالة المقرر"].astype(str).apply(lambda x: "مجتاز" if x == "مجتاز" else "غير مجتاز").tolist()

        with st.spinner("Loading XGBoost pipeline..."):
            pipeline = load_pipeline()
            
        X_processed = pipeline['preprocessor'].transform(X_test)
        X_processed = pd.DataFrame(X_processed, columns=pipeline['feature_names'], index=X_test.index)
            
        try:
            if pipeline['model_type'] == 'DeepLearning':
                prob_raw = pipeline['model'].predict(X_processed)
                prob_pass = prob_raw.flatten()
            else:
                proba = pipeline['model'].predict_proba(X_processed)
                prob_pass = proba[:, 1]
                
            predictions = (prob_pass > pipeline['optimal_threshold']).astype(int)
            y_pred_lbl = pipeline['label_encoder'].inverse_transform(predictions)
            conf = np.array([abs(p - 0.5) * 2 for p in prob_pass])
                    
        except Exception as e:
            st.error(f"Error during prediction: {str(e)}")
            import traceback
            st.code(traceback.format_exc())
            st.stop()

        courses_code = dfq["رمز المقرر"].tolist()
        courses_name = dfq["اسم المقرر"].tolist()
        n = min(len(courses_code), len(y_test), len(y_pred_lbl))
            
        if n == 0:
            st.warning("No course rows to display.")
            st.stop()

        if predict_clicked2:
            st.markdown("### Prediction Analysis")
            
            y_pred_normalized = [str(p) if p in ["مجتاز", "غير مجتاز"] 
                            else ("مجتاز" if p in ["1", "pass", "Pass"] else "غير مجتاز") 
                            for p in y_pred_lbl]
            
            cm = confusion_matrix(y_test, y_pred_normalized, labels=["مجتاز", "غير مجتاز"])
            
            col1, col2, col3 = st.columns(3)
            accuracy = (cm[0,0] + cm[1,1]) / cm.sum()
            precision_pass = cm[0,0] / (cm[0,0] + cm[1,0]) if (cm[0,0] + cm[1,0]) > 0 else 0
            recall_pass = cm[0,0] / (cm[0,0] + cm[0,1]) if (cm[0,0] + cm[0,1]) > 0 else 0
            
            col1.metric("Accuracy", f"{accuracy*100:.1f}%")
            col2.metric("Precision (Pass)", f"{precision_pass*100:.1f}%")
            col3.metric("Recall (Pass)", f"{recall_pass*100:.1f}%")
            
            fig = go.Figure(data=go.Heatmap(
                z=cm,
                x=["Predicted: مجتاز", "Predicted: غير مجتاز"],
                y=["Actual: مجتاز", "Actual: غير مجتاز"],
                text=cm,
                texttemplate="%{text}",
                textfont={"size": 20},
                colorscale="RdBu",
                showscale=True
            ))
            
            fig.update_layout(
                title="Confusion Matrix",
                xaxis_title="Predicted",
                yaxis_title="Actual",
                height=500,
                font=dict(size=14)
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("### Prediction Breakdown")
            breakdown_col1, breakdown_col2 = st.columns(2)
            
            with breakdown_col1:
                st.markdown("**Actual Distribution**")
                actual_counts = pd.Series(y_test).value_counts()
                fig_actual = px.pie(
                    values=actual_counts.values,
                    names=actual_counts.index,
                    title="Actual Outcomes",
                    color_discrete_map=px.colors.sequential.RdBu
                )
                st.plotly_chart(fig_actual, use_container_width=True)
            
            with breakdown_col2:
                st.markdown("**Predicted Distribution**")
                pred_counts = pd.Series(y_pred_normalized).value_counts()
                fig_pred = px.pie(
                    values=pred_counts.values,
                    names=pred_counts.index,
                    title="Predicted Outcomes",
                    color_discrete_map=px.colors.qualitative.Pastel1
                )
                st.plotly_chart(fig_pred, use_container_width=True)
            
            st.markdown("### Detailed Classification Report")
            report = classification_report(y_test, y_pred_normalized, output_dict=True)
            report_df = pd.DataFrame(report).transpose()
            st.dataframe(report_df.style.format("{:.2f}"), use_container_width=True)
                    
        else:
             st.info("👆 Click the 'Predict' button to see analysis")
    
    with tab_3:
        st.markdown("### 📤 Upload New Semester Data")
        
        uploaded_file = st.file_uploader("Upload new semester Excel file", type=['xlsx'])
        
        if uploaded_file is not None:
            from dataProcessor import DataProcessor
            from cleaner import Cleaner
            dp = DataProcessor()
            import re
            new_name = uploaded_file.name
            
            if "الشعب" not in new_name:
                st.warning("Need specific file to upload")  
                st.stop()
            
            @st.cache_data
            def load_uploaded_file(uploaded_file):
                return pd.read_excel(uploaded_file, engine="openpyxl")
                
            section_data = load_uploaded_file(uploaded_file)
            section_semester = int(re.search(r"\d+", new_name).group())
            
            pattern = re.compile(r'^\d{3}Full_Cur\.csv$')
            plan_name = [f for f in os.listdir("Plans") if os.path.isfile(os.path.join("Plans", f)) and pattern.match(f)][0]
            plan_data = pd.read_csv(rf"Plans\{plan_name}")
            plan_semester = int(re.search(r"\d+", plan_name).group())
            
            if plan_semester < section_semester:
                st.warning("The new file doesn't match the plan file, please add new plan for the new uploaded file")
                st.stop()
            
            # Process data only once and store in session state
            if st.session_state.semester_data is None:
                with st.spinner("Processing uploaded data..."):
                    new_data = dp.createTrainingdf(dp.add_new_sdf(section_data, plan_data, section_semester, Cleaner()))
                    st.session_state.semester_data = new_data.copy()
                    st.success(f"✅ File uploaded successfully!")
            
            semester_data = st.session_state.semester_data.copy()
            
            if 'الفصل الدراسي' in semester_data.columns:
                selected_semester = st.selectbox("Select Semester:", section_semester, key="upload_semester")
                                
                if 'مجموع الساعات المسجلة ( فصلي )' in semester_data.columns:
                    missing_hours = semester_data[semester_data['مجموع الساعات المسجلة ( فصلي )'].isna()]
                    
                    if not missing_hours.empty:
                        st.markdown("#### Fill Missing Hours")
                        
                        fill_tab1, fill_tab2 = st.tabs(["🔄 Auto Fill", "✍️ Manual Fill"])
                        
                        with fill_tab1:                            
                            auto_fill_btn = st.button("🔄 Auto-Fill All", key="auto_fill_all_btn", 
                                                    help="Automatically fill missing hours by summing credit hours grouped by student and semester")
                            
                            if auto_fill_btn:
                                with st.spinner("Auto-filling missing hours..."):
                                    hours_sum = st.session_state.semester_data.groupby(['الفصل الدراسي', 'رقم الطالب'])['عدد الساعات'].sum()
                                    mask = st.session_state.semester_data['مجموع الساعات المسجلة ( فصلي )'].isna()
                                    
                                    for idx in st.session_state.semester_data[mask].index:
                                        semester = st.session_state.semester_data.loc[idx, 'الفصل الدراسي']
                                        student = st.session_state.semester_data.loc[idx, 'رقم الطالب']
                                        
                                        if (semester, student) in hours_sum.index:
                                            st.session_state.semester_data.loc[idx, 'مجموع الساعات المسجلة ( فصلي )'] = hours_sum[(semester, student)]
                                    
                                    rows_updated = mask.sum()
                                    st.success(f"✅ Auto-filled {rows_updated} records successfully!")
                                    st.rerun()
                        
                        with fill_tab2:
                            st.markdown("#### Manual Fill (Optional)")
                            
                            # Table Form Layout using columns
                            col_input1, col_input2, col_btn = st.columns([2, 2, 1])
                            
                            with col_input1:
                                student_id_input = st.text_input("Enter Student ID:", max_chars=9, key="missing_hours_id")
                            with col_input2:
                                hours_input = st.number_input("Enter Hours:", min_value=0, max_value=30, value=0, key="hours_value")
                            with col_btn:
                                st.markdown("<br>", unsafe_allow_html=True) # Align button
                                fill_button = st.button("Fill", key="fill_hours_btn", use_container_width=True)
                            
                            if fill_button:
                                try:
                                    sid = int(student_id_input)
                                    mask = (st.session_state.semester_data['رقم الطالب'] == sid) & (st.session_state.semester_data['مجموع الساعات المسجلة ( فصلي )'].isna())
                                    rows_updated = mask.sum()
                                    
                                    if rows_updated > 0:
                                        st.session_state.semester_data.loc[mask, 'مجموع الساعات المسجلة ( فصلي )'] = hours_input
                                        st.success(f"✅ Updated {rows_updated} rows for student {sid}")
                                        st.rerun()
                                    else:
                                        st.warning(f"No missing hours found for student {sid}")
                                except ValueError:
                                    st.error("Student ID must be numeric")

                            st.markdown("---")
                            
                            # Predict button specifically for manual fill scenario
                            predict_single = st.button(f"Predict for Student {student_id_input}" if student_id_input else "Predict for Student", key="predict_single_btn")

                            if predict_single:
                                if not student_id_input:
                                    st.error("Please enter a Student ID")
                                else:
                                    try:
                                        sid = int(student_id_input)
                                        
                                        # Use the main semester data
                                        student_mask = (st.session_state.semester_data['رقم الطالب'] == sid) & (st.session_state.semester_data['الفصل الدراسي'] == selected_semester)
                                        student_data = st.session_state.semester_data[student_mask]
                                        
                                        if student_data.empty:
                                            st.warning("Student not found in this semester.")
                                        elif student_data['مجموع الساعات المسجلة ( فصلي )'].isna().any():
                                            st.warning("⚠️ This student still has missing hours. Please fill them above first.")
                                        else:
                                            # Feature Engineering
                                            processed_data = semester_data.copy()
                                            categorical_to_encode = [col for col in categorical_columns 
                                                                    if col not in ["تدريب","تمارين","عملي","محاضرة","مشروع","is_dropped"]]
                                            
                                            dfq = pd.get_dummies(processed_data, columns=categorical_to_encode, dtype=int)
                                            dfq_engineered = create_engineered_features(dfq)
                                            
                                            # Filter for student
                                            X_names = pd.DataFrame(dfq_engineered[["الفصل الدراسي","رقم الطالب","اسم الطالب","رمز المقرر","اسم المقرر"]], index=dfq_engineered.index)
                                            X_name_indecies = X_names[(X_names["رقم الطالب"]==sid) & (X_names["الفصل الدراسي"]==selected_semester)].index
                                            
                                            # Prediction
                                            X_test = dfq_engineered.drop("حالة المقرر", axis=1) if "حالة المقرر" in dfq_engineered.columns else dfq_engineered
                                            X_test['مستوى المقرر_إختيارية'] = X_test['مستوى المقرر_لايوجد']
                                            
                                            pipeline = load_pipeline()
                                            X_test_student = X_test.loc[X_name_indecies]
                                            
                                            if X_test_student.empty:
                                                st.error("Error processing student data.")
                                            else:
                                                X_processed = pipeline['preprocessor'].transform(X_test_student)
                                                X_processed = pd.DataFrame(X_processed, columns=pipeline['feature_names'], index=X_test_student.index)
                                                
                                                if pipeline['model_type'] == 'DeepLearning':
                                                    prob_raw = pipeline['model'].predict(X_processed)
                                                    prob_pass = prob_raw.flatten()
                                                else:
                                                    proba = pipeline['model'].predict_proba(X_processed)
                                                    prob_pass = proba[:, 1]
                                                
                                                predictions = (prob_pass > pipeline['optimal_threshold']).astype(int)
                                                y_pred_lbl = pipeline['label_encoder'].inverse_transform(predictions)
                                                conf = np.array([abs(p - 0.5) * 2 for p in prob_pass])
                                                
                                                df_result = dfq_engineered.loc[X_name_indecies].copy()
                                                df_result['predicted_status'] = y_pred_lbl
                                                df_result['confidence'] = conf
                                                df_result['pass_probability'] = prob_pass
                                                
                                                # Display Results
                                                st.success("✅ Prediction Successful")
                                                c1, c2 = st.columns([0.7, 0.3])
                                                with c1:
                                                    st.metric("اسم الطالب", df_result["اسم الطالب"].unique()[0] if "اسم الطالب" in df_result else "Unknown")
                                                with c2:
                                                    st.metric("رقم الطالب", str(sid))
                                                
                                                display_cols = ['رمز المقرر', 'اسم المقرر', 'عدد الساعات', 'predicted_status', 'confidence']
                                                final_cols = [c for c in display_cols if c in df_result.columns]
                                                df_display = df_result[final_cols].copy()
                                                df_display['confidence'] = df_display['confidence'].apply(lambda x: f"{x*100:.1f}%")
                                                
                                                st.dataframe(df_display, use_container_width=True, hide_index=True)
                                                
                                                # Download
                                                csv = df_result.to_csv(index=False).encode('utf-8-sig')
                                                st.download_button(
                                                    label="📥 Download Student Predictions",
                                                    data=csv,
                                                    file_name=f'{sid}_predictions_semester_{selected_semester}.csv',
                                                    mime='text/csv',
                                                    key='download_single_prediction'
                                                )
                                                
                                                # Add Visualization for Single Student
                                                st.markdown("### 📈 Visual Analysis")
                                                viz_col1, viz_col2 = st.columns(2)
                                                
                                                with viz_col1:
                                                    # Pass/Fail Pie Chart for this student
                                                    pred_counts = pd.Series(y_pred_lbl).value_counts()
                                                    fig_pred = px.pie(
                                                        values=pred_counts.values,
                                                        names=pred_counts.index,
                                                        title=f"Predicted Outcomes for {sid}",
                                                        color_discrete_map={"مجتاز": "#2e7d32", "غير مجتاز": "#c62828"}
                                                    )
                                                    st.plotly_chart(fig_pred, use_container_width=True)
                                                
                                                with viz_col2:
                                                    # Confidence Histogram for this student
                                                    fig_conf = px.histogram(
                                                        x=conf,
                                                        nbins=10,
                                                        title="Prediction Confidence",
                                                        labels={'x': 'Confidence', 'y': 'Count'}
                                                    )
                                                    st.plotly_chart(fig_conf, use_container_width=True)

                                    except ValueError:
                                        st.error("Invalid ID format")

                    
                    # Refresh semester_data
                    semester_data = st.session_state.semester_data.copy()
                    remaining_missing = semester_data['مجموع الساعات المسجلة ( فصلي )'].isna().sum()
                    
                    st.markdown("---")
                    
                    # Predict All Button
                    if remaining_missing == 0:
                        predict = st.button("🔄 Process Data & Predict (All Students)", key="process_new_data")
                        
                        if predict:
                            with st.spinner("Processing new data and generating predictions..."):
                                try:
                                    processed_data = semester_data.copy()
                                    categorical_to_encode = [col for col in categorical_columns 
                                                            if col not in ["تدريب","تمارين","عملي","محاضرة","مشروع","is_dropped"]]
                                    dfq = pd.get_dummies(processed_data, columns=categorical_to_encode, dtype=int)
                                    dfq_engineered = create_engineered_features(dfq)
                                    dfq_engineered = dfq_engineered[dfq_engineered['الفصل الدراسي'] == selected_semester]
                                    
                                    if dfq_engineered.empty:
                                        st.error(f"❌ No data found for semester {selected_semester}")
                                        st.stop()
                                    
                                    X_test = dfq_engineered.drop("حالة المقرر", axis=1) if "حالة المقرر" in dfq_engineered.columns else dfq_engineered
                                    X_test['مستوى المقرر_إختيارية'] = X_test['مستوى المقرر_لايوجد']
                                    pipeline = load_pipeline()
                                    X_processed = pipeline['preprocessor'].transform(X_test)
                                    X_processed = pd.DataFrame(X_processed, columns=pipeline['feature_names'], index=X_test.index)
                                    
                                    if pipeline['model_type'] == 'DeepLearning':
                                        prob_raw = pipeline['model'].predict(X_processed)
                                        prob_pass = prob_raw.flatten()
                                    else:
                                        proba = pipeline['model'].predict_proba(X_processed)
                                        prob_pass = proba[:, 1]
                                    
                                    predictions = (prob_pass > pipeline['optimal_threshold']).astype(int)
                                    y_pred_lbl = pipeline['label_encoder'].inverse_transform(predictions)
                                    conf = np.array([abs(p - 0.5) * 2 for p in prob_pass])
                                    
                                    dfq_engineered['predicted_status'] = y_pred_lbl
                                    dfq_engineered['confidence'] = conf
                                    dfq_engineered['pass_probability'] = prob_pass
                                    
                                    st.session_state.predictions_data = dfq_engineered.copy()
                                    
                                    st.markdown("### 📊 Prediction Results")
                                    col1, col2, col3 = st.columns(3)
                                    col1.metric("Total Records", len(dfq_engineered))
                                    col2.metric("Predicted Pass", (y_pred_lbl == 'مجتاز').sum())
                                    col3.metric("Predicted Fail", (y_pred_lbl == 'غير مجتاز').sum())
                                    
                                    display_cols = []
                                    for c in ['رقم الطالب','اسم الطالب','رمز المقرر','اسم المقرر']:
                                        if c in dfq_engineered.columns: display_cols.append(c)
                                    display_cols.extend(['predicted_status', 'confidence', 'pass_probability'])
                                    
                                    results_df = dfq_engineered[display_cols].copy()
                                    results_df['confidence'] = results_df['confidence'].apply(lambda x: f"{x*100:.1f}%")
                                    results_df['pass_probability'] = results_df['pass_probability'].apply(lambda x: f"{x*100:.1f}%")
                                    
                                    st.dataframe(results_df, use_container_width=True, hide_index=True)
                                    
                                    st.markdown("---")
                                    st.markdown("### 📥 Download Options")
                                    col1, col2 = st.columns(2)
                                    with col1:
                                        csv = results_df.to_csv(index=False).encode('utf-8-sig')
                                        st.download_button("📥 Download Full Predictions", csv, f'predictions_semester_{selected_semester}.csv', 'text/csv', key='download_predictions')
                                    with col2:
                                        if 'رمز المقرر' in dfq_engineered.columns:
                                            course_summary = dfq_engineered.groupby(['رمز المقرر', 'اسم المقرر']).agg({'predicted_status': lambda x: (x == 'مجتاز').sum()}).reset_index()
                                            fail_counts = dfq_engineered.groupby(['رمز المقرر', 'اسم المقرر']).agg({'predicted_status': lambda x: (x == 'غير مجتاز').sum()}).reset_index()
                                            course_summary.columns = ['رمز المقرر', 'اسم المقرر', 'عدد الطلاب الناجحين']
                                            course_summary['عدد الطلاب الراسبين'] = fail_counts['predicted_status']
                                            course_summary['إجمالي الطلاب'] = course_summary['عدد الطلاب الناجحين'] + course_summary['عدد الطلاب الراسبين']
                                            course_summary['نسبة النجاح'] = (course_summary['عدد الطلاب الناجحين'] / course_summary['إجمالي الطلاب'] * 100).round(2)
                                            course_summary = course_summary.sort_values('رمز المقرر')
                            
                                            csv_summary = course_summary.to_csv(index=False).encode('utf-8-sig')
                                            st.download_button("📊 Download Course Summary", csv_summary, f'course_summary_semester_{selected_semester}.csv', 'text/csv', key='download_course_summary')
                                    st.dataframe(course_summary,use_container_width=True)
                                    st.markdown("---")
                                    st.markdown("### 📈 Prediction Analysis")
                                    viz_col1, viz_col2 = st.columns(2)
                                    with viz_col1:
                                        pred_counts = pd.Series(y_pred_lbl).value_counts()
                                        fig_pred = px.pie(values=pred_counts.values, names=pred_counts.index, title="Predicted Outcomes Distribution", color_discrete_map={"مجتاز": "#2e7d32", "غير مجتاز": "#c62828"})
                                        st.plotly_chart(fig_pred, use_container_width=True)
                                    with viz_col2:
                                        fig_conf = px.histogram(x=conf, nbins=20, title="Prediction Confidence Distribution", labels={'x': 'Confidence', 'y': 'Count'})
                                        st.plotly_chart(fig_conf, use_container_width=True)
                                    
                                    if 'رمز المقرر' in dfq_engineered.columns:
                                        st.markdown("---")
                                        st.markdown("### 📚 Course-Level Analysis")
                                        course_summary_sorted = course_summary.sort_values('نسبة النجاح')
                                        fig_courses = px.bar(course_summary_sorted.head(10), x='اسم المقرر', y=['عدد الطلاب الناجحين', 'عدد الطلاب الراسبين'], title="Top 10 Courses with Lowest Success Rates", barmode='stack', color_discrete_map={'عدد الطلاب الناجحين': '#2e7d32', 'عدد الطلاب الراسبين': '#c62828'})
                                        st.plotly_chart(fig_courses, use_container_width=True)
                                        
                                    st.session_state.data_processed = True
                                    
                                except Exception as e:
                                    st.error(f"Error processing data: {str(e)}")
                                    import traceback
                                    st.code(traceback.format_exc())

                else:
                    st.error("Column 'مجموع الساعات المسجلة ( فصلي )' not found in the uploaded file")
            else:
                st.error("Column 'الفصل الدراسي' not found in the uploaded file")
        else:
            st.info("👆 Upload an Excel file to get started")
            st.session_state.semester_data = None
            st.session_state.data_processed = False