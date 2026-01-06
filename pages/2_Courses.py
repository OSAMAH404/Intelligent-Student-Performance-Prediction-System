import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

st.set_page_config(page_title="Course Analytics Dashboard", layout="wide", initial_sidebar_state="expanded")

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

# Check if DataFrame is loaded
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
    """Convert grade to numerical point"""
    grade_map = {
        "أ+": 5.0, "أ": 4.75, "ب+": 4.5, "ب": 4.0,
        "ج+": 3.5, "ج": 3.0, "د+": 2.5, "د": 2.0,
        "هـ": 1.0, "ع": 0.0
    }
    return grade_map.get(grade, 0.0)

def calculate_success_rate(course_data):
    """Calculate course success rate"""
    passed = len(course_data[course_data["حالة المقرر"] == "مجتاز"])
    total = len(course_data)
    return (passed / total * 100) if total > 0 else 0

# Color mappings
grades_colors = {
    "أ+": "#636EFA", "أ": "#EF553B", "ب+": "#00CC96", "ب": "#AB63FA",
    "ج+": "#FFA15A", "ج": "#19D3F3", "د+": "#FF6692", "د": "#B6E880",
    "هـ": "#FF97FF", "ع": "#FF5733", "ح": "#808080"
}

status_colors = {
    "مجتاز": "#00CC96", "محروم": "#EF553B",
    "منسحب": "#FFA15A", "راسب": "#FF6692"
}

grade_order = ["أ+", "أ", "ب+", "ب", "ج+", "ج", "د+", "د", "هـ", "ع", "ح"]

# Level order for sorting
level_order = {
    "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
    "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
    "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
}

# Main Dashboard
st.title("📚 لوحة تحليل المقررات")
st.markdown("---")

# Sidebar for filters
with st.sidebar:
    st.header("🔍 خيارات التصفية")
    
    # Course selection
    courses = sorted(df["اسم المقرر"].unique())
    selected_course = st.selectbox("اختر المقرر:", courses, key="course_select")
    
    # Term selection - filtered by selected course
    course_terms = sorted(df[df["اسم المقرر"] == selected_course]["الفصل الدراسي"].unique().tolist())
    course_terms.insert(0, "جميع الفصول")
    selected_term = st.selectbox("اختر الفصل الدراسي:", course_terms, key="term_select")
    
    # Analysis type
    st.markdown("---")
    st.header("📊 نوع التحليل")
    analysis_type = st.radio(
        "اختر نوع العرض:",
        ["نظرة عامة", "تحليل الأداء", "تحليل الشعب", "تحليل المحاضرين", "توزيع التخصصات", "مقارنة الفصول", "تفاصيل الطلاب"]
    )

# Filter data for selected course
course_data = df[df["اسم المقرر"] == selected_course].drop_duplicates(
    subset=["رقم الطالب", "الفصل الدراسي", "رمز المقرر"]
).copy()

# Filter by term if specific term is selected
if selected_term != "جميع الفصول":
    course_data = course_data[course_data["الفصل الدراسي"] == selected_term]

# Add calculated columns
course_data["حالة المقرر"] = course_data["التقدير كتابة"].apply(course_status)
course_data["نقاط التقدير"] = course_data["التقدير"].apply(get_grade_point)

# Calculate key metrics
total_students = len(course_data)
success_rate = calculate_success_rate(course_data)
avg_points = course_data["النقاط"].mean()
avg_attendance = 100 - course_data["نسبة الغياب"].mean()
total_sections = len(course_data["الشعبة"].unique())
total_instructors = len(course_data["المحاضر"].dropna().unique())

# === DASHBOARD VIEWS ===

