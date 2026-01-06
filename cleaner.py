# Description: the Cleaner class which is responsible for cleaning the data extracted from the CSV & Excel files.

import pandas as pd
import numpy as np
class Cleaner:
    def __init__(self):
        pass

    def _extract_metadata_sections(self, df):
        
        # Initialize the result list and the capture flag
        result = []
        capture = False
        
        # Iterate through DataFrame rows
        for index, row in df.iterrows():
            value = str(row[1])
            
            # Start capturing when a row starts with 'المقر'
            if value.startswith('المقر'):
                capture = True
            
            # Capture the current row if we're in the range
            if capture:
                result.append(row.to_dict())  # Save the whole row as a dictionary
            
            # Stop capturing when a row starts with 'الشعبة:'
            if value.startswith('الشعبة:') and capture:
                capture = False
            
        meta_data = pd.DataFrame(result).dropna(axis=1, how='all')
        return meta_data

    def _merge_dataframe_sections(self,meta_data,dfs):

        # Fill the new column with the order of the sections
        dfs['الترتيب'] = (dfs[2] == 1).cumsum()

        # Extract the data from the meta data in order to merge it with the main data frame
        teachers = pd.DataFrame(meta_data[12].iloc[3::5]).reset_index(drop=True)
        sections =pd.DataFrame(meta_data[4].iloc[4::5]).reset_index(drop=True)
        courses = pd.DataFrame(meta_data[7].iloc[3::5]).reset_index(drop=True)
        course_code = pd.DataFrame(meta_data[4].iloc[3::5]).reset_index(drop=True)
        speciziled = pd.DataFrame(meta_data[4].iloc[2::5]).reset_index(drop=True)
        activity = pd.DataFrame(meta_data[12].iloc[1::5]).reset_index(drop=True)
        time_and_classes = pd.DataFrame(meta_data[12].iloc[4::5]).reset_index(drop=True)
    
        # Merge the data frames and rename it
        s =pd.concat([speciziled,course_code,courses,activity,sections,teachers,time_and_classes], axis=1,ignore_index=False)
        s.columns = ["التخصص","رمز المقرر","اسم المقرر","نشاط المقرر","الشعبة","المحاضر","الوقت والقاعات"]
        
        # Drop the duplicates using uniquesness of section column 
        s = s.drop_duplicates(subset='الشعبة', keep='first').reset_index(drop=True)

        # Merge the two data frames by "الترتيب" column.
        s["الترتيب"] = range(1, len(s) + 1)
        merged_df = pd.merge(dfs, s, on='الترتيب')
        
        return merged_df
    
    
    def file_extract_sections(self, df, semseter):
        
        # Rename the columns to be more easy to work with.
        df.columns = [i for i in range(1,df.shape[1]+1)]
        
        # Extract the metadata from the data frame.
        meta_data = self._extract_metadata_sections(df)
       
        # Remove the metadata from the data frame.
        dfs = df[~df[1].isin(meta_data[1])].dropna(axis=1, how='all').dropna(axis=0, how='all')

        # Remove rows where column 2 contains 'ت' .
        dfs = dfs[~dfs[2].str.contains('ت', na=False)].dropna(axis=1, how='all').reset_index(drop=True)
        
        # Merge the data frames.
        merged_df = self._merge_dataframe_sections(meta_data,dfs)
       
        # Rename the columns to be more readable.
        merged_df = merged_df.rename(columns={2: "ت", 3: "رقم الطالب", 5: "اسم الطالب", 8: "الكلية", 14: "الحالة",16:"نسبة الغياب"})
       
        # Add the semester column.
        merged_df["الفصل الدراسي"] = semseter
        return merged_df
    

    def _extract_metadata_marks(self, df):

        # Initialize the result list and the capture flag.
        result = []
        capture = False  
        capture2 = False

        # Iterate through DataFrame rows.
        for index, row in df.iterrows():

            # Take the value of column 2 and 11.
            value = str(row[2])
            value2 = str(row[11])
            
            # Start capturing when a rows starts with specific value to know the start of the metadata and the end of it
            # And add the metadata to the result list.
            if value.startswith("  رقم الطالب"):
                capture = True

            if capture:
                result.append(row.to_dict()) 
                
            
            if value.startswith("  التخصص") and capture:
                capture = False
    
            if value2.startswith(" مجموع النقاط ( فصلي )"):
                capture2 = True
                
            if capture2:
                result.append(row.to_dict())  
        
            if value2.startswith(" مجموع الساعات المجتازة ( تراكمي )") and capture2:
                capture2 = False

        # Create a data frame from the result list and remove the empty rows and columns.
        meta_data =pd.DataFrame(result).dropna(how='all', axis=1).dropna(how='all', axis=0).reset_index(drop=True)
        return meta_data
    
    def _merge_dataframe_marks(self, meta_data, dfs):

        # Extract the metadata from the data frame and add it to a new data frame.
        students_id = pd.DataFrame(meta_data[3].iloc[0::7]).reset_index(drop=True)
        students_name = pd.DataFrame(meta_data[3].iloc[1::7]).reset_index(drop=True)
        students_specialized = pd.DataFrame(meta_data[3].iloc[3::7]).reset_index(drop=True)
        students_gpa_accumlated = pd.DataFrame(meta_data[20].iloc[5::7]).reset_index(drop=True)
        students_level = pd.DataFrame(meta_data[19].iloc[1::7]).reset_index(drop=True)
        students_gpa_terms = pd.DataFrame(meta_data[20].iloc[4::7]).reset_index(drop=True)
        students_status = pd.DataFrame(meta_data[19].iloc[2::7]).reset_index(drop=True)
        students_alerts = pd.DataFrame(meta_data[19].iloc[3::7]).reset_index(drop=True)
        accumulated_total_hours_passed = pd.DataFrame(meta_data[17].iloc[6::7]).reset_index(drop=True)
        term_total_hours_registered = pd.DataFrame(meta_data[5].iloc[4::7]).reset_index(drop=True)
        accumulated_total_hours_registered = pd.DataFrame(meta_data[5].iloc[5::7]).reset_index(drop=True)
        term_total_hours_calculated = pd.DataFrame(meta_data[10].iloc[4::7]).reset_index(drop=True)
        accumulated_total_hours_calculated = pd.DataFrame(meta_data[10].iloc[5::7]).reset_index(drop=True)
        term_total_points = pd.DataFrame(meta_data[15].iloc[4::7]).reset_index(drop=True)
        accumulated_total_points = pd.DataFrame(meta_data[15].iloc[5::7]).reset_index(drop=True)

        # Concatenate the data frames and rename the columns.
        merged = pd.concat([students_id, students_name, students_specialized, students_gpa_accumlated, students_gpa_terms, students_level, students_status, students_alerts,  term_total_hours_registered, accumulated_total_hours_registered, term_total_hours_calculated, accumulated_total_hours_calculated,accumulated_total_hours_passed, term_total_points, accumulated_total_points], axis=1)
        merged.columns = ["رقم الطالب", "اسم الطالب", "التخصص", "المعدل التراكمي", "المعدل الفصلي", "المستوى", "الحالة", "الإنذارات", "مجموع الساعات المسجلة ( فصلي )", "مجموع الساعات المسجلة ( تراكمي )", "مجموع الساعات المحتسبة ( فصلي )", "مجموع الساعات المحتسبة ( تراكمي )", "مجموع الساعات المجتازة ( تراكمي )", "مجموع النقاط ( فصلي )", "مجموع النقاط ( تراكمي )"]
        
        # Convert the columns to the correct data type.
        merged["المعدل التراكمي"] = merged["المعدل التراكمي"].astype(float)
        merged["المعدل الفصلي"] = merged["المعدل الفصلي"].astype(float)
        merged["الترتيب"] = range(1, len(merged) + 1)

        # Merge the data frames by the order column.
        merged_df = pd.merge(merged, dfs, on='الترتيب')
        merged_df["اسم المقرر"] = merged_df["اسم المقرر"].astype(str)
        merged_df["التقدير"] = merged_df["التقدير"].astype(str)
        return merged_df
    

    
    
    def file_extract_marks(self, df, semseter):

        # Remove the empty rows and columns and rename the columns to be easy to work with.
        df =df.dropna(how='all', axis=1).dropna(how='all', axis=0).reset_index(drop=True)
        df.columns = [i for i in range(1,df.shape[1]+1)]

        # Extract the metadata from the data frame.
        meta_data = self._extract_metadata_marks(df)

        # Remove the metadata from the data frame.
        dfs = df[~df[2].isin(meta_data[2])].dropna(how='all', axis=1).dropna(how='all', axis=0).reset_index(drop=True)

        # Fill the new column with the order of the sections.
        dfs["الترتيب"] = (dfs[2] == "المقرر").cumsum()

        # Remove the rows where column 2 contains 'المقرر'.
        dfs = dfs[~dfs[2].str.contains('المقرر', na=False)].dropna(axis=1, how='all').reset_index(drop=True)

        # Rename the columns to be more readable.
        dfs.columns = ["رمز المقرر","اسم المقرر","عدد الساعات","التقدير","النقاط","التقدير كتابة","الترتيب"]

        # Merge the data frames and add the semester column.
        merged_df = self._merge_dataframe_marks(meta_data,dfs)
        merged_df["الفصل الدراسي"] = semseter

        return merged_df

    def extract_cleaned_file(self,marks_df,sections_df,how ="inner"):

        # Drop the columns that are not needed and merge the two data frames.
        sections_df = sections_df.drop(["اسم الطالب","التخصص","الترتيب","اسم المقرر","ت","الحالة"],axis=1)
        merged_df = pd.merge(marks_df, sections_df, on=["رقم الطالب","رمز المقرر","الفصل الدراسي"],how=how)
        merged_df =merged_df[["الكلية","الفصل الدراسي","رقم الطالب","اسم الطالب","الإنذارات","التخصص","المعدل الفصلي","المعدل التراكمي","المستوى","رمز المقرر","اسم المقرر","عدد الساعات","الشعبة","نشاط المقرر","التقدير","النقاط","التقدير كتابة","نسبة الغياب","الحالة","المحاضر","الوقت والقاعات" ,"مجموع الساعات المسجلة ( فصلي )", "مجموع الساعات المسجلة ( تراكمي )", "مجموع الساعات المحتسبة ( فصلي )", "مجموع الساعات المحتسبة ( تراكمي )", "مجموع الساعات المجتازة ( تراكمي )", "مجموع النقاط ( فصلي )", "مجموع النقاط ( تراكمي )"]]
        
        # Save the data frame to a csv file.
        merged_df.to_csv(f"File_{merged_df[["الفصل الدراسي"]].iloc[-1,0]} Cleaned.csv",index=False)
        
    
    def _extract_all_plans(self,df_plan):

        # Drop the unncessary rows and columns and reset the index.
        plan = df_plan.iloc[6:,:10].dropna(how='all', axis=1).dropna(how='all', axis=0).reset_index(drop=True)
        # Rename the columns to be easy to work with and take the index of the row that contains speficic value
        # to split the data frame into two data frames.
        plan.columns = list(range(1,plan.shape[1]+1))
        idx = plan[plan[2] =="قائمة المقررات الاختيارية (إن وجدت)"].index
        plan_mandatory = plan.loc[:idx[0]-1]
        plan_elective = plan.loc[idx[0]+3:]

        # Drop the unncessary columns and reset the index and fill the missing values of "المستوى" in the columns.
        plan_mandatory = plan_mandatory.dropna(subset=[2]).reset_index(drop=True)
        plan_mandatory[1] = plan_mandatory[1].fillna(method='ffill',axis=0)

        # if the value of the column is nan then it's إختياري else it's إجباري and drop the column that contains that we don't need.
        plan_mandatory[4]= plan_mandatory[4].apply(lambda x: 'إختياري' if pd.isna(x) else 'إجباري')
        plan_mandatory = plan_mandatory.drop(columns=[5])
        # Rename the columns to be more readable.
        plan_mandatory.columns = [
        "المستوى",
        "رمز ورقم المقرر",
        "اسم المقرر",
        "نوع المجموعة",
        "عدد الوحدات المعتمدة",
        "محاضرة",
        "تمارين",
        "عملي",
        "المتطلبات السابقة"
        ]

        # Drop the unncessary columns and reset the index.
        plan_elective = plan_elective.drop(columns=[1,5]).reset_index(drop=True)

        #if the value of the column is nan then it's إختياري else it's إجباري.
        plan_elective[4] = plan_elective[4].apply(lambda x: 'إختياري' if pd.isna(x) else 'إجباري')

        # Rename the columns to be more readable.
        plan_elective.columns = [
        "رمز ورقم المقرر",
        "اسم المقرر",
        "نوع المجموعة",
        "عدد الوحدات المعتمدة",
        "محاضرة",
        "تمارين",
        "عملي",
        "المتطلبات السابقة"
        ]
        return plan_mandatory,plan_elective
    def extract_plan(self):
        # Load the plan file and extract the sheets names.
        file_path = "برامج كلية هندسة وعلوم الحاسب.xlsx"
        xls = pd.ExcelFile(file_path,engine='openpyxl')
        sheets = xls.sheet_names

        # Iterate through the sheets and extract the data from each sheet.
        plans = {}
        for sheet in sheets:
            df_plan = pd.read_excel(file_path,engine='openpyxl',sheet_name=sheet)
            plan_mandatory,plan_elective = self._extract_all_plans(df_plan)
            
            # Save the data frames to csv files.
            plan_elective.to_csv(f"Plans/{sheet} الإختيارية.csv",index=False)
            plan_mandatory.to_csv(f"Plans/{sheet} الإجبارية.csv",index=False)

            # Save the data frames to a dictionary.
            plans[sheet] = {"إجباري":plan_mandatory,"إختياري":plan_elective}
        return plans
    

