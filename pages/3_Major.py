import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

st.set_page_config(page_title="Major Analytics Dashboard", layout="wide", initial_sidebar_state="expanded")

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
def get_performance_category(gpa, excellent=4.5, very_good=3.75, good=2.75, acceptable=2.0):
    """Categorize GPA into performance levels with customizable thresholds"""
    if gpa >= excellent:
        return "ممتاز"
    elif gpa >= very_good:
        return "جيد جداً"
    elif gpa >= good:
        return "جيد"
    elif gpa >= acceptable:
        return "مقبول"
    else:
        return "ضعيف"

def get_level_number(level):
    """Convert Arabic level name to number"""
    level_map = {
        "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
        "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
        "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
    }
    return level_map.get(str(level).strip(), 0)

# Level order for sorting
level_order = {
    "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
    "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
    "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
}

# Main Dashboard
st.title("🎓 لوحة تحليل التخصصات")
st.markdown("---")

# Sidebar for filters
with st.sidebar:
    st.header("🔍 خيارات التصفية")
    
    # Major selection
    majors = sorted(df["التخصص"].dropna().unique())
    selected_major = st.selectbox("اختر التخصص:", majors, key="major_select")
    
    # Semester selection - filtered by selected major
    major_semesters = sorted(df[df["التخصص"] == selected_major]["الفصل الدراسي"].unique().tolist())
    major_semesters.insert(0, "جميع الفصول")
    selected_semester = st.selectbox("اختر الفصل الدراسي:", major_semesters, key="semester_select")
    
    # Analysis type
    st.markdown("---")
    st.header("📊 نوع التحليل")
    analysis_type = st.radio(
        "اختر نوع العرض:",
        ["نظرة عامة", "تحليل الأداء", "توزيع الطلاب", "تحليل المستويات", "مقارنة الفصول", "مقارنة التخصصات", "تفاصيل الطلاب"]
    )
    
    # Performance category settings
    st.markdown("---")
    st.header("⚙️ إعدادات فئات الأداء")
    with st.expander("تخصيص نطاقات التقديرات"):
        st.write("**حدد الحد الأدنى لكل فئة:**")
        
        excellent_min = st.number_input("ممتاز (من)", min_value=0.0, max_value=5.0, value=4.5, step=0.05, key="excellent")
        very_good_min = st.number_input("جيد جداً (من)", min_value=0.0, max_value=5.0, value=3.75, step=0.05, key="very_good")
        good_min = st.number_input("جيد (من)", min_value=0.0, max_value=5.0, value=2.75, step=0.05, key="good")
        acceptable_min = st.number_input("مقبول (من)", min_value=0.0, max_value=5.0, value=2.0, step=0.05, key="acceptable")
        
        st.info("💡 القيم الأقل من 'مقبول' تُصنف كـ 'ضعيف'")

# Filter data for selected major
major_data = df[df["التخصص"] == selected_major].copy()

# Filter by semester if specific semester is selected
if selected_semester != "جميع الفصول":
    major_data = major_data[major_data["الفصل الدراسي"] == selected_semester]

# Get unique students data
students_data = major_data.drop_duplicates(subset=["اسم الطالب", "الفصل الدراسي"])

# Get current (latest) data for each student
if selected_semester == "جميع الفصول":
    latest_student_data = major_data.sort_values("الفصل الدراسي").groupby("اسم الطالب").tail(1)
else:
    # If specific semester selected, use data from that semester
    latest_student_data = major_data.drop_duplicates(subset=["اسم الطالب"])

# Add performance categories
latest_student_data["فئة الأداء"] = latest_student_data["المعدل التراكمي"].apply(
    lambda x: get_performance_category(x, excellent_min, very_good_min, good_min, acceptable_min)
)
latest_student_data["level_number"] = latest_student_data["المستوى"].apply(get_level_number)

# Calculate key metrics at the top level (before analysis views)
total_students = len(latest_student_data["اسم الطالب"].unique())

