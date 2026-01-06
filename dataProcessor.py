import os
import re
import pandas as pd
import numpy as np


class DataProcessor:
    """
    A class for processing student data files and generating training datasets.
    
    Public Methods:
        createTrainingdf: Main method to create the training dataframe
    """
    
    def __init__(self):
        """Initialize the DataProcessor."""
        pass
    
    def createTrainingdf(self, new_sdf=None):
        """
        Create a training dataframe from student data files.
        
        Args:
            new_sdf: Optional new student dataframe to add
            
        Returns:
            pd.DataFrame: Processed training dataframe
        """
        sdf, pdf = self._correct_files(new_sdf=new_sdf)
        sdf = self._get_success_rates(sdf)
        sdf = self._get_fails_status(sdf)
        sdf = self._get_previouses(sdf, pdf)
        return sdf
    
    def add_new_sdf(self, new_sdf, pdf, semester, cleaner):
        """
        Process and add new semester student data.
        
        Args:
            new_sdf: New student dataframe
            pdf: Plan dataframe
            semester: Semester number
            cleaner: Cleaner object with file_extract_sections method
            
        Returns:
            pd.DataFrame: Processed new semester dataframe
        """
        sdf_new = cleaner.file_extract_sections(new_sdf, semester).drop(columns=["ت", "الترتيب"]).replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)
        sdf_new = sdf_new.rename(columns={"التخصص": "القسم"})
        sdf_new[["التخصص", "الكلية1"]] = sdf_new["الكلية"].str.split(r'\s*[-–—]\s*', expand=True, regex=True, n=1)
        sdf_new = sdf_new.replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)
        
        pdf = pdf.rename(columns={"القسم": "التخصص", "المستوى": "مستوى المقرر"})
        pdf["التخصص"] = pdf["التخصص"].replace("تخصص عام لكلية هندسة وعلوم الحاس", "تخصص عام لكلية هندسة وعلوم الحاسب")
        sdf_new["التخصص"] = sdf_new["التخصص"].replace({'مسار كلية هندسة وعلوم الحاسب': "تخصص عام لكلية هندسة وعلوم الحاسب"})
        
        name_map = {
            "مشروع تخرج 1": "مشروع التخرج 1",
            "مشروع تخرج 2": "مشروع التخرج 2",
            'تدريب ميداني': 'التدريب ميداني'
        }
        sdf_new["اسم المقرر"] = sdf_new["اسم المقرر"].replace(name_map)
        pdf["اسم المقرر"] = pdf["اسم المقرر"].replace(name_map)
        
        code_map = {
            '4911 عال': '4912 عال',
            '4920 نال': '4921 نال',
            '4910 نال': '4911 نال',
            '4912 نال': '4911 نال',
            '4901 نال': '4902 نال'
        }
        
        sdf_new["رمز المقرر"] = sdf_new["رمز المقرر"].replace(code_map)
        pdf["رمز المقرر"] = pdf["رمز المقرر"].replace(code_map)
        
        sdf_new = sdf_new.replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)
        sdf_new = sdf_new.sort_values(["التخصص", "الفصل الدراسي"]).reset_index(drop=True)
        sdf_new["التخصص"] = sdf_new["التخصص"].replace(r"^\s*$", pd.NA, regex=True)
        
        # Compute mode (most frequent value) for each student
        mode_map = sdf_new.groupby("رقم الطالب")["التخصص"].agg(lambda x: x.mode().iloc[0] if not x.mode().empty else pd.NA)
        
        # Fill blank (now NaN) rows with that student's mode
        sdf_new["التخصص"] = sdf_new.apply(
            lambda row: mode_map[row["رقم الطالب"]] if pd.isna(row["التخصص"]) else row["التخصص"],
            axis=1
        )
        sdf_new["التخصص"] = sdf_new["التخصص"].fillna(sdf_new["القسم"])
        
        # unique sorted plan semesters per major
        plans = (
            pdf[["التخصص", "الفصل الدراسي"]]
            .dropna()
            .sort_values(["التخصص", "الفصل الدراسي"])
        )
        
        # build a dict: major -> sorted numpy array of plan semesters
        plan_dict = {
            m: grp["الفصل الدراسي"].to_numpy(dtype=int)
            for m, grp in plans.groupby("التخصص", sort=False)
        }
        
        def map_to_plan(major, stud_sem):
            if pd.isna(stud_sem) or major not in plan_dict:
                return pd.NA
            arr = plan_dict[major]
            idx = np.searchsorted(arr, int(stud_sem), side="right") - 1
            if idx >= 0:
                return int(arr[idx])
            else:
                return int(arr[0])
        
        sdf_new["فصل الخطة الدراسية"] = [
            map_to_plan(maj, sem) for maj, sem in zip(sdf_new["التخصص"], sdf_new["الفصل الدراسي"])
        ]
        sdf_new["فصل الخطة الدراسية"] = sdf_new["فصل الخطة الدراسية"].astype("Int64")
        
        sdf_new["عدد الساعات"] = sdf_new.merge(
            pdf[["الفصل الدراسي", "التخصص", "رمز المقرر", "ساعات المقرر"]],
            right_on=["الفصل الدراسي", "التخصص", "رمز المقرر"],
            left_on=["فصل الخطة الدراسية", "التخصص", "رمز المقرر"],
            how="left"
        )["ساعات المقرر"]
        
        sdf_new = sdf_new.drop(columns=["فصل الخطة الدراسية", "القسم", "الكلية1"])
        
        return sdf_new
    
    def _get_files(self):
        """
        Find and return cleaned data and plan files.
        
        Returns:
            tuple: (cleaned_data_file, cleaned_plan_file)
        """
        pattern1 = re.compile(r'^File_\d{3}\sCleaned\.csv$')
        pattern2 = re.compile(r'^\d{3}Full_Cur\.csv$')
        
        cleaned_data_file = [f for f in os.listdir('.') if os.path.isfile(f) and pattern1.match(f)][0]
        cleaned_plan_file = [f for f in os.listdir("Plans") if os.path.isfile(os.path.join("Plans", f)) and pattern2.match(f)][0]
        return cleaned_data_file, cleaned_plan_file
    
    def _correct_files(self, new_sdf=None):
        """
        Load and correct student and plan dataframes.
        
        Args:
            new_sdf: Optional new student dataframe to concatenate
            
        Returns:
            tuple: (corrected_sdf, corrected_pdf)
        """
        cleaned_data_file, cleaned_plan_file = self._get_files()
        sdf = pd.read_csv(rf"{cleaned_data_file}").replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)
        pdf = pd.read_csv(rf"Plans\{cleaned_plan_file}")
        pdf = pdf.rename(columns={"القسم": "التخصص", "المستوى": "مستوى المقرر"})
        pdf["التخصص"] = pdf["التخصص"].replace("تخصص عام لكلية هندسة وعلوم الحاس", "تخصص عام لكلية هندسة وعلوم الحاسب")
        
        name_map = {
            "مشروع تخرج 1": "مشروع التخرج 1",
            "مشروع تخرج 2": "مشروع التخرج 2",
            'تدريب ميداني': 'التدريب ميداني'
        }
        
        sdf["اسم المقرر"] = sdf["اسم المقرر"].replace(name_map)
        pdf["اسم المقرر"] = pdf["اسم المقرر"].replace(name_map)
        
        code_map = {
            '4911 عال': '4912 عال',
            '4920 نال': '4921 نال',
            '4910 نال': '4911 نال',
            '4912 نال': '4911 نال',
            '4901 نال': '4902 نال'
        }
        
        sdf["رمز المقرر"] = sdf["رمز المقرر"].replace(code_map)
        pdf["رمز المقرر"] = pdf["رمز المقرر"].replace(code_map)
        
        if new_sdf is not None:
            sdf = pd.concat([sdf, new_sdf])
        
        return sdf, pdf
    
    def _course_status(self, value):
        """
        Determine course status from grade text.
        
        Args:
            value: Grade text value
            
        Returns:
            str: Course status
        """
        if value == "محروم":
            return "محروم"
        elif value == "منسحب":
            return "منسحب"
        elif value == "راسب":
            return "راسب"
        elif pd.isna(value):
            return "لم يحدد"
        return "مجتاز"
    
    def _get_success_rates(self, sdf):
        """
        Calculate success rates and statistics for courses, lecturers, and students.
        
        Args:
            sdf: Student dataframe
            
        Returns:
            pd.DataFrame: Dataframe with added success rate columns
        """
        sdf["حالة المقرر"] = sdf["التقدير كتابة"].apply(self._course_status)
        
        courses_with_lecture = sdf.loc[sdf["نشاط المقرر"] == "محاضرة", "رمز المقرر"].unique()
        dropped_rows = sdf[
            (sdf["رمز المقرر"].isin(courses_with_lecture)) & 
            (sdf["نشاط المقرر"] != "محاضرة") & 
            (~sdf["رمز المقرر"].isin(['4911 نال', '4921 نال', '4910 هال', '4921 عال', '4901 عال']))
        ]
        
        no_dup_sdf = sdf.drop(dropped_rows.index)
        no_dup_sdf["حالة النجاح"] = no_dup_sdf["حالة المقرر"].apply(lambda x: 1 if x == "مجتاز" else 0)
        
        stats_GPA = (
            no_dup_sdf
            .groupby(["الفصل الدراسي", "رمز المقرر"])["حالة النجاح"]
            .agg(
                Cavg_success="mean",
                count_students="count",
                Cfail_rate=lambda x: 1 - x.mean()
            )
            .reset_index()
        )
        
        stats_Lecture = (
            no_dup_sdf
            .groupby(["الفصل الدراسي", "المحاضر"])["حالة النجاح"]
            .agg(
                Lavg_success="mean",
                Lfail_rate=lambda x: 1 - x.mean()
            )
            .reset_index()
        )
        
        stats_absent = (
            no_dup_sdf
            .groupby(["الفصل الدراسي", "رقم الطالب"])["نسبة الغياب"]
            .agg(avg_absent="mean")
            .reset_index()
        )
        
        semester_total = (
            no_dup_sdf.groupby(["رقم الطالب", "الفصل الدراسي"])["مجموع الساعات المحتسبة ( فصلي )"]
            .max()
            .groupby(level=0)
            .cumsum()
            .reset_index(name="إجمالي_الساعات")
        )
        
        total_points = (
            no_dup_sdf.groupby(["رقم الطالب", "الفصل الدراسي"])["مجموع النقاط ( فصلي )"]
            .max()
            .groupby(level=0)
            .cumsum()
            .reset_index(name="إجمالي النقاط")
        )
        
        no_dup_sdf = no_dup_sdf.merge(semester_total, on=["رقم الطالب", "الفصل الدراسي"], how="left")
        no_dup_sdf = no_dup_sdf.merge(total_points, on=["رقم الطالب", "الفصل الدراسي"], how="left")
        no_dup_sdf = no_dup_sdf.merge(stats_GPA, on=["الفصل الدراسي", "رمز المقرر"], how="left")
        no_dup_sdf = no_dup_sdf.merge(stats_Lecture, on=["الفصل الدراسي", "المحاضر"], how="left")
        no_dup_sdf = no_dup_sdf.merge(stats_absent, on=["الفصل الدراسي", "رقم الطالب"], how="left")
        
        sdfFull_df = pd.merge(
            sdf,
            no_dup_sdf[["رقم الطالب", "رمز المقرر", "الفصل الدراسي", "Cavg_success", "count_students", 
                       "Cfail_rate", "Lavg_success", "Lfail_rate", "إجمالي_الساعات", "avg_absent", "إجمالي النقاط"]],
            how="left",
            on=["رقم الطالب", "رمز المقرر", "الفصل الدراسي"]
        )
        
        return sdfFull_df.copy()
    
    def _get_fails_status(self, sdf):
        """
        Calculate withdrawal, failure, and deprivation statistics.
        
        Args:
            sdf: Student dataframe
            
        Returns:
            pd.DataFrame: Dataframe with added failure status columns
        """
        full_sdf = sdf.copy()
        sdf = sdf.drop_duplicates(["رقم الطالب", "رمز المقرر", "الفصل الدراسي"])
        
        # Withdrawal status
        sdf["انسحاب مقرر"] = sdf["التقدير كتابة"].str.contains("منسحب", na=False) & ~sdf["الحالة"].str.contains("منسحب", na=False)
        sdf["انسحاب فصل"] = sdf["الحالة"].str.contains("منسحب", na=False)
        
        dropped_semesters = sdf.loc[sdf["انسحاب فصل"], ["رقم الطالب", "الفصل الدراسي"]].drop_duplicates()
        dropped_set = set(zip(dropped_semesters["رقم الطالب"], dropped_semesters["الفصل الدراسي"]))
        
        sdf["انسحاب فصل لكل المقررات"] = sdf.apply(
            lambda r: 1 if (r["رقم الطالب"], r["الفصل الدراسي"]) in dropped_set else 0,
            axis=1
        )
        
        sdf["منسحب؟"] = sdf[["انسحاب مقرر", "انسحاب فصل لكل المقررات"]].max(axis=1).astype(int)
        
        drops_per_sem = (
            sdf.groupby(["رقم الطالب", "الفصل الدراسي"])["منسحب؟"]
            .sum()
            .reset_index(name="عدد المقررات المنسحبة في الفصل")
        )
        
        drops_per_sem = drops_per_sem.sort_values(["رقم الطالب", "الفصل الدراسي"])
        drops_per_sem["إجمالي الانسحابات"] = (
            drops_per_sem.groupby("رقم الطالب")["عدد المقررات المنسحبة في الفصل"].cumsum()
        )
        
        sdf = sdf.merge(drops_per_sem, on=["رقم الطالب", "الفصل الدراسي"], how="left")
        
        sem_drops = (
            sdf.drop_duplicates(["رقم الطالب", "الفصل الدراسي"])
            .sort_values(["رقم الطالب", "الفصل الدراسي"])
            .copy()
        )
        
        sem_drops["إجمالي انسحاب فصل"] = sem_drops.groupby("رقم الطالب")["انسحاب فصل"].cumsum()
        
        sdf = sdf.merge(
            sem_drops[["رقم الطالب", "الفصل الدراسي", "إجمالي انسحاب فصل"]],
            on=["رقم الطالب", "الفصل الدراسي"],
            how="left"
        )
        
        # Deprivation status
        sdf["محروم؟"] = sdf["التقدير كتابة"].str.contains("محروم", na=False).astype(int)
        
        drops_per_sem = (
            sdf.groupby(["رقم الطالب", "الفصل الدراسي"])["محروم؟"]
            .sum()
            .reset_index(name="عدد المقررات المحرومة في الفصل")
        )
        
        drops_per_sem = drops_per_sem.sort_values(["رقم الطالب", "الفصل الدراسي"])
        drops_per_sem["إجمالي محرومات المقرر"] = (
            drops_per_sem.groupby("رقم الطالب")["عدد المقررات المحرومة في الفصل"].cumsum()
        )
        
        sdf = sdf.merge(
            drops_per_sem[["رقم الطالب", "الفصل الدراسي", "عدد المقررات المحرومة في الفصل", "إجمالي محرومات المقرر"]],
            on=["رقم الطالب", "الفصل الدراسي"],
            how="left"
        )
        
        # Failure status
        sdf["راسب؟"] = sdf["التقدير كتابة"].str.contains("راسب", na=False).astype(int)
        
        failures_per_sem = (
            sdf.groupby(["رقم الطالب", "الفصل الدراسي"])["راسب؟"]
            .sum()
            .reset_index(name="عدد المقررات الراسبة في الفصل")
        )
        
        failures_per_sem = failures_per_sem.sort_values(["رقم الطالب", "الفصل الدراسي"])
        failures_per_sem["إجمالي الرسوب"] = (
            failures_per_sem.groupby("رقم الطالب")["عدد المقررات الراسبة في الفصل"].cumsum()
        )
        
        sdf = sdf.merge(
            failures_per_sem[["رقم الطالب", "الفصل الدراسي", "عدد المقررات الراسبة في الفصل", "إجمالي الرسوب"]],
            on=["رقم الطالب", "الفصل الدراسي"],
            how="left"
        )
        
        sdf = pd.merge(
            full_sdf,
            sdf[["رقم الطالب", "رمز المقرر", "الفصل الدراسي", "عدد المقررات المنسحبة في الفصل", 
                "إجمالي انسحاب فصل", "إجمالي الانسحابات", "عدد المقررات الراسبة في الفصل", 
                "إجمالي الرسوب", "عدد المقررات المحرومة في الفصل", "إجمالي محرومات المقرر"]],
            on=["رقم الطالب", "رمز المقرر", "الفصل الدراسي"],
            how="left"
        )
        
        return sdf
    
    def _get_previouses(self, sdf, pdf):
        """
        Calculate previous semester statistics and merge with plan data.
        
        Args:
            sdf: Student dataframe
            pdf: Plan dataframe
            
        Returns:
            pd.DataFrame: Dataframe with previous semester data
        """
        courses_with_lecture = sdf.loc[(sdf["نشاط المقرر"] == "محاضرة"), "رمز المقرر"].unique()
        dropped_rows = sdf[
            (sdf["رمز المقرر"].isin(courses_with_lecture)) & 
            (sdf["نشاط المقرر"] != "محاضرة") & 
            (~sdf["رمز المقرر"].isin(['4911 نال', '4921 نال', '4910 هال', '4921 عال', '4901 عال']))
        ]
        
        sdf = sdf.drop(dropped_rows.index)
        sdf = sdf.sort_values(["رقم الطالب", "الفصل الدراسي"])
        
        # Add semester order per student
        sdf["الفصول المنقضية للطالب"] = (
            sdf.groupby("رقم الطالب")["الفصل الدراسي"]
            .rank(method="dense")
            .astype(int)
        )
        sdf["الفصول المنقضية للطالب السابق"] = sdf["الفصول المنقضية للطالب"] - 1
        
        sdf = sdf.sort_values(["رمز المقرر", "الفصل الدراسي"])
        sdf["الفصول المنقضية للمقرر"] = (
            sdf.groupby("رمز المقرر")["الفصل الدراسي"]
            .rank(method="dense")
            .astype(int)
        )
        sdf["الفصول المنقضية للمقرر السابق"] = sdf["الفصول المنقضية للمقرر"] - 1
        
        sdf = sdf.sort_values(["المحاضر", "الفصل الدراسي"])
        sdf["الفصول المنقضية للمحاضر"] = (
            sdf.groupby("المحاضر")["الفصل الدراسي"]
            .rank(method="dense")
        )
        sdf["الفصول المنقضية للمحاضر السابق"] = sdf["الفصول المنقضية للمحاضر"] - 1
        
        # Get previous course averages
        prev_cavg = sdf.drop_duplicates(subset=["رمز المقرر", "الفصل الدراسي"])[
            ["الفصل الدراسي", "رمز المقرر", "Cavg_success", "Cfail_rate", "الفصول المنقضية للمقرر"]
        ]
        prev_cavg.columns = ["الفصل الدراسي السابق للمقرر", "رمز المقرر", "prev_Cavg_success", "prev_Cfail_rate", "الفصول المنقضية للمقرر السابق"]
        
        # Get previous lecturer averages
        prev_lavg = sdf.drop_duplicates(subset=["المحاضر", "الفصل الدراسي"])[
            ["الفصل الدراسي", "المحاضر", "Lavg_success", "Lfail_rate", "الفصول المنقضية للمحاضر"]
        ]
        prev_lavg.columns = ["الفصل الدراسي السابق للمحاضر", "المحاضر", "prev_Lavg_success", "prev_Lfail_rate", "الفصول المنقضية للمحاضر السابق"]
        
        # Get previous GPA
        prev_gpa = sdf.drop_duplicates(subset=["رقم الطالب", "الفصل الدراسي"])[
            ["رقم الطالب", "الفصل الدراسي", "المعدل الفصلي", "المعدل التراكمي", 
             "مجموع الساعات المسجلة ( فصلي )", "مجموع الساعات المحتسبة ( فصلي )", 
             "مجموع النقاط ( فصلي )", "الفصول المنقضية للطالب", "إجمالي النقاط", 
             "avg_absent", "إجمالي_الساعات", "عدد المقررات المنسحبة في الفصل", 
             "إجمالي انسحاب فصل", "إجمالي الانسحابات", "عدد المقررات الراسبة في الفصل", 
             "إجمالي الرسوب", "عدد المقررات المحرومة في الفصل", "إجمالي محرومات المقرر"]
        ]
        prev_gpa.columns = [
            "رقم الطالب", "الفصل الدراسي السابق للطالب", "المعدل الفصلي السابق", "المعدل التراكمي السابق",
            "مجموع الساعات المسجلة ( فصلي ) السابق", "مجموع الساعات المحتسبة ( فصلي ) السابق",
            "مجموع النقاط ( فصلي ) السابق", "الفصول المنقضية للطالب السابق", "إجمالي النقاط السابق",
            "prev_avg_absent", "إجمالي_الساعات السابق", "عدد المقررات المنسحبة في الفصل السابق",
            "إجمالي انسحاب فصل السابقة", "إجمالي الانسحابات السابقة", "عدد المقررات الراسبة في الفصل السابقة",
            "إجمالي الرسوب السابق", "عدد المقررات المحرومة في الفصل السابقة", "إجمالي محرومات المقرر السابقة"
        ]
        
        # Merge previous data
        sdf = pd.merge(sdf, prev_gpa, how="left", on=["رقم الطالب", "الفصول المنقضية للطالب السابق"])
        sdf = pd.merge(sdf, prev_cavg, how="left", on=["رمز المقرر", "الفصول المنقضية للمقرر السابق"])
        sdf = pd.merge(sdf, prev_lavg, how="left", on=["المحاضر", "الفصول المنقضية للمحاضر السابق"])
        
        # Fill missing lecturer averages
        sdf = sdf.sort_values(["المحاضر", "الفصل الدراسي"])
        first_sem_instructors = sdf.groupby("المحاضر").head(1)
        first_sem_instructors = first_sem_instructors[first_sem_instructors["الفصل الدراسي"] != 361]
        first_sem_instructors = first_sem_instructors[first_sem_instructors["المحاضر"].notna()]
        se = first_sem_instructors[["الفصل الدراسي", "المحاضر", "Lavg_success", "Lfail_rate"]]
        sdf[["prev_Lavg_success", "prev_Lfail_rate"]] = sdf[["prev_Lavg_success", "prev_Lfail_rate"]].fillna({
            "prev_Lavg_success": se["Lavg_success"].mean(),
            "prev_Lfail_rate": se["Lfail_rate"].mean()
        })
        
        # Fill missing course averages
        sdf = sdf.sort_values(["رمز المقرر", "الفصل الدراسي"])
        first_sem_instructors = sdf.groupby("رمز المقرر").head(1)
        first_sem_instructors = first_sem_instructors[first_sem_instructors["الفصل الدراسي"] != 361]
        first_sem_instructors = first_sem_instructors[first_sem_instructors["رمز المقرر"].notna()]
        se = first_sem_instructors[["الفصل الدراسي", "رمز المقرر", "Cavg_success", "Cfail_rate"]]
        sdf[["prev_Cavg_success", "prev_Cfail_rate"]] = sdf[["prev_Cavg_success", "prev_Cfail_rate"]].fillna({
            "prev_Cavg_success": se["Cavg_success"].mean(),
            "prev_Cfail_rate": se["Cfail_rate"].mean()
        })
        
        sdf = sdf.sort_values(["الفصل الدراسي"])
        sdf = pd.concat([sdf, dropped_rows]).sort_index()
        
        # Map to plan semester
        plans = (
            pdf[["التخصص", "الفصل الدراسي"]]
            .dropna()
            .sort_values(["التخصص", "الفصل الدراسي"])
        )
        
        plan_dict = {
            m: grp["الفصل الدراسي"].to_numpy(dtype=int)
            for m, grp in plans.groupby("التخصص", sort=False)
        }
        
        def map_to_plan(major, stud_sem):
            if pd.isna(stud_sem) or major not in plan_dict:
                return pd.NA
            arr = plan_dict[major]
            idx = np.searchsorted(arr, int(stud_sem), side="right") - 1
            if idx >= 0:
                return int(arr[idx])
            else:
                return int(arr[0])
        
        sdf["فصل الخطة الدراسية"] = [
            map_to_plan(maj, sem) for maj, sem in zip(sdf["التخصص"], sdf["الفصل الدراسي"])
        ]
        sdf["فصل الخطة الدراسية"] = sdf["فصل الخطة الدراسية"].astype("Int64")
        
        filtered = sdf[sdf["فصل الخطة الدراسية"].notna()]
        
        # Transform course activities
        df_copy = filtered.copy()
        activity_dummies = pd.get_dummies(df_copy['نشاط المقرر'], prefix='', dtype=int, prefix_sep='')
        df_merged = pd.concat([df_copy.drop('نشاط المقرر', axis=1), activity_dummies], axis=1)
        
        group_keys = ['رقم الطالب', 'الفصل الدراسي', 'رمز المقرر']
        agg_funcs = {
            col: "first" for col in df_merged.columns.tolist() 
            if col not in activity_dummies.columns.tolist() and col not in group_keys
        }
        
        for col in activity_dummies.columns:
            agg_funcs[col] = 'max'
        
        final_df = df_merged.groupby(group_keys, dropna=False).agg(agg_funcs).reset_index()
        
        final_df = final_df.merge(
            pdf[["رمز المقرر", "الفصل الدراسي", "التخصص", "مستوى المقرر", "الفئة", "المجموعة", "ساعات الخطة الدراسية", "المتطلب السابق"]],
            how="left",
            left_on=["رمز المقرر", "فصل الخطة الدراسية", "التخصص"],
            right_on=["رمز المقرر", "الفصل الدراسي", "التخصص"]
        )
        
        level_order = {
            "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
            "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
            "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
        }
        
        pdf["level_num"] = pdf["مستوى المقرر"].map(level_order)
        
        last_level = (
            pdf.groupby(["التخصص", "الفصل الدراسي"], as_index=False)
            .level_num.max()
            .rename(columns={"level_num": "last_level_num"})
        )
        
        num_to_level = {v: k for k, v in level_order.items()}
        last_level["آخر فصل"] = last_level["last_level_num"].map(num_to_level)
        last_level.drop(columns="last_level_num", inplace=True)
        
        final_df = final_df.merge(
            last_level,
            how="left",
            left_on=["التخصص", "فصل الخطة الدراسية"],
            right_on=["التخصص", "الفصل الدراسي"]
        ).drop(columns=['الفصل الدراسي_y', "الفصل الدراسي"])
        final_df.rename(columns={'الفصل الدراسي_x': "الفصل الدراسي"}, inplace=True)
        
        sdf = final_df.copy()
        sdf = sdf[sdf["مستوى المقرر"].notna()]
        
        level_order = {
            "لايوجد": 0,
            "الأول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5,
            "السادس": 6, "السابع": 7, "الثامن": 8, "التاسع": 9, "العاشر": 10,
            "الحادي عشر": 11, "الثاني عشر": 12, "الثالث عشر": 13, "الرابع عشر": 14, "الخامس عشر": 15
        }
        sdf["مستوى المقرر"] = sdf["مستوى المقرر"].map(level_order)
        num_to_level = {v: k for k, v in level_order.items()}
        
        # Calculate previous total hours
        sdf = sdf.sort_values(["رقم الطالب", "الفصل الدراسي"])
        nan_mask = sdf["إجمالي_الساعات السابق"].isna()
        sdf["إجمالي_الساعات السابق"] = sdf["إجمالي_الساعات السابق"].fillna(0)
        
        student_info = (
            sdf.groupby("رقم الطالب")[["مستوى المقرر", "فصل الخطة الدراسية", "التخصص"]]
            .min()
            .reset_index()
        )
        
        pdf_hours = (
            pdf.groupby(["التخصص", "الفصل الدراسي", "مستوى المقرر"])["ساعات المقرر"]
            .sum()
            .reset_index()
        )
        
        computed_totals = {}
        
        for _, row in student_info.iterrows():
            student = row["رقم الطالب"]
            lvl = int(row["مستوى المقرر"] // 1)
            sem = row["فصل الخطة الدراسية"]
            spec = row["التخصص"]
            
            if lvl == 4 and sem in [441, 442, 443]:
                total = 46
            elif lvl == 3 and sem not in [441, 442, 443]:
                total = 31
            else:
                valid_levels = [num_to_level[i] for i in range(1, lvl)]
                subset = pdf_hours[
                    (pdf_hours["التخصص"] == spec)
                    & (pdf_hours["الفصل الدراسي"] == sem)
                    & (pdf_hours["مستوى المقرر"].isin(valid_levels))
                ]
                total = subset["ساعات المقرر"].sum()
            
            computed_totals[student] = total
        
        sdf["إجمالي_الساعات السابق"] += sdf["رقم الطالب"].map(computed_totals)
        
        # Fill previous GPA
        def fill_prev_gpa(group):
            non_nan = group["المعدل التراكمي السابق"].dropna()
            
            if len(non_nan) == 0:
                fill_val = 4
                group["المعدل الفصلي السابق"] = group["المعدل الفصلي السابق"].fillna(fill_val)
                group["المعدل التراكمي السابق"] = group["المعدل التراكمي السابق"].fillna(fill_val)
            elif non_nan.iloc[0] == 5:
                fill_val = 5
                group["المعدل الفصلي السابق"] = group["المعدل الفصلي السابق"].fillna(fill_val)
                group["المعدل التراكمي السابق"] = group["المعدل التراكمي السابق"].fillna(fill_val)
            else:
                fill_val = non_nan.mean()
                fillc_val = group["المعدل الفصلي السابق"].dropna().mean()
                group["المعدل الفصلي السابق"] = group["المعدل الفصلي السابق"].fillna(fillc_val)
                group["المعدل التراكمي السابق"] = group["المعدل التراكمي السابق"].fillna(fill_val)
            
            return group
        
        sdf = sdf.groupby("رقم الطالب", group_keys=False).apply(fill_prev_gpa)
        sdf = sdf.sort_values(["رقم الطالب", "الفصل الدراسي"])
        
        mask = sdf["إجمالي النقاط السابق"].isna()
        student_totals = (
            sdf.loc[mask]
            .groupby("رقم الطالب")
            .apply(lambda g: (g["المعدل التراكمي السابق"] * g["إجمالي_الساعات السابق"]).max(skipna=True))
            .dropna()
            .to_dict()
        )
        
        sdf["إجمالي النقاط السابق"] = sdf["إجمالي النقاط السابق"].fillna(0)
        sdf["إجمالي النقاط السابق"] = sdf["إجمالي النقاط السابق"].add(
            sdf["رقم الطالب"].map(student_totals),
            fill_value=0
        )
        
        # Fill first semester data
        cols = ["مجموع الساعات المسجلة ( فصلي ) السابق", "مجموع الساعات المحتسبة ( فصلي ) السابق"]
        first_sem_mask = sdf["الفصل الدراسي"] == sdf.groupby("رقم الطالب")["الفصل الدراسي"].transform("min")
        
        for col in cols:
            mean_value = int(sdf[col].dropna().mean())
            sdf.loc[first_sem_mask & sdf[col].isna(), col] = mean_value
        
        mask_points = first_sem_mask & sdf["مجموع النقاط ( فصلي ) السابق"].isna()
        sdf.loc[mask_points, "مجموع النقاط ( فصلي ) السابق"] = (
            sdf.loc[mask_points, "مجموع الساعات المحتسبة ( فصلي ) السابق"].astype(float)
            * sdf.loc[mask_points, "المعدل الفصلي السابق"].astype(float)
        )
        
        # Final adjustments
        sdf["prev_avg_absent"] = sdf["prev_avg_absent"].fillna(0)
        sdf["prev_avg_absent"] = sdf["prev_avg_absent"] / 100
        sdf["prev_avg_absent"] = sdf["prev_avg_absent"].round(4)
        sdf["مستوى المقرر"] = sdf["مستوى المقرر"].fillna(0)
        
        sdf["إجمالي النقاط السابق"] = sdf["إجمالي النقاط السابق"].round(2)
        sdf["المعدل الفصلي السابق"] = sdf["المعدل الفصلي السابق"].round(2)
        sdf["المعدل التراكمي السابق"] = sdf["المعدل التراكمي السابق"].round(2)
        
        sdf[["عدد المقررات المنسحبة في الفصل السابق", "إجمالي انسحاب فصل السابقة", "إجمالي الانسحابات السابقة",
            "عدد المقررات الراسبة في الفصل السابقة", "إجمالي الرسوب السابق", "عدد المقررات المحرومة في الفصل السابقة",
            "إجمالي محرومات المقرر السابقة"]] = sdf[["عدد المقررات المنسحبة في الفصل السابق", "إجمالي انسحاب فصل السابقة",
            "إجمالي الانسحابات السابقة", "عدد المقررات الراسبة في الفصل السابقة", "إجمالي الرسوب السابق",
            "عدد المقررات المحرومة في الفصل السابقة", "إجمالي محرومات المقرر السابقة"]].fillna(0)
        
        # Merge with dates
        dates = pd.read_excel("key.xlsx", engine="openpyxl")
        sdf = sdf.merge(dates, right_on=["الرمز"], left_on=["الفصل الدراسي"], how="left")
        sdf["نظام الفصول"] = sdf["الفصل الدراسي"].apply(lambda x: "ثلاثة فصول" if x in [441, 442, 443, 445] else "فصلين")
        
        # Filter and clean
        sdf = sdf[sdf["المتطلب السابق"].notna()]
        sdf["is_dropped"] = sdf["الحالة"].str.contains("منسحب").astype(int)
        sdf.drop(columns=['المستوى', 'الفصل الدراسي السابق للطالب', 'الفصل الدراسي السابق للمقرر',
                         'الفصل الدراسي السابق للمحاضر'], inplace=True)
        
        # Add final features
        def course_section_encode(course_code):
            code = str(course_code)
            if "هال" in code:
                return "هال"
            elif "عال" in code:
                return "عال"
            elif "نال" in code:
                return "نال"
            elif "هاب" in code:
                return "هاب"
            else:
                return "أخرى"
        
        sdf["مستوى المقرر"] = sdf["مستوى المقرر"].replace(num_to_level)
        sdf["مقرر من قسم"] = sdf["رمز المقرر"].apply(course_section_encode)
        sdf["معدل إتمام الخطة"] = sdf["إجمالي_الساعات السابق"] / sdf["ساعات الخطة الدراسية"]
        
        return sdf