class PlanCleaner:
    """A class to clean and process academic plan data from Excel files."""
    
    def __init__(self):
        self.chunks = None
    
    def get_plans(self, path=None,pdf=None, output_name=None):
        """
        Public method to process an Excel file and extract cleaned academic plans.
        
        Args:
            path (str): Path to the Excel file
            output_name (str, optional): Name for output CSV file. If None, uses semester info.
        
        Returns:
            pd.DataFrame: Cleaned dataframe with all academic plans
        """
        if path:
            data = pd.read_excel(path, engine="openpyxl")
        else:
            data = pdf.copy()
        data.columns = [x for x in range(data.shape[1])]
        self.chunks = self.__split_plan(data)
        cleanedfile = self.__fill_after()
        if path:
            if output_name is None:
                cleanedfile.to_csv(f"{cleanedfile['الفصل الدراسي'].iloc[-1]}Full_Cur.csv", index=False)
            else:
                cleanedfile.to_csv(f"{output_name}.csv", index=False)
        
        
        return cleanedfile
    
    def __split_plan(self, data):
        """Split data into chunks based on delimiter."""
        delimiter = "الخطة الدراسية"
        col = 29

        mask = data[col].astype(str).str.strip().str.replace("\xa0", "")
        mask = mask != 'nan'
        group_id = mask.cumsum()
        valid = group_id > 0

        chunks = []
        for gid, g in data[valid].groupby(group_id[valid]):
            g = g[~mask.loc[g.index]]
            if not g.empty:
                chunks.append(g.reset_index(drop=True))
        return chunks
    
    def __check1(self, col):
        """Check and validate a specific chunk."""
        test = self.chunks[col]
        if test.shape[0] < 14:
            cutt = self.chunks[1].iloc[11:22, :]
            new = pd.concat([test.iloc[:11], cutt, test.iloc[11:]]).reset_index(drop=True)
            new.iloc[16:21, 1], new.iloc[16:21, 7] = "وهم", "مقرر وهمي"
            test = new.copy()

        if pd.isna(test.iloc[7, 3]):
            row = 14 if str(test.iloc[13, 3]).replace("\xa0", "") == 'المجموعة:' else 12
            plan_type = True
        else:
            row = 15 if str(test.iloc[14, 3]).replace("\xa0", "") == 'المجموعة:' else 13
            plan_type = False

        metadata = test.iloc[:row, :]
        leftside = test.iloc[row:, :55].dropna(how="all", axis=1).dropna(how="all", axis=0).replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)
        rightside = test.iloc[row:, 55:].dropna(how="all", axis=1).dropna(how="all", axis=0).replace(u'\xa0', ' ', regex=True).map(lambda x: x.strip() if isinstance(x, str) else x)

        return (metadata, leftside, rightside, (plan_type, row))
    
    def __type9side(self, samp, category=None, group=None, free_hours=None):
        """Process type 9 side data."""
        result = []
        result2 = []
        levels = ["الأول", "الثاني", "الثالث", "الرابع",
                  "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر",
                  "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر"]
        capture = False
        current_level = None
        current_total = None

        for index, row in samp.iterrows():
            value = str(row[1])
            if value in levels:
                current_level = value
                continue

            if value.startswith("رمز المقرر"):
                capture = True

            if capture:
                result.append(row.to_dict())

            if value.startswith('المجموع') and capture:
                capture = False
                semseter = pd.DataFrame(result)
                current_total = row[44]
                semseter[["المجموع", "المستوى", "الفئة", "المجموعة", "الساعات الحرة"]] = current_total, current_level, category, group, free_hours
                result2.append(semseter)
                result = []

        if result and capture:
            capture = False
            semseter = pd.DataFrame(result)
            semseter[["المجموع", "المستوى", "الفئة", "المجموعة", "الساعات الحرة"]] = np.nan, current_level, category, group, free_hours
            result2.append(semseter)
            result = []

        s1 = pd.concat(result2)
        return s1[~s1.loc[:, 1].astype(str).isin(["المجموع", "رمز المقرر"])]
    
    def __type11side(self, samp, category=None, group=None):
        """Process type 11 side data."""
        free_hour = samp.loc[samp.index[-1], 16]
        samp = samp.iloc[:-1, :].copy()
        samp = samp.dropna(how="all", axis=1).dropna(how="all", axis=0)
        return self.__type9side(samp, category, group, free_hour)
    
    def __elective_side(self, samp, idx):
        """Process elective side data."""
        elective = samp.loc[idx:, :]
        category = elective.loc[idx, 9]
        try:
            group = samp.loc[idx + 2, 12]
        except Exception:
            group = samp.loc[idx + 1, 12]

        result = []
        result2 = []
        levels = ["الأول", "الثاني", "الثالث", "الرابع",
                  "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر",
                  "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر"]
        capture = False
        current_level = None
        current_total = None

        for index, row in elective.iterrows():
            value = str(row[1])
            if value in levels:
                current_level = value
                continue

            if value.startswith("رمز المقرر"):
                capture = True

            if capture:
                result.append(row.to_dict())

            if value.startswith('المجموع') and capture:
                capture = False
                semseter = pd.DataFrame(result)
                current_total = row[44]
                semseter[["المجموع", "المستوى", "الفئة", "المجموعة"]] = current_total, current_level, category, group
                result2.append(semseter)
                result = []

        if capture and result:
            capture = False
            semseter = pd.DataFrame(result)
            semseter[["المجموع", "المستوى", "الفئة", "المجموعة"]] = np.nan, current_level, category, group
            result2.append(semseter)
            result = []

        s1 = pd.concat(result2) if len(result2) > 0 else pd.DataFrame(data=np.nan, index=range(1), columns=[1, 2, 3, 7, 9, 12, 26, 28, 35, 36, 37, 38, 44, 50, 'المجموع', 'المستوى', 'الفئة', 'المجموعة', 'الساعات الحرة'])
        return s1[~s1.loc[:, 1].astype(str).isin(["المجموع", "رمز المقرر"])]
    
    def __type14side(self, samp, category=None, group=None, free_hours=None):
        """Process type 14 side data."""
        result = []
        result2 = []
        levels = ["الأول", "الثاني", "الثالث", "الرابع",
                  "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر",
                  "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر"]
        capture = False
        current_level = None
        current_total = None

        for index, row in samp.iterrows():
            categoryChecker = str(row[2])
            value = str(row[1])
            if value in levels:
                current_level = value
                continue
            if categoryChecker == "الفئة :":
                elective = self.__elective_side(samp, index)
                break

            if value.startswith("رمز المقرر"):
                capture = True

            if capture:
                result.append(row.to_dict())

            if value.startswith('المجموع') and capture:
                capture = False
                semseter = pd.DataFrame(result)
                current_total = row[44]
                semseter[["المجموع", "المستوى", "الفئة", "المجموعة", "الساعات الحرة"]] = current_total, current_level, category, group, free_hours
                result2.append(semseter)
                result = []

        if result and capture:
            capture = False
            semseter = pd.DataFrame(result)
            semseter[["المجموع", "المستوى", "الساعات الحرة", "الفئة", "المجموعة", "الساعات الحرة"]] = np.nan, current_level, category, group, free_hours
            result2.append(semseter)
            result = []

        result2.append(elective)
        s1 = pd.concat(result2)
        return s1[~s1.loc[:, 1].astype(str).isin(["المجموع", "رمز المقرر"])]
    
    def __type16side(self, samp, category=None, group=None):
        """Process type 16 side data."""
        free_hour = samp.loc[samp.index[-1], 16]
        samp = samp.iloc[:-1, :].copy()
        samp = samp.dropna(how="all", axis=1).dropna(how="all", axis=0)
        return self.__type14side(samp, category, group, free_hour).dropna(how="all", axis=0)
    
    def __extract_metaplan(self, m, plan_type):
        """Extract metadata from plan."""
        m = (
            m.replace(u'\xa0', ' ', regex=True)
            .map(lambda x: x.strip() if isinstance(x, str) else x)
            .infer_objects(copy=False)
        )

        if plan_type[0]:
            if plan_type[1] == 12:
                metadata = {
                    "degree": m.iloc[1, 11], "collage": m.iloc[1, 47], "plan_hours": m.iloc[1, 85],
                    "semster": m.iloc[3, 13], "section": m.iloc[3, 47], "gender": m.iloc[5, 47],
                    "leftgroup": m.iloc[11, 12], "edition": m.iloc[5, 13], "specializtion": m.iloc[6, 13],
                    "specializtion2": m.iloc[6, 22], "rightgroup": m.iloc[11, 63], "plan_type": m.iloc[3, 86],
                    "rightcategory": None, "leftcategory": None
                }
            else:
                metadata = {
                    "degree": m.iloc[1, 11], "collage": m.iloc[1, 47], "plan_hours": m.iloc[1, 85],
                    "semster": m.iloc[3, 13], "section": m.iloc[3, 47], "gender": m.iloc[5, 47],
                    "leftgroup": m.iloc[13, 12], "edition": m.iloc[5, 13], "specializtion": m.iloc[6, 13],
                    "specializtion2": m.iloc[6, 22], "rightgroup": m.iloc[13, 63], "plan_type": m.iloc[3, 86],
                    "rightcategory": m.iloc[11, 62], "leftcategory": m.iloc[11, 9]
                }
        else:
            if plan_type[1] == 13:
                metadata = {
                    "degree": m.iloc[1, 11], "collage": m.iloc[1, 47], "plan_hours": m.iloc[1, 85],
                    "semster": m.iloc[3, 13], "section": m.iloc[3, 47], "gender": m.iloc[5, 47],
                    "leftgroup": m.iloc[12, 12], "edition": m.iloc[5, 13], "specializtion": m.iloc[6, 13],
                    "specializtion2": m.iloc[6, 22], "rightgroup": m.iloc[12, 63], "plan_type": m.iloc[3, 86],
                    "path": m.iloc[7, 25] + " " + m.iloc[7, 13], "rightcategory": None, "leftcategory": None
                }
            else:
                metadata = {
                    "degree": m.iloc[1, 11], "collage": m.iloc[1, 47], "plan_hours": m.iloc[1, 85],
                    "semster": m.iloc[3, 13], "section": m.iloc[3, 47], "gender": m.iloc[5, 47],
                    "leftgroup": m.iloc[14, 12], "edition": m.iloc[5, 13], "specializtion": m.iloc[6, 13],
                    "specializtion2": m.iloc[6, 22], "rightgroup": m.iloc[14, 63], "plan_type": m.iloc[3, 86],
                    "rightcategory": m.iloc[12, 62], "leftcategory": m.iloc[12, 9],
                    "path": m.iloc[7, 25] + " " + m.iloc[7, 13]
                }

        return metadata
    
    def __get_plan(self, index):
        """Get plan for a specific chunk index."""
        m, l, r, plan_type = self.__check1(index)

        column9 = [1, 7, 28, 35, 36, 37, 38, 44, 50]
        column11 = [1, 5, 7, 16, 28, 35, 36, 37, 38, 44, 50]
        column14 = [1, 2, 3, 7, 9, 12, 26, 28, 35, 36, 37, 38, 44, 50]
        column16 = [1, 2, 3, 5, 7, 9, 12, 16, 26, 28, 35, 36, 37, 38, 44, 50]

        metadata = self.__extract_metaplan(m, plan_type)

        if l.shape[1] == 9:
            leftside = self.__type9side(l, category=metadata["leftcategory"], group=metadata["leftgroup"])
        elif l.shape[1] == 11:
            leftside = self.__type11side(l, category=metadata["leftcategory"], group=metadata["leftgroup"])
        elif l.shape[1] == 14:
            leftside = self.__type14side(l, category=metadata["leftcategory"], group=metadata["leftgroup"])
        elif l.shape[1] == 16:
            leftside = self.__type16side(l, category=metadata["leftcategory"], group=metadata["leftgroup"])

        if r.shape[1] > 0:
            if r.shape[1] == 9:
                r.columns = column9
                rightside = self.__type9side(r, category=metadata["rightcategory"], group=metadata["rightgroup"])
            elif r.shape[1] == 11:
                r.columns = column11
                rightside = self.__type11side(r, category=metadata["rightcategory"], group=metadata["rightgroup"])
            elif r.shape[1] == 14:
                r.columns = column14
                rightside = self.__type14side(r, category=metadata["rightcategory"], group=metadata["rightgroup"])
            elif r.shape[1] == 16:
                r.columns = column16
                rightside = self.__type16side(r, category=metadata["rightcategory"], group=metadata["rightgroup"])
        else:
            rightside = pd.DataFrame(np.nan, columns=leftside.columns, index=range(1))

        full_plan = pd.concat([leftside, rightside]).dropna(how="all", axis=0)

        exclude_keys = ["leftgroup", "rightgroup", "leftcategory", "rightcategory"]
        filtered_metadata = {k: v for k, v in metadata.items() if k not in exclude_keys}

        for k, v in filtered_metadata.items():
            full_plan[k] = v

        return full_plan
    
    def __fill_after(self):
        """Fill and clean the concatenated plan data."""
        result = []
        for i in range(len(self.chunks)):
            result.append(self.__get_plan(i))
        cleanedfile = pd.concat(result).reset_index(drop=True)
        cleanedfile["path"] = cleanedfile["path"].fillna("لايوجد")

        mask = cleanedfile[7].isna() & cleanedfile[28].isna() & cleanedfile[1].notna()
        cols_to_fill = [col for col in cleanedfile.columns if col != 1]
        cleanedfile.loc[mask, cols_to_fill] = cleanedfile[cols_to_fill].shift(1)

        mask = cleanedfile.loc[:, [1, 7, 28]].isna().all(axis=1)
        for idx in cleanedfile[mask].index:
            for col in [35, 36, 37, 38]:
                prev_val = cleanedfile.at[idx - 1, col]
                curr_val = cleanedfile.at[idx, col]
                if pd.isna(prev_val):
                    if col == 38:
                        cleanedfile.at[idx - 1, col] = curr_val
                    else:
                        cleanedfile.at[idx + 1, col] = curr_val
                elif pd.notna(curr_val):
                    if col == 38:
                        cleanedfile.at[idx - 1, col] = f"{prev_val} | {curr_val}"
                    else:
                        cleanedfile.at[idx + 1, col] = curr_val

        cleanedfile = cleanedfile[~mask]
        mask = cleanedfile[1].isna() & cleanedfile[7].isna() & cleanedfile[28].notna()
        cols_to_fill = [1, 7]
        cleanedfile.loc[mask, cols_to_fill] = cleanedfile[cols_to_fill].shift(-1)
        cleanedfile[[7]] = cleanedfile[[7]].bfill()
        cleanedfile = cleanedfile.dropna(subset=[1, 28], how='any')

        columns_to_bfill = cleanedfile[cleanedfile[1] == "وهم"].columns.tolist()[14:25]
        cleanedfile['الساعات الحرة'] = (
            cleanedfile
            .groupby(columns_to_bfill)['الساعات الحرة']
            .transform('bfill')
        )

        cleanedfile = cleanedfile[~cleanedfile[1].str.contains('وهم', case=False, na=False)]
        cleanedfile = cleanedfile.drop(columns=[2, 3, 9, 12, 26, 5])
        cleanedfile[[35, 36, 37, 38, 44, 50]] = cleanedfile[[35, 36, 37, 38, 44, 50]].fillna("-")
        cleanedfile[["الفئة", "المجموعة", "المستوى"]] = cleanedfile[["الفئة", "المجموعة", "المستوى"]].fillna("لايوجد")
        cleanedfile[["الساعات الحرة"]] = cleanedfile[["الساعات الحرة"]].fillna(0)

        cleanedfile["total"] = np.nan

        mask_level = cleanedfile["المستوى"].notna()
        cleanedfile.loc[mask_level, "total"] = (
            cleanedfile.loc[mask_level]
            .groupby(["المستوى", "الفئة", "المجموعة", "degree", "plan_hours", "semster", "section", "gender", "edition", "specializtion2", "plan_type", "path"])[28]
            .transform("sum")
        )

        mask_fa = cleanedfile["المستوى"].isna() & cleanedfile["الفئة"].notna()
        cleanedfile.loc[mask_fa, "total"] = (
            cleanedfile.loc[mask_fa]
            .groupby(["الفئة", "المجموعة", "degree", "plan_hours", "semster", "section", "gender", "edition", "specializtion2", "plan_type", "path"])[28]
            .transform("sum")
        )

        cleanedfile.columns = ["رمز المقرر", "اسم المقرر", "ساعات المقرر", "مع", "مس", "سع", "المتطلب السابق",
                               "السنوي 1", "السنوي 2", "المجموع", "المستوى", "الفئة", "المجموعة", "الساعات الحرة",
                               "الدرجة العلمية", "الكلية", "ساعات الخطة الدراسية", "الفصل الدراسي", "القسم", "الجنس",
                               "الإصدار", "التخصص 1", "التخصص 2", "نوع الخطة", "المسار", "مجموع المستوى"]

        cleanedfile["المجموع"] = cleanedfile["مجموع المستوى"]
        cleanedfile = cleanedfile.drop(columns="مجموع المستوى")

        return cleanedfile