# For metrics, use latest semester data when "جميع الفصول" is selected
if selected_semester == "جميع الفصول":
    # Get the latest semester in the data
    latest_semester = latest_student_data["الفصل الدراسي"].max()
    metrics_data = latest_student_data[latest_student_data["الفصل الدراسي"] == latest_semester]
    avg_cumulative_gpa = metrics_data["المعدل التراكمي"].mean()
    avg_semester_gpa = metrics_data["المعدل الفصلي"].mean()
else:
    avg_cumulative_gpa = latest_student_data["المعدل التراكمي"].mean()
    avg_semester_gpa = latest_student_data["المعدل الفصلي"].mean()

excellent_students = len(latest_student_data[latest_student_data["فئة الأداء"] == "ممتاز"])

# Performance category colors
performance_colors = {
    "ممتاز": "#00CC96",
    "جيد جداً": "#636EFA",
    "جيد": "#FFA15A",
    "مقبول": "#FF6692",
    "ضعيف": "#EF553B"
}

# === DASHBOARD VIEWS ===

if analysis_type == "نظرة عامة":
    st.header(f"📋 نظرة عامة: {selected_major}")
    
    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("إجمالي الطلاب", f"{total_students}")
    with col2:
        st.metric("متوسط المعدل التراكمي", f"{avg_cumulative_gpa:.2f}")
    with col3:
        st.metric("متوسط المعدل الفصلي", f"{avg_semester_gpa:.2f}")
    with col4:
        st.metric("الطلاب الممتازون", f"{excellent_students}")
    
    st.markdown("---")
    
    # Two column layout
    col1, col2 = st.columns(2)
    
    with col1:
        # Performance Distribution
        st.subheader("📊 توزيع فئات الأداء")
        performance_dist = latest_student_data["فئة الأداء"].value_counts()
        
        fig_perf = px.pie(values=performance_dist.values, names=performance_dist.index,
                         color=performance_dist.index, color_discrete_map=performance_colors)
        fig_perf.update_traces(textposition='inside', textinfo='percent+label')
        fig_perf.update_layout(height=350)
        st.plotly_chart(fig_perf, use_container_width=True)
    
    with col2:
        # Students by Level
        st.subheader("📚 توزيع الطلاب حسب المستوى")
        level_dist = latest_student_data["المستوى"].value_counts().sort_index(
            key=lambda x: x.map(level_order)
        )
        
        fig_level = px.bar(x=level_dist.index, y=level_dist.values,
                          color=level_dist.values, color_continuous_scale="Blues",
                          labels={'x': 'المستوى', 'y': 'عدد الطلاب'})
        fig_level.update_layout(height=350, showlegend=False)
        st.plotly_chart(fig_level, use_container_width=True)
    
    # GPA Distribution
    st.subheader("📈 توزيع المعدل التراكمي")
    fig_gpa_dist = px.histogram(latest_student_data, x="المعدل التراكمي", nbins=20,
                                color_discrete_sequence=["#636EFA"],
                                labels={'المعدل التراكمي': 'المعدل التراكمي', 'count': 'عدد الطلاب'})
    fig_gpa_dist.add_vline(x=avg_cumulative_gpa, line_dash="dash", line_color="red",
                          annotation_text=f"المتوسط: {avg_cumulative_gpa:.2f}")
    fig_gpa_dist.update_layout(height=300)
    st.plotly_chart(fig_gpa_dist, use_container_width=True)