if analysis_type == "نظرة عامة":
    st.header(f"📋 نظرة عامة: {selected_course}")
    
    # Key Metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("عدد الطلاب", f"{total_students}")
    with col2:
        st.metric("نسبة النجاح", f"{success_rate:.1f}%")
    with col3:
        st.metric("متوسط النقاط", f"{avg_points:.2f}")
    with col4:
        st.metric("متوسط الحضور", f"{avg_attendance:.1f}%")
    with col5:
        st.metric("عدد الشعب", f"{total_sections}")
    
    st.markdown("---")
    
    # Two column layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Grade Distribution
        st.subheader("📊 توزيع التقديرات")
        grade_dist = course_data["التقدير"].value_counts()
        
        fig_grades = px.bar(grade_dist, x=grade_dist.index, y=grade_dist.values,
                           color=grade_dist.index, color_discrete_map=grades_colors,
                           labels={'x': 'التقدير', 'y': 'عدد الطلاب'})
        fig_grades.update_layout(height=350, showlegend=False, xaxis_title='التقدير', yaxis_title='عدد الطلاب')
        st.plotly_chart(fig_grades, use_container_width=True)
    
    with col2:
        # Status Distribution
        st.subheader("📈 توزيع الحالات")
        status_dist = course_data["حالة المقرر"].value_counts()
        
        fig_status = px.pie(values=status_dist.values, names=status_dist.index,
                           color=status_dist.index, color_discrete_map=status_colors)
        fig_status.update_traces(textposition='inside', textinfo='percent+label')
        fig_status.update_layout(height=350)
        st.plotly_chart(fig_status, use_container_width=True)
    
    # Attendance Distribution
    st.subheader("📅 توزيع نسب الغياب")
    fig_attendance = px.histogram(course_data, x="نسبة الغياب", nbins=20,
                                 color_discrete_sequence=["#636EFA"],
                                 labels={'نسبة الغياب': 'نسبة الغياب (%)', 'count': 'عدد الطلاب'})
    fig_attendance.add_vline(x=course_data["نسبة الغياب"].mean(), line_dash="dash", 
                            line_color="red", annotation_text=f"المتوسط: {course_data['نسبة الغياب'].mean():.1f}%")
    fig_attendance.update_layout(height=300)
    st.plotly_chart(fig_attendance, use_container_width=True)

elif analysis_type == "تحليل الأداء":
    st.header("📊 تحليل أداء المقرر")
    
    # Performance by Major
    st.subheader("الأداء حسب التخصص")
    
    major_performance = course_data.groupby("التخصص").agg({
        "رقم الطالب": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean",
        "حالة المقرر": lambda x: (x == "مجتاز").sum() / len(x) * 100
    }).reset_index()
    
    major_performance.columns = ["التخصص", "عدد الطلاب", "متوسط النقاط", "متوسط الغياب", "نسبة النجاح"]
    major_performance = major_performance.sort_values("متوسط النقاط", ascending=False)
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_major_points = px.bar(major_performance, x="التخصص", y="متوسط النقاط",
                                 color="متوسط النقاط", color_continuous_scale="Blues",
                                 text="متوسط النقاط")
        fig_major_points.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        fig_major_points.update_layout(height=400)
        st.plotly_chart(fig_major_points, use_container_width=True)
    
    with col2:
        fig_major_success = px.bar(major_performance, x="التخصص", y="نسبة النجاح",
                                   color="نسبة النجاح", color_continuous_scale="Greens",
                                   text="نسبة النجاح")
        fig_major_success.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_major_success.update_layout(height=400)
        st.plotly_chart(fig_major_success, use_container_width=True)
    
    # Detailed Statistics Table
    st.markdown("---")
    st.subheader("📋 إحصائيات تفصيلية حسب التخصص")
    st.dataframe(major_performance.round(2), hide_index=True, use_container_width=True)
    
    # Performance by Level
    st.markdown("---")
    st.subheader("الأداء حسب المستوى")
    
    level_performance = course_data.groupby("المستوى").agg({
        "رقم الطالب": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean"
    }).reset_index()
    
    level_performance.columns = ["المستوى", "عدد الطلاب", "متوسط النقاط", "متوسط الغياب"]
    level_performance = level_performance.sort_values("المستوى", key=lambda x: x.map(level_order))
    
    fig_level = px.line(level_performance, x="المستوى", y="متوسط النقاط",
                       markers=True, text="متوسط النقاط")
    fig_level.update_traces(texttemplate='%{text:.2f}', textposition='top center',
                           line=dict(width=3, color='#636EFA'), marker=dict(size=10))
    fig_level.update_layout(height=350)
    st.plotly_chart(fig_level, use_container_width=True)

