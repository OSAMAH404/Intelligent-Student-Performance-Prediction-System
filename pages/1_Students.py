# Import necessary libraries
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

# Set the page configuration
st.set_page_config(page_title="Student Analytics Dashboard", layout="wide", initial_sidebar_state="expanded")

# Custom CSS for better styling
st.markdown("""
    <style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

# Check if the DataFrame is loaded
if "df" not in st.session_state:
    st.warning("⚠️ No file uploaded yet. Please upload a file on the main page.")
    st.stop()

df = st.session_state.df

# Helper Functions
def course_status(value):
        # Function to determine the course status based on the grade
        if value == "محروم":
            return "محروم"
        elif value == "منسحب":
            return "منسحب"
        elif value == " راسب":
            return "راسب"

        return "مجتاز"

def get_grade_point(grade):
    """Convert grade to numerical point for analysis"""
    grade_map = {
        "أ+": 5.0, "أ": 4.75, "ب+": 4.5, "ب": 4.0,
        "ج+": 3.5, "ج": 3.0, "د+": 2.5, "د": 2.0,
        "هـ": 1.0, "ع": 0.0
    }
    return grade_map.get(grade, 0.0)

def get_level_number(level):
    """Convert Arabic level name to number"""
    level_map = {
        "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
        "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
        "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
    }
    # Try to match the level, return 0 if not found
    return level_map.get(str(level).strip(), 0)

# Color mappings
grades_colors = {
    "أ+": "#636EFA", "أ": "#EF553B", "ب+": "#00CC96", "ب": "#AB63FA",
    "ج+": "#FFA15A", "ج": "#19D3F3", "د+": "#FF6692", "د": "#B6E880",
    "هـ": "#FF97FF", "ع": "#FF5733"
}

status_colors = {
    "مجتاز": "#0000FF", "محروم": "#FF0000",
    "منسحب": "#FFFFFF", "راسب": "#000000"
}

# Main Dashboard
st.title("🎓 لوحة تحليل أداء الطلاب")
st.markdown("---")

# Sidebar for filters
with st.sidebar:
    st.header("🔍 خيارات التصفية")
    
    # Search method selection
    search_method = st.radio("طريقة البحث:", ["بالاسم", "برقم الطالب"], horizontal=True)
    
    if search_method == "بالاسم":
        # Student selection by name
        names = sorted(df["اسم الطالب"].unique())
        selected_student = st.selectbox("اختر الطالب:", names, key="student_select")
    else:
        # Student selection by ID (number input)
        selected_id = st.number_input(
            "أدخل رقم الطالب:", 
            min_value=int(df["رقم الطالب"].min()), 
            max_value=int(df["رقم الطالب"].max()),
            step=1,
            key="student_id_input"
        )
        # Check if student exists
        if selected_id in df["رقم الطالب"].values:
            selected_student = df[df["رقم الطالب"] == selected_id]["اسم الطالب"].iloc[0]
            st.success(f"✅ **الطالب:** {selected_student}")
        else:
            st.error("❌ رقم الطالب غير موجود")
            st.stop()
    
    # Term selection - filtered by selected student
    student_terms = sorted(df[df["اسم الطالب"] == selected_student]["الفصل الدراسي"].unique().tolist())
    student_terms.insert(0, "جميع الفصول")
    selected_term = st.selectbox("اختر الفصل الدراسي:", student_terms, key="term_select")
    
    # Analysis type
    st.markdown("---")
    st.header("📊 نوع التحليل")
    analysis_type = st.radio(
        "اختر نوع العرض:",
        ["نظرة عامة", "تحليل الأداء", "تحليل الحضور", "مقارنة الفصول", "مقارنة مع طالب آخر", "تفاصيل المقررات"]
    )

# Filter data based on selection
if selected_term == "جميع الفصول":
    student_data = df[df["اسم الطالب"] == selected_student].drop_duplicates(
        subset=["الفصل الدراسي", "رمز المقرر"]
    )
else:
    student_data = df[
        (df["اسم الطالب"] == selected_student) & 
        (df["الفصل الدراسي"] == selected_term)
    ].drop_duplicates(subset=["الفصل الدراسي", "رمز المقرر"])

# Add calculated columns
student_data["حالة المقرر"] = student_data["التقدير كتابة"].apply(course_status)
student_data["نقاط التقدير"] = student_data["التقدير"].apply(get_grade_point)
student_data["الأداء المعياري"] = student_data["النقاط"] / student_data["عدد الساعات"]

# Check if data exists
if student_data.empty:
    st.error("❌ لا توجد بيانات متاحة للطالب المحدد في هذا الفصل")
    st.stop()

# Get student info - use latest semester data when "جميع الفصول" is selected
if selected_term == "جميع الفصول":
    # Get the latest semester for this student
    latest_semester = student_data["الفصل الدراسي"].max()
    student_info = student_data[student_data["الفصل الدراسي"] == latest_semester].iloc[0]
else:
    student_info = student_data.iloc[0]

# Get the maximum (current) level for the student
student_all_data = df[df["اسم الطالب"] == selected_student]
student_all_data["level_number"] = student_all_data["المستوى"].apply(get_level_number)
max_level_number = student_all_data["level_number"].max()
current_level = student_all_data[student_all_data["level_number"] == max_level_number]["المستوى"].iloc[0]

# === DASHBOARD VIEWS ===

if analysis_type == "نظرة عامة":
    st.header(f"📋 نظرة عامة: {selected_student}")
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("المعدل التراكمي", f"{student_info['المعدل التراكمي']:.2f}")
    with col2:
        st.metric("المعدل الفصلي", f"{student_info['المعدل الفصلي']:.2f}")
    with col3:
        passed_courses = len(student_data[student_data["حالة المقرر"] == "مجتاز"])
        st.metric("المقررات المجتازة", f"{passed_courses}/{len(student_data)}")
    with col4:
        avg_attendance = 100 - student_data["نسبة الغياب"].mean()
        st.metric("متوسط الحضور", f"{avg_attendance:.1f}%")
    
    st.markdown("---")
    
    # Two column layout
    col1, col2 = st.columns(2)
    
    with col1:
        # GPA Trend over terms
        st.subheader("📈 اتجاه المعدل الفصلي")
        term_gpa = df[df["اسم الطالب"] == selected_student].groupby("الفصل الدراسي")[["المعدل الفصلي"]].first().reset_index()
        term_gpa = term_gpa.sort_values("الفصل الدراسي")
        
        fig_gpa = px.line(term_gpa, x="الفصل الدراسي", y="المعدل الفصلي", 
                          markers=True, line_shape="spline")
        fig_gpa.update_traces(line_color='#636EFA', marker=dict(size=10))
        fig_gpa.update_layout(height=350, yaxis_range=[0, 5])
        st.plotly_chart(fig_gpa, use_container_width=True)
    
    with col2:
        # Course Status Distribution
        st.subheader("📊 توزيع حالة المقررات")
        status_dist = student_data["حالة المقرر"].value_counts()
        
        fig_status = px.pie(values=status_dist.values, names=status_dist.index,
                           color=status_dist.index, color_discrete_map=status_colors)
        fig_status.update_traces(textposition='inside', textinfo='percent+label')
        fig_status.update_layout(height=350)
        st.plotly_chart(fig_status, use_container_width=True)
    
    # Grade Distribution
    st.subheader("🎯 توزيع التقديرات")
    grade_dist = student_data["التقدير"].value_counts().sort_index()
    
    fig_grades = px.bar(x=grade_dist.index, y=grade_dist.values,
                        color=grade_dist.index, color_discrete_map=grades_colors,
                        labels={'x': 'التقدير', 'y': 'عدد المقررات'})
    fig_grades.update_layout(showlegend=False, height=300)
    st.plotly_chart(fig_grades, use_container_width=True)

elif analysis_type == "تحليل الأداء":
    st.header("📊 تحليل أداء الطالب")
    
    # Performance by course (Standardized)
    st.subheader("الأداء المعياري للمقررات (النقاط / عدد الساعات)")
    
    # Sort by standardized performance
    student_data_sorted = student_data.sort_values("الأداء المعياري", ascending=True)
    
    fig_performance = px.bar(student_data_sorted, x="اسم المقرر", y="الأداء المعياري",
                            color="التقدير", color_discrete_map=grades_colors,
                            text="التقدير", 
                            hover_data={
                                "رمز المقرر": True,
                                "عدد الساعات": True,
                                "النقاط": True,
                                "الأداء المعياري": ":.2f"
                            })
    
    fig_performance.update_traces(textposition='outside', textfont=dict(size=14, color='white'))
    fig_performance.update_layout(
        title_text=f"أداء الطالب المعياري: {selected_student}",
        title_x=0.5,
        xaxis_tickangle=-45,
        height=500,
        showlegend=True,
        yaxis_title="الأداء المعياري (نقاط/ساعة)"
    )
    st.plotly_chart(fig_performance, use_container_width=True)
    
    st.info("💡 الأداء المعياري = النقاط ÷ عدد الساعات. هذا المقياس يساعد في المقارنة العادلة بين المقررات بغض النظر عن عدد ساعاتها.")
    
    # Performance Statistics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("متوسط الأداء المعياري", f"{student_data['الأداء المعياري'].mean():.2f}")
    with col2:
        st.metric("متوسط النقاط", f"{student_data['النقاط'].mean():.2f}")
    with col3:
        st.metric("أعلى أداء معياري", f"{student_data['الأداء المعياري'].max():.2f}")
    with col4:
        st.metric("أقل أداء معياري", f"{student_data['الأداء المعياري'].min():.2f}")
    
    # Best and Worst Performing Courses (based on standardized performance)
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏆 أفضل 5 مقررات (أداء معياري)")
        best_courses = student_data.nlargest(5, 'الأداء المعياري')[
            ['اسم المقرر', 'عدد الساعات', 'النقاط', 'الأداء المعياري', 'التقدير']
        ].round(2)
        st.dataframe(best_courses, hide_index=True, use_container_width=True)
    
    with col2:
        st.subheader("⚠️ أقل 5 مقررات أداءً (أداء معياري)")
        worst_courses = student_data.nsmallest(5, 'الأداء المعياري')[
            ['اسم المقرر', 'عدد الساعات', 'النقاط', 'الأداء المعياري', 'التقدير']
        ].round(2)
        st.dataframe(worst_courses, hide_index=True, use_container_width=True)

elif analysis_type == "تحليل الحضور":
    st.header("📅 تحليل الحضور والغياب")
    
    # Attendance by course
    fig_attendance = px.bar(student_data, x="اسم المقرر", y="نسبة الغياب",
                           color="حالة المقرر", color_discrete_map=status_colors,
                           text="حالة المقرر")
    
    fig_attendance.update_traces(textposition='outside', textfont=dict(size=14))
    fig_attendance.update_layout(
        title_text=f"نسبة الغياب في المقررات: {selected_student}",
        title_x=0.5,
        xaxis_tickangle=-45,
        height=500
    )
    fig_attendance.update_yaxes(title_text="نسبة الغياب (%)")
    st.plotly_chart(fig_attendance, use_container_width=True)
    
    # Attendance Statistics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("متوسط الغياب", f"{student_data['نسبة الغياب'].mean():.1f}%")
    with col2:
        st.metric("أعلى غياب", f"{student_data['نسبة الغياب'].max():.1f}%")
    with col3:
        deprived = len(student_data[student_data["حالة المقرر"] == "محروم"])
        st.metric("المقررات المحروم منها", deprived)
    with col4:
        good_attendance = len(student_data[student_data["نسبة الغياب"] < 10])
        st.metric("مقررات بحضور جيد", good_attendance)
    
    # Correlation between attendance and performance
    st.markdown("---")
    st.subheader("🔗 العلاقة بين الحضور والأداء")
    
    fig_corr = px.scatter(student_data, x="نسبة الغياب", y="النقاط",
                         color="التقدير", color_discrete_map=grades_colors,
                         hover_data=["اسم المقرر"], size="عدد الساعات",
                         trendline="ols")
    
    fig_corr.update_layout(height=400)
    st.plotly_chart(fig_corr, use_container_width=True)
    
    st.info("💡 الرسم البياني يوضح العلاقة بين نسبة الغياب والنقاط المحصلة. خط الاتجاه يساعد في تحديد التأثير العام للحضور على الأداء.")

elif analysis_type == "مقارنة الفصول":
    st.header("📆 مقارنة الأداء عبر الفصول الدراسية")
    
    # Get all terms data
    all_terms_data = df[df["اسم الطالب"] == selected_student]
    
    # Term comparison metrics
    term_summary = all_terms_data.groupby("الفصل الدراسي").agg({
        "المعدل الفصلي": "first",
        "رمز المقرر": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean"
    }).reset_index()
    
    term_summary.columns = ["الفصل الدراسي", "المعدل الفصلي", "عدد المقررات", "متوسط النقاط", "متوسط الغياب"]
    term_summary = term_summary.sort_values("الفصل الدراسي")
    
    # Create subplots
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("المعدل الفصلي", "عدد المقررات", "متوسط النقاط", "متوسط الغياب"),
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    # Add traces
    fig.add_trace(go.Bar(x=term_summary["الفصل الدراسي"], y=term_summary["المعدل الفصلي"],
                        marker_color='#636EFA', name="المعدل الفصلي"), row=1, col=1)
    
    fig.add_trace(go.Bar(x=term_summary["الفصل الدراسي"], y=term_summary["عدد المقررات"],
                        marker_color='#EF553B', name="عدد المقررات"), row=1, col=2)
    
    fig.add_trace(go.Bar(x=term_summary["الفصل الدراسي"], y=term_summary["متوسط النقاط"],
                        marker_color='#00CC96', name="متوسط النقاط"), row=2, col=1)
    
    fig.add_trace(go.Bar(x=term_summary["الفصل الدراسي"], y=term_summary["متوسط الغياب"],
                        marker_color='#FFA15A', name="متوسط الغياب"), row=2, col=2)
    
    fig.update_layout(height=700, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed table
    st.subheader("📋 جدول المقارنة التفصيلي")
    st.dataframe(term_summary, hide_index=True, use_container_width=True)

elif analysis_type == "مقارنة مع طالب آخر":
    st.header("👥 مقارنة بين طالبين")
    
    # Select second student for comparison
    st.subheader("اختر الطالب الثاني للمقارنة")
    
    col1, col2 = st.columns(2)
    with col1:
        comparison_method = st.radio("طريقة اختيار الطالب الثاني:", ["بالاسم", "برقم الطالب"], horizontal=True, key="comp_method")
    
    with col2:
        if comparison_method == "بالاسم":
            other_names = sorted([n for n in df["اسم الطالب"].unique() if n != selected_student])
            selected_student2 = st.selectbox("اختر الطالب الثاني:", other_names, key="student2_select")
        else:
            other_ids = [id for id in df["رقم الطالب"].unique() if df[df["رقم الطالب"] == id]["اسم الطالب"].iloc[0] != selected_student]
            selected_id2 = st.number_input(
                "أدخل رقم الطالب الثاني:", 
                min_value=int(min(other_ids)), 
                max_value=int(max(other_ids)),
                step=1,
                key="student2_id_input"
            )
            if selected_id2 in df["رقم الطالب"].values:
                selected_student2 = df[df["رقم الطالب"] == selected_id2]["اسم الطالب"].iloc[0]
                st.success(f"✅ **الطالب الثاني:** {selected_student2}")
            else:
                st.error("❌ رقم الطالب غير موجود")
                st.stop()
    
    # Get data for both students
    student1_all = df[df["اسم الطالب"] == selected_student].drop_duplicates(subset=["الفصل الدراسي", "رمز المقرر"])
    student2_all = df[df["اسم الطالب"] == selected_student2].drop_duplicates(subset=["الفصل الدراسي", "رمز المقرر"])
    
    # Get latest info for both
    student1_latest = student1_all.sort_values("الفصل الدراسي").iloc[-1]
    student2_latest = student2_all.sort_values("الفصل الدراسي").iloc[-1]
    
    st.markdown("---")
    
    # Comparison metrics
    st.subheader("📊 مقارنة المؤشرات الرئيسية")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "المعدل التراكمي",
            f"{selected_student}: {student1_latest['المعدل التراكمي']:.2f}",
            delta=f"{student1_latest['المعدل التراكمي'] - student2_latest['المعدل التراكمي']:.2f}"
        )
        st.metric(
            "",
            f"{selected_student2}: {student2_latest['المعدل التراكمي']:.2f}"
        )
    
    with col2:
        st.metric(
            "المعدل الفصلي",
            f"{selected_student}: {student1_latest['المعدل الفصلي']:.2f}",
            delta=f"{student1_latest['المعدل الفصلي'] - student2_latest['المعدل الفصلي']:.2f}"
        )
        st.metric(
            "",
            f"{selected_student2}: {student2_latest['المعدل الفصلي']:.2f}"
        )
    
    with col3:
        student1_all["حالة المقرر"] = student1_all["التقدير كتابة"].apply(course_status)
        student2_all["حالة المقرر"] = student2_all["التقدير كتابة"].apply(course_status)
        
        passed1 = len(student1_all[student1_all["حالة المقرر"] == "مجتاز"])
        passed2 = len(student2_all[student2_all["حالة المقرر"] == "مجتاز"])
        
        st.metric(
            "المقررات المجتازة",
            f"{selected_student}: {passed1}",
            delta=f"{passed1 - passed2}"
        )
        st.metric(
            "",
            f"{selected_student2}: {passed2}"
        )
    
    with col4:
        avg_attendance1 = 100 - student1_all["نسبة الغياب"].mean()
        avg_attendance2 = 100 - student2_all["نسبة الغياب"].mean()
        
        st.metric(
            "متوسط الحضور",
            f"{selected_student}: {avg_attendance1:.1f}%",
            delta=f"{avg_attendance1 - avg_attendance2:.1f}%"
        )
        st.metric(
            "",
            f"{selected_student2}: {avg_attendance2:.1f}%"
        )
    
    # GPA trends comparison
    st.markdown("---")
    st.subheader("📈 مقارنة اتجاه المعدل الفصلي")
    
    term_gpa1 = df[df["اسم الطالب"] == selected_student].groupby("الفصل الدراسي")[["المعدل الفصلي"]].first().reset_index()
    term_gpa1["الطالب"] = selected_student
    
    term_gpa2 = df[df["اسم الطالب"] == selected_student2].groupby("الفصل الدراسي")[["المعدل الفصلي"]].first().reset_index()
    term_gpa2["الطالب"] = selected_student2
    
    combined_gpa = pd.concat([term_gpa1, term_gpa2])
    combined_gpa = combined_gpa.sort_values("الفصل الدراسي")
    
    fig_comparison = px.line(combined_gpa, x="الفصل الدراسي", y="المعدل الفصلي",
                            color="الطالب", markers=True, line_shape="spline")
    fig_comparison.update_layout(height=400, yaxis_range=[0, 5])
    st.plotly_chart(fig_comparison, use_container_width=True)
    
    # Grade distribution comparison
    st.markdown("---")
    st.subheader("🎯 مقارنة توزيع التقديرات")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**{selected_student}**")
        grade_dist1 = student1_all["التقدير"].value_counts()
        fig_grades1 = px.bar(x=grade_dist1.index, y=grade_dist1.values,
                            color=grade_dist1.index, color_discrete_map=grades_colors,
                            labels={'x': 'التقدير', 'y': 'عدد المقررات'})
        fig_grades1.update_layout(showlegend=False, height=300)
        st.plotly_chart(fig_grades1, use_container_width=True)
    
    with col2:
        st.write(f"**{selected_student2}**")
        grade_dist2 = student2_all["التقدير"].value_counts()
        fig_grades2 = px.bar(x=grade_dist2.index, y=grade_dist2.values,
                            color=grade_dist2.index, color_discrete_map=grades_colors,
                            labels={'x': 'التقدير', 'y': 'عدد المقررات'})
        fig_grades2.update_layout(showlegend=False, height=300)
        st.plotly_chart(fig_grades2, use_container_width=True)
    
    # Performance summary table
    st.markdown("---")
    st.subheader("📋 جدول المقارنة التفصيلي")
    
    comparison_data = pd.DataFrame({
        "المؤشر": ["المعدل التراكمي", "المعدل الفصلي", "المقررات المجتازة", "متوسط الحضور", "المستوى الحالي", "الإنذارات"],
        selected_student: [
            f"{student1_latest['المعدل التراكمي']:.2f}",
            f"{student1_latest['المعدل الفصلي']:.2f}",
            passed1,
            f"{avg_attendance1:.1f}%",
            student1_latest['المستوى'],
            student1_latest['الإنذارات'] if pd.notna(student1_latest['الإنذارات']) else 0
        ],
        selected_student2: [
            f"{student2_latest['المعدل التراكمي']:.2f}",
            f"{student2_latest['المعدل الفصلي']:.2f}",
            passed2,
            f"{avg_attendance2:.1f}%",
            student2_latest['المستوى'],
            student2_latest['الإنذارات'] if pd.notna(student2_latest['الإنذارات']) else 0
        ]
    })
    
    st.dataframe(comparison_data, hide_index=True, use_container_width=True)

else:  # تفاصيل المقررات
    st.header("📚 تفاصيل المقررات")
    
    # Filter options
    col1, col2 = st.columns(2)
    with col1:
        status_filter = st.multiselect(
            "تصفية حسب الحالة:",
            options=student_data["حالة المقرر"].unique(),
            default=student_data["حالة المقرر"].unique()
        )
    with col2:
        sort_by = st.selectbox(
            "ترتيب حسب:",
            ["الأداء المعياري", "النقاط", "نسبة الغياب", "عدد الساعات", "التقدير"]
        )
    
    # Apply filters
    filtered_data = student_data[student_data["حالة المقرر"].isin(status_filter)]
    filtered_data = filtered_data.sort_values(sort_by, ascending=False)
    
    # Display detailed table
    display_columns = [
        "رمز المقرر", "اسم المقرر", "عدد الساعات", "النقاط", "الأداء المعياري",
        "التقدير", "نسبة الغياب", "حالة المقرر", "المحاضر"
    ]
    
    st.dataframe(
        filtered_data[display_columns].round(2),
        hide_index=True,
        use_container_width=True,
        height=400
    )
    
    # Download option
    st.download_button(
        label="📥 تحميل البيانات كملف CSV",
        data=filtered_data.to_csv(index=False).encode('utf-8-sig'),
        file_name=f"{selected_student}_courses.csv",
        mime="text/csv"
    )

# Footer with additional info
st.markdown("---")
col1, col2, col3 = st.columns(3)
with col1:
    st.info(f"**التخصص:** {student_info['التخصص']}")
with col2:
    st.info(f"**المستوى الحالي:** {current_level}")
with col3:
    warnings = student_info['الإنذارات']
    if pd.notna(warnings) and warnings != 0:
        st.warning(f"**الإنذارات:** {warnings}")
    else:
        st.success("**الإنذارات:** لا توجد")