elif analysis_type == "تحليل الأداء":
    st.header("📊 تحليل أداء التخصص")
    
    # Performance by Level
    st.subheader("الأداء عبر المستويات")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Cumulative GPA by Level
        st.write("**المعدل التراكمي حسب المستوى**")
        fig_cum = px.box(latest_student_data, x="المستوى", y="المعدل التراكمي",
                        color="المستوى", color_discrete_sequence=px.colors.qualitative.Bold,
                        category_orders={"المستوى": sorted(level_order.keys(), key=level_order.get)})
        fig_cum.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig_cum, use_container_width=True)
    
    with col2:
        # Semester GPA by Level
        st.write("**المعدل الفصلي حسب المستوى**")
        fig_sem = px.box(latest_student_data, x="المستوى", y="المعدل الفصلي",
                        color="المستوى", color_discrete_sequence=px.colors.qualitative.Vivid,
                        category_orders={"المستوى": sorted(level_order.keys(), key=level_order.get)})
        fig_sem.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig_sem, use_container_width=True)
    
    # Statistical Summary by Level
    st.markdown("---")
    st.subheader("📋 الإحصائيات التفصيلية حسب المستوى")
    
    level_stats = latest_student_data.groupby("المستوى").agg({
        "اسم الطالب": "count",
        "المعدل التراكمي": ["mean", "min", "max", "std"],
        "المعدل الفصلي": ["mean", "min", "max"]
    }).round(2)
    
    level_stats.columns = ["عدد الطلاب", "متوسط المعدل التراكمي", "أقل معدل تراكمي", 
                          "أعلى معدل تراكمي", "الانحراف المعياري",
                          "متوسط المعدل الفصلي", "أقل معدل فصلي", "أعلى معدل فصلي"]
    
    # Sort by level order
    level_stats = level_stats.reindex(
        sorted(level_stats.index, key=lambda x: level_order.get(x, 999))
    )
    
    st.dataframe(level_stats, use_container_width=True)
    
    # Top and Bottom Performers
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏆 أفضل 10 طلاب")
        top_students = latest_student_data.nlargest(10, "المعدل التراكمي")[
            ["اسم الطالب", "المستوى", "المعدل التراكمي", "المعدل الفصلي"]
        ]
        st.dataframe(top_students, hide_index=True, use_container_width=True)
    
    with col2:
        st.subheader("⚠️ الطلاب المحتاجون للدعم")
        bottom_students = latest_student_data.nsmallest(10, "المعدل التراكمي")[
            ["اسم الطالب", "المستوى", "المعدل التراكمي", "الإنذارات"]
        ]
        st.dataframe(bottom_students, hide_index=True, use_container_width=True)

elif analysis_type == "توزيع الطلاب":
    st.header("👥 توزيع وتصنيف الطلاب")
    
    # Performance Categories Distribution
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("توزيع الطلاب حسب فئة الأداء والمستوى")
        
        perf_level = latest_student_data.groupby(["المستوى", "فئة الأداء"]).size().reset_index(name="عدد الطلاب")
        
        fig_stacked = px.bar(perf_level, x="المستوى", y="عدد الطلاب", color="فئة الأداء",
                           color_discrete_map=performance_colors,
                           category_orders={
                               "المستوى": sorted(level_order.keys(), key=level_order.get),
                               "فئة الأداء": ["ممتاز", "جيد جداً", "جيد", "مقبول", "ضعيف"]
                           })
        fig_stacked.update_layout(height=450)
        st.plotly_chart(fig_stacked, use_container_width=True)
    
    with col2:
        st.subheader("إحصائيات الفئات")
        perf_summary = latest_student_data["فئة الأداء"].value_counts().sort_index(
            key=lambda x: x.map({"ممتاز": 1, "جيد جداً": 2, "جيد": 3, "مقبول": 4, "ضعيف": 5})
        )
        
        for category, count in perf_summary.items():
            percentage = (count / total_students) * 100
            st.metric(category, f"{count} طالب", f"{percentage:.1f}%")
    
    # Students with Warnings
    st.markdown("---")
    st.subheader("⚠️ الطلاب الحاصلون على إنذارات")
    
    warned_students = latest_student_data[
        (latest_student_data["الإنذارات"].notna()) & 
        (latest_student_data["الإنذارات"] > 0)
    ].sort_values("الإنذارات", ascending=False)
    
    if len(warned_students) > 0:
        col1, col2 = st.columns([3, 1])
        with col1:
            fig_warnings = px.bar(warned_students, x="اسم الطالب", y="الإنذارات",
                                color="الإنذارات", color_continuous_scale="Reds",
                                hover_data=["المستوى", "المعدل التراكمي"])
            fig_warnings.update_layout(height=300)
            st.plotly_chart(fig_warnings, use_container_width=True)
        
        with col2:
            st.metric("إجمالي الطلاب المنذرين", len(warned_students))
            st.metric("إجمالي الإنذارات", int(warned_students["الإنذارات"].sum()))
    else:
        st.success("✅ لا يوجد طلاب حاصلون على إنذارات")