elif analysis_type == "تحليل الشعب":
    st.header("👥 تحليل الشعب")
    
    # Section Performance Comparison
    section_stats = course_data.groupby("الشعبة").agg({
        "رقم الطالب": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean",
        "حالة المقرر": lambda x: (x == "مجتاز").sum() / len(x) * 100,
        "المحاضر": lambda x: x.mode()[0] if len(x.mode()) > 0 else "غير محدد"
    }).reset_index()
    
    section_stats.columns = ["الشعبة", "عدد الطلاب", "متوسط النقاط", "متوسط الغياب", "نسبة النجاح", "المحاضر"]
    section_stats = section_stats.sort_values("الشعبة")
    
    # Multi-chart comparison
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("عدد الطلاب في كل شعبة", "متوسط النقاط", 
                       "متوسط الغياب", "نسبة النجاح"),
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    # Students per section
    fig.add_trace(go.Bar(x=section_stats["الشعبة"], y=section_stats["عدد الطلاب"],
                        marker_color='#636EFA', name="عدد الطلاب"), row=1, col=1)
    
    # Average points
    fig.add_trace(go.Bar(x=section_stats["الشعبة"], y=section_stats["متوسط النقاط"],
                        marker_color='#00CC96', name="متوسط النقاط"), row=1, col=2)
    
    # Average absence
    fig.add_trace(go.Bar(x=section_stats["الشعبة"], y=section_stats["متوسط الغياب"],
                        marker_color='#FFA15A', name="متوسط الغياب"), row=2, col=1)
    
    # Success rate
    fig.add_trace(go.Bar(x=section_stats["الشعبة"], y=section_stats["نسبة النجاح"],
                        marker_color='#AB63FA', name="نسبة النجاح"), row=2, col=2)
    
    fig.update_layout(height=700, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed section table
    st.markdown("---")
    st.subheader("📋 جدول الشعب التفصيلي")
    st.dataframe(section_stats.round(2), hide_index=True, use_container_width=True)
    
    # Best and worst performing sections
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏆 أفضل شعبة")
        best_section = section_stats.nlargest(1, "متوسط النقاط")
        if len(best_section) > 0:
            st.info(f"**الشعبة:** {best_section.iloc[0]['الشعبة']}")
            st.success(f"**متوسط النقاط:** {best_section.iloc[0]['متوسط النقاط']:.2f}")
            st.info(f"**المحاضر:** {best_section.iloc[0]['المحاضر']}")
    
    with col2:
        st.subheader("⚠️ شعبة تحتاج تحسين")
        worst_section = section_stats.nsmallest(1, "متوسط النقاط")
        if len(worst_section) > 0:
            st.info(f"**الشعبة:** {worst_section.iloc[0]['الشعبة']}")
            st.warning(f"**متوسط النقاط:** {worst_section.iloc[0]['متوسط النقاط']:.2f}")
            st.info(f"**المحاضر:** {worst_section.iloc[0]['المحاضر']}")

elif analysis_type == "تحليل المحاضرين":
    st.header("👨‍🏫 تحليل أداء المحاضرين")
    
    # Instructor Performance
    instructor_stats = course_data.groupby("المحاضر").agg({
        "رقم الطالب": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean",
        "حالة المقرر": lambda x: (x == "مجتاز").sum() / len(x) * 100,
        "الشعبة": "nunique"
    }).reset_index()
    
    instructor_stats.columns = ["المحاضر", "عدد الطلاب", "متوسط النقاط", "متوسط الغياب", "نسبة النجاح", "عدد الشعب"]
    instructor_stats = instructor_stats.sort_values("متوسط النقاط", ascending=False)
    
    # Key Metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("عدد المحاضرين", len(instructor_stats))
    with col2:
        best_instructor = instructor_stats.iloc[0] if len(instructor_stats) > 0 else None
        if best_instructor is not None:
            st.metric("أعلى متوسط نقاط", f"{best_instructor['متوسط النقاط']:.2f}",
                     delta=f"{best_instructor['المحاضر']}")
    with col3:
        avg_success = instructor_stats["نسبة النجاح"].mean()
        st.metric("متوسط نسبة النجاح", f"{avg_success:.1f}%")
    
    st.markdown("---")
    
    # Instructor Comparison
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("مقارنة متوسط النقاط")
        fig_inst_points = px.bar(instructor_stats, x="المحاضر", y="متوسط النقاط",
                                color="متوسط النقاط", color_continuous_scale="Viridis",
                                text="متوسط النقاط", hover_data=["عدد الطلاب", "عدد الشعب"])
        fig_inst_points.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        fig_inst_points.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig_inst_points, use_container_width=True)
    
    with col2:
        st.subheader("مقارنة نسبة النجاح")
        fig_inst_success = px.bar(instructor_stats, x="المحاضر", y="نسبة النجاح",
                                 color="نسبة النجاح", color_continuous_scale="RdYlGn",
                                 text="نسبة النجاح", hover_data=["عدد الطلاب", "عدد الشعب"])
        fig_inst_success.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig_inst_success.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig_inst_success, use_container_width=True)
    
    # Grade distribution by instructor
    st.markdown("---")
    st.subheader("توزيع التقديرات حسب المحاضر")
    
    grade_by_instructor = course_data.groupby(["المحاضر", "التقدير"]).size().reset_index(name="عدد الطلاب")
    
    fig_grade_inst = px.bar(grade_by_instructor, x="المحاضر", y="عدد الطلاب",
                           color="التقدير", color_discrete_map=grades_colors,
                           category_orders={"التقدير": grade_order})
    fig_grade_inst.update_layout(height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig_grade_inst, use_container_width=True)
    
    # Detailed instructor table
    st.markdown("---")
    st.subheader("📋 جدول المحاضرين التفصيلي")
    st.dataframe(instructor_stats.round(2), hide_index=True, use_container_width=True)