elif analysis_type == "تحليل المستويات":
    st.header("📚 تحليل تفصيلي للمستويات")
    
    # Select specific level for detailed analysis
    available_levels = sorted(latest_student_data["المستوى"].unique(), 
                             key=lambda x: level_order.get(x, 999))
    selected_level = st.selectbox("اختر المستوى للتحليل التفصيلي:", available_levels)
    
    level_students = latest_student_data[latest_student_data["المستوى"] == selected_level]
    
    # Level Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("عدد الطلاب", len(level_students))
    with col2:
        st.metric("متوسط المعدل التراكمي", f"{level_students['المعدل التراكمي'].mean():.2f}")
    with col3:
        st.metric("متوسط المعدل الفصلي", f"{level_students['المعدل الفصلي'].mean():.2f}")
    with col4:
        warned = len(level_students[level_students["الإنذارات"] > 0]) if "الإنذارات" in level_students.columns else 0
        st.metric("الطلاب المنذرون", warned)
    
    st.markdown("---")
    
    # Scatter plot: Cumulative vs Semester GPA
    st.subheader(f"العلاقة بين المعدل التراكمي والفصلي - {selected_level}")
    
    fig_scatter = px.scatter(level_students, x="المعدل الفصلي", y="المعدل التراكمي",
                            color="فئة الأداء", color_discrete_map=performance_colors,
                            hover_data=["اسم الطالب"],
                            trendline="ols", size_max=15)
    
    # Add diagonal reference line
    fig_scatter.add_trace(go.Scatter(x=[0, 5], y=[0, 5], mode='lines',
                                    line=dict(dash='dash', color='gray'),
                                    name='مرجع (متساوي)',
                                    showlegend=True))
    
    fig_scatter.update_layout(height=450)
    st.plotly_chart(fig_scatter, use_container_width=True)
    
    st.info("💡 النقاط فوق الخط المنقط تمثل طلاباً معدلهم الفصلي أعلى من التراكمي (تحسن في الأداء)")
    
    # Level students table
    st.markdown("---")
    st.subheader(f"قائمة طلاب {selected_level}")
    
    display_cols = ["اسم الطالب", "المعدل التراكمي", "المعدل الفصلي", "فئة الأداء", "الإنذارات"]
    st.dataframe(level_students[display_cols].sort_values("المعدل التراكمي", ascending=False),
                hide_index=True, use_container_width=True, height=400)

elif analysis_type == "مقارنة الفصول":
    st.header("📆 تحليل الأداء عبر الفصول الدراسية")
    
    # Aggregate data by term
    term_analysis = students_data.groupby("الفصل الدراسي").agg({
        "اسم الطالب": "count",
        "المعدل التراكمي": "mean",
        "المعدل الفصلي": "mean"
    }).reset_index()
    
    term_analysis.columns = ["الفصل الدراسي", "عدد الطلاب", "متوسط المعدل التراكمي", "متوسط المعدل الفصلي"]
    term_analysis = term_analysis.sort_values("الفصل الدراسي")
    
    # Create multi-chart comparison
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=("عدد الطلاب المسجلين", "متوسط المعدل التراكمي", 
                       "متوسط المعدل الفصلي", "مقارنة المعدلات"),
        specs=[[{"type": "bar"}, {"type": "scatter"}],
               [{"type": "bar"}, {"type": "scatter"}]]
    )
    
    # Students count
    fig.add_trace(go.Bar(x=term_analysis["الفصل الدراسي"], y=term_analysis["عدد الطلاب"],
                        marker_color='#636EFA', name="عدد الطلاب"), row=1, col=1)
    
    # Cumulative GPA trend
    fig.add_trace(go.Scatter(x=term_analysis["الفصل الدراسي"], y=term_analysis["متوسط المعدل التراكمي"],
                            mode='lines+markers', marker_color='#00CC96', 
                            name="المعدل التراكمي", line=dict(width=3)), row=1, col=2)
    
    # Semester GPA
    fig.add_trace(go.Bar(x=term_analysis["الفصل الدراسي"], y=term_analysis["متوسط المعدل الفصلي"],
                        marker_color='#FFA15A', name="المعدل الفصلي"), row=2, col=1)
    
    # Both GPAs comparison
    fig.add_trace(go.Scatter(x=term_analysis["الفصل الدراسي"], y=term_analysis["متوسط المعدل التراكمي"],
                            mode='lines+markers', name="تراكمي", line=dict(color='#00CC96', width=2)), row=2, col=2)
    fig.add_trace(go.Scatter(x=term_analysis["الفصل الدراسي"], y=term_analysis["متوسط المعدل الفصلي"],
                            mode='lines+markers', name="فصلي", line=dict(color='#FFA15A', width=2)), row=2, col=2)
    
    fig.update_layout(height=700, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed table
    st.markdown("---")
    st.subheader("📋 جدول المقارنة التفصيلي")
    st.dataframe(term_analysis.round(2), hide_index=True, use_container_width=True)

elif analysis_type == "مقارنة التخصصات":
    st.header("🎓 مقارنة بين التخصصات")
    
    # Select second major for comparison
    st.subheader("اختر التخصص الثاني للمقارنة")
    
    other_majors = sorted([m for m in majors if m != selected_major])
    selected_major2 = st.selectbox("اختر التخصص الثاني:", other_majors, key="major2_select")
    
    # Get data for both majors
    major1_data = df[df["التخصص"] == selected_major].copy()
    major2_data = df[df["التخصص"] == selected_major2].copy()
    
    # Filter by semester if specific semester is selected
    if selected_semester != "جميع الفصول":
        major1_data = major1_data[major1_data["الفصل الدراسي"] == selected_semester]
        major2_data = major2_data[major2_data["الفصل الدراسي"] == selected_semester]
    
    # Get latest student data for both majors
    if selected_semester == "جميع الفصول":
        major1_latest = major1_data.sort_values("الفصل الدراسي").groupby("اسم الطالب").tail(1)
        major2_latest = major2_data.sort_values("الفصل الدراسي").groupby("اسم الطالب").tail(1)
    else:
        major1_latest = major1_data.drop_duplicates(subset=["اسم الطالب"])
        major2_latest = major2_data.drop_duplicates(subset=["اسم الطالب"])
    
    # Add performance categories for both
    major1_latest["فئة الأداء"] = major1_latest["المعدل التراكمي"].apply(
        lambda x: get_performance_category(x, excellent_min, very_good_min, good_min, acceptable_min)
    )
    major2_latest["فئة الأداء"] = major2_latest["المعدل التراكمي"].apply(
        lambda x: get_performance_category(x, excellent_min, very_good_min, good_min, acceptable_min)
    )
    
    # Calculate metrics for both majors
    total_students1 = len(major1_latest["اسم الطالب"].unique())
    total_students2 = len(major2_latest["اسم الطالب"].unique())
    
    avg_cumulative_gpa1 = major1_latest["المعدل التراكمي"].mean()
    avg_cumulative_gpa2 = major2_latest["المعدل التراكمي"].mean()
    
    avg_semester_gpa1 = major1_latest["المعدل الفصلي"].mean()
    avg_semester_gpa2 = major2_latest["المعدل الفصلي"].mean()
    
    excellent_students1 = len(major1_latest[major1_latest["فئة الأداء"] == "ممتاز"])
    excellent_students2 = len(major2_latest[major2_latest["فئة الأداء"] == "ممتاز"])
    
    st.markdown("---")
    
    # Comparison metrics
    st.subheader("📊 مقارنة المؤشرات الرئيسية")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "عدد الطلاب",
            f"{selected_major}: {total_students1}",
            delta=f"{total_students1 - total_students2}"
        )
        st.metric(
            "",
            f"{selected_major2}: {total_students2}"
        )
    
    with col2:
        st.metric(
            "المعدل التراكمي",
            f"{selected_major}: {avg_cumulative_gpa1:.2f}",
            delta=f"{avg_cumulative_gpa1 - avg_cumulative_gpa2:.2f}"
        )
        st.metric(
            "",
            f"{selected_major2}: {avg_cumulative_gpa2:.2f}"
        )
    
    with col3:
        st.metric(
            "المعدل الفصلي",
            f"{selected_major}: {avg_semester_gpa1:.2f}",
            delta=f"{avg_semester_gpa1 - avg_semester_gpa2:.2f}"
        )
        st.metric(
            "",
            f"{selected_major2}: {avg_semester_gpa2:.2f}"
        )
    
    with col4:
        st.metric(
            "الطلاب الممتازون",
            f"{selected_major}: {excellent_students1}",
            delta=f"{excellent_students1 - excellent_students2}"
        )
        st.metric(
            "",
            f"{selected_major2}: {excellent_students2}"
        )
    
    # Performance distribution comparison
    st.markdown("---")
    st.subheader("📊 مقارنة توزيع فئات الأداء")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**{selected_major}**")
        perf_dist1 = major1_latest["فئة الأداء"].value_counts()
        fig_perf1 = px.pie(values=perf_dist1.values, names=perf_dist1.index,
                          color=perf_dist1.index, color_discrete_map=performance_colors)
        fig_perf1.update_traces(textposition='inside', textinfo='percent+label')
        fig_perf1.update_layout(height=350)
        st.plotly_chart(fig_perf1, use_container_width=True)
    
    with col2:
        st.write(f"**{selected_major2}**")
        perf_dist2 = major2_latest["فئة الأداء"].value_counts()
        fig_perf2 = px.pie(values=perf_dist2.values, names=perf_dist2.index,
                          color=perf_dist2.index, color_discrete_map=performance_colors)
        fig_perf2.update_traces(textposition='inside', textinfo='percent+label')
        fig_perf2.update_layout(height=350)
        st.plotly_chart(fig_perf2, use_container_width=True)
    
    # GPA distribution comparison
    st.markdown("---")
    st.subheader("📈 مقارنة توزيع المعدل التراكمي")
    
    # Combine data for comparison
    major1_latest["التخصص_label"] = selected_major
    major2_latest["التخصص_label"] = selected_major2
    combined_data = pd.concat([major1_latest, major2_latest])
    
    fig_gpa_compare = px.histogram(combined_data, x="المعدل التراكمي", color="التخصص_label",
                                   nbins=20, barmode="overlay", opacity=0.7,
                                   labels={'التخصص_label': 'التخصص', 'المعدل التراكمي': 'المعدل التراكمي'})
    fig_gpa_compare.update_layout(height=400)
    st.plotly_chart(fig_gpa_compare, use_container_width=True)
    
    # Box plot comparison
    st.markdown("---")
    st.subheader("📦 مقارنة التوزيع الإحصائي")
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_box_cum = px.box(combined_data, x="التخصص_label", y="المعدل التراكمي",
                            color="التخصص_label", 
                            labels={'التخصص_label': 'التخصص'})
        fig_box_cum.update_layout(height=400, showlegend=False, title="المعدل التراكمي")
        st.plotly_chart(fig_box_cum, use_container_width=True)
    
    with col2:
        fig_box_sem = px.box(combined_data, x="التخصص_label", y="المعدل الفصلي",
                            color="التخصص_label",
                            labels={'التخصص_label': 'التخصص'})
        fig_box_sem.update_layout(height=400, showlegend=False, title="المعدل الفصلي")
        st.plotly_chart(fig_box_sem, use_container_width=True)
    
    # Level distribution comparison
    st.markdown("---")
    st.subheader("📚 مقارنة توزيع الطلاب حسب المستوى")
    
    level_comparison = combined_data.groupby(["المستوى", "التخصص_label"]).size().reset_index(name="عدد الطلاب")
    
    fig_level_compare = px.bar(level_comparison, x="المستوى", y="عدد الطلاب",
                               color="التخصص_label", barmode="group",
                               labels={'التخصص_label': 'التخصص'},
                               category_orders={"المستوى": sorted(level_order.keys(), key=level_order.get)})
    fig_level_compare.update_layout(height=400)
    st.plotly_chart(fig_level_compare, use_container_width=True)
    
    # Detailed comparison table
    st.markdown("---")
    st.subheader("📋 جدول المقارنة التفصيلي")
    
    # Calculate warnings for both
    warned1 = len(major1_latest[(major1_latest["الإنذارات"].notna()) & (major1_latest["الإنذارات"] > 0)])
    warned2 = len(major2_latest[(major2_latest["الإنذارات"].notna()) & (major2_latest["الإنذارات"] > 0)])
    
    comparison_table = pd.DataFrame({
        "المؤشر": [
            "إجمالي الطلاب",
            "متوسط المعدل التراكمي", 
            "متوسط المعدل الفصلي",
            "الطلاب الممتازون",
            "نسبة الممتازين",
            "الطلاب المنذرون"
        ],
        selected_major: [
            total_students1,
            f"{avg_cumulative_gpa1:.2f}",
            f"{avg_semester_gpa1:.2f}",
            excellent_students1,
            f"{(excellent_students1/total_students1*100):.1f}%" if total_students1 > 0 else "0%",
            warned1
        ],
        selected_major2: [
            total_students2,
            f"{avg_cumulative_gpa2:.2f}",
            f"{avg_semester_gpa2:.2f}",
            excellent_students2,
            f"{(excellent_students2/total_students2*100):.1f}%" if total_students2 > 0 else "0%",
            warned2
        ]
    })
    
    st.dataframe(comparison_table, hide_index=True, use_container_width=True)