elif analysis_type == "توزيع التخصصات":
    st.header("🎓 توزيع الطلاب حسب التخصصات")
    
    # Major distribution
    major_dist = course_data["التخصص"].value_counts().reset_index()
    major_dist.columns = ["التخصص", "عدد الطلاب"]
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig_major_bar = px.bar(major_dist, x="التخصص", y="عدد الطلاب",
                              color="عدد الطلاب", color_continuous_scale="Blues",
                              text="عدد الطلاب")
        fig_major_bar.update_traces(textposition='outside')
        fig_major_bar.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig_major_bar, use_container_width=True)
    
    with col2:
        fig_major_pie = px.pie(major_dist, values="عدد الطلاب", names="التخصص")
        fig_major_pie.update_traces(textposition='inside', textinfo='percent+label')
        fig_major_pie.update_layout(height=400)
        st.plotly_chart(fig_major_pie, use_container_width=True)
    
    # Grade distribution by major
    st.markdown("---")
    st.subheader("توزيع التقديرات حسب التخصص")
    
    grade_by_major = course_data.groupby(["التخصص", "التقدير"]).size().reset_index(name="عدد الطلاب")
    
    fig_grade_major = px.bar(grade_by_major, x="التخصص", y="عدد الطلاب",
                            color="التقدير", color_discrete_map=grades_colors,
                            category_orders={"التقدير": grade_order},
                            barmode="group")
    fig_grade_major.update_layout(height=450, xaxis_tickangle=-45)
    st.plotly_chart(fig_grade_major, use_container_width=True)