else:  # تفاصيل الطلاب
    st.header("📋 تفاصيل الطلاب")
    
    # Filter options
    col1, col2, col3 = st.columns(3)
    
    with col1:
        level_filter = st.multiselect(
            "تصفية حسب المستوى:",
            options=sorted(latest_student_data["المستوى"].unique(), key=lambda x: level_order.get(x, 999)),
            default=sorted(latest_student_data["المستوى"].unique(), key=lambda x: level_order.get(x, 999))
        )
    
    with col2:
        perf_filter = st.multiselect(
            "تصفية حسب فئة الأداء:",
            options=["ممتاز", "جيد جداً", "جيد", "مقبول", "ضعيف"],
            default=["ممتاز", "جيد جداً", "جيد", "مقبول", "ضعيف"]
        )
    
    with col3:
        sort_by = st.selectbox(
            "ترتيب حسب:",
            ["المعدل التراكمي", "المعدل الفصلي", "الإنذارات"]
        )
    
    # Apply filters
    filtered_students = latest_student_data[
        (latest_student_data["المستوى"].isin(level_filter)) &
        (latest_student_data["فئة الأداء"].isin(perf_filter))
    ].sort_values(sort_by, ascending=False)
    
    # Display metrics for filtered data
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("عدد الطلاب المعروضين", len(filtered_students))
    with col2:
        st.metric("متوسط المعدل التراكمي", f"{filtered_students['المعدل التراكمي'].mean():.2f}")
    with col3:
        st.metric("متوسط المعدل الفصلي", f"{filtered_students['المعدل الفصلي'].mean():.2f}")
    
    # Display table
    st.markdown("---")
    display_columns = [
        "اسم الطالب", "المستوى", "المعدل التراكمي", "المعدل الفصلي",
        "فئة الأداء", "الإنذارات", "الفصل الدراسي"
    ]
    
    st.dataframe(
        filtered_students[display_columns].round(2),
        hide_index=True,
        use_container_width=True,
        height=500
    )
    
    # Download option
    st.download_button(
        label="📥 تحميل البيانات كملف CSV",
        data=filtered_students.to_csv(index=False).encode('utf-8-sig'),
        file_name=f"{selected_major}_students.csv",
        mime="text/csv"
    )

# Footer with major info
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.info(f"**التخصص:** {selected_major}")
with col2:
    st.info(f"**الفصل الدراسي:** {selected_semester}")
with col3:
    st.info(f"**إجمالي الطلاب:** {total_students}")
with col4:
    excellent_pct = (excellent_students / total_students) * 100 if total_students > 0 else 0
    st.success(f"**نسبة الممتازين:** {excellent_pct:.1f}%")