elif analysis_type == "مقارنة الفصول":
    st.header("📆 مقارنة الأداء عبر الفصول الدراسية")
    
    # Get all terms data for the course
    all_terms_data = df[df["اسم المقرر"] == selected_course].drop_duplicates(
        subset=["رقم الطالب", "الفصل الدراسي", "رمز المقرر"]
    )
    all_terms_data["حالة المقرر"] = all_terms_data["التقدير كتابة"].apply(course_status)
    
    # Term comparison
    term_stats = all_terms_data.groupby("الفصل الدراسي").agg({
        "رقم الطالب": "count",
        "النقاط": "mean",
        "نسبة الغياب": "mean",
        "حالة المقرر": lambda x: (x == "مجتاز").sum() / len(x) * 100
    }).reset_index()
    
    term_stats.columns = ["الفصل الدراسي", "عدد الطلاب", "متوسط النقاط", "متوسط الغياب", "نسبة النجاح"]
    term_stats = term_stats.sort_values("الفصل الدراسي")
    
    # Multi-chart comparison
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("عدد الطلاب المسجلين", "متوسط النقاط", 
                       "متوسط الغياب", "نسبة النجاح"),
        specs=[[{"type": "scatter"}, {"type": "scatter"}],
               [{"type": "scatter"}, {"type": "scatter"}]]
    )
    
    # Students count
    fig.add_trace(go.Scatter(x=term_stats["الفصل الدراسي"], y=term_stats["عدد الطلاب"],
                            mode='lines+markers', marker_color='#636EFA', 
                            name="عدد الطلاب", line=dict(width=3)), row=1, col=1)
    
    # Average points
    fig.add_trace(go.Scatter(x=term_stats["الفصل الدراسي"], y=term_stats["متوسط النقاط"],
                            mode='lines+markers', marker_color='#00CC96', 
                            name="متوسط النقاط", line=dict(width=3)), row=1, col=2)
    
    # Average absence
    fig.add_trace(go.Scatter(x=term_stats["الفصل الدراسي"], y=term_stats["متوسط الغياب"],
                            mode='lines+markers', marker_color='#FFA15A', 
                            name="متوسط الغياب", line=dict(width=3)), row=2, col=1)
    
    # Success rate
    fig.add_trace(go.Scatter(x=term_stats["الفصل الدراسي"], y=term_stats["نسبة النجاح"],
                            mode='lines+markers', marker_color='#AB63FA', 
                            name="نسبة النجاح", line=dict(width=3)), row=2, col=2)
    
    fig.update_layout(height=700, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    
    # Statistics summary
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        trend = "📈" if term_stats["متوسط النقاط"].iloc[-1] > term_stats["متوسط النقاط"].iloc[0] else "📉"
        st.metric("اتجاه النقاط", trend)
    with col2:
        best_term = term_stats.loc[term_stats["متوسط النقاط"].idxmax(), "الفصل الدراسي"]
        st.info(f"**أفضل فصل:** {best_term}")
    with col3:
        avg_success = term_stats["نسبة النجاح"].mean()
        st.metric("متوسط النجاح", f"{avg_success:.1f}%")
    with col4:
        total_enrolled = term_stats["عدد الطلاب"].sum()
        st.metric("إجمالي المسجلين", f"{total_enrolled}")
    
    # Detailed table
    st.markdown("---")
    st.subheader("📋 جدول المقارنة التفصيلي")
    st.dataframe(term_stats.round(2), hide_index=True, use_container_width=True)

else:  # تفاصيل الطلاب
    st.header("📋 تفاصيل الطلاب")
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status_filter = st.multiselect(
            "تصفية حسب الحالة:",
            options=course_data["حالة المقرر"].unique(),
            default=course_data["حالة المقرر"].unique()
        )
    
    with col2:
        major_filter = st.multiselect(
            "تصفية حسب التخصص:",
            options=sorted(course_data["التخصص"].unique()),
            default=sorted(course_data["التخصص"].unique())
        )
    
    with col3:
        sort_by = st.selectbox(
            "ترتيب حسب:",
            ["النقاط", "نسبة الغياب", "التقدير"]
        )
    
    # Apply filters
    filtered_data = course_data[
        (course_data["حالة المقرر"].isin(status_filter)) &
        (course_data["التخصص"].isin(major_filter))
    ].sort_values(sort_by, ascending=(sort_by != "النقاط"))
    
    # Display metrics for filtered data
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("عدد الطلاب المعروضين", len(filtered_data))
    with col2:
        st.metric("متوسط النقاط", f"{filtered_data['النقاط'].mean():.2f}")
    with col3:
        passed = len(filtered_data[filtered_data["حالة المقرر"] == "مجتاز"])
        pass_rate = (passed / len(filtered_data) * 100) if len(filtered_data) > 0 else 0
        st.metric("نسبة النجاح", f"{pass_rate:.1f}%")
    with col4:
        st.metric("متوسط الحضور", f"{(100 - filtered_data['نسبة الغياب'].mean()):.1f}%")
    
    # Display table
    st.markdown("---")
    display_columns = [
        "اسم الطالب", "رقم الطالب", "التخصص", "المستوى", "الشعبة",
        "النقاط", "التقدير", "نسبة الغياب", "حالة المقرر", "المحاضر"
    ]
    
    st.dataframe(
        filtered_data[display_columns].round(2),
        hide_index=True,
        use_container_width=True,
        height=500
    )
    
    # Download option
    st.download_button(
        label="📥 تحميل البيانات كملف CSV",
        data=filtered_data.to_csv(index=False).encode('utf-8-sig'),
        file_name=f"{selected_course}_{selected_term}_students.csv",
        mime="text/csv"
    )

# Footer with course info
st.markdown("---")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.info(f"**المقرر:** {selected_course}")
with col2:
    st.info(f"**الفصل:** {selected_term}")
with col3:
    st.info(f"**عدد الطلاب:** {total_students}")
with col4:
    color = "🟢" if success_rate >= 70 else "🟡" if success_rate >= 50 else "🔴"
    st.success(f"**نسبة النجاح:** {color} {success_rate:.1f}%")
with col5:
    st.info(f"**عدد الشعب:** {total_sections}")