from re import findall
import streamlit as st
import pandas as pd
import os
from cleaner import Cleaner
import streamlit as st
import pandas as pd
import os
import re
from pathlib import Path
# Set page config
st.set_page_config(page_title="Main", layout="wide")
st.title("Main Page")

# Load data function in cache
@st.cache_data
def load_data(file):
    return pd.read_csv(file) if file else None  # Return None if no file

def get_latest_cleaned_file(directory):
    """Finds the file with the highest number matching 'File_XXX Cleaned.csv'"""
    pattern = re.compile(r"File_(\d+) Cleaned\.csv")
    max_num = -1
    latest_file = None
    
    # List files in the current directory
    if os.path.exists(directory):
        for filename in os.listdir(directory):
            match = pattern.match(filename)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
                    latest_file = filename
    return latest_file

def save_files(upload_files,Data_folder):
    for file in upload_files:
        file_path = os.path.join(Data_folder, file.name)  # Full file path
        # Check if file already exists
        if os.path.exists(file_path):
            st.warning(f"{file.name} already exists!")
        else:
            with open(file_path, "wb") as f:
                f.write(file.getbuffer())
            st.success(f"{file.name} uploaded successfully!")
    st.rerun()

# get the current directory and the data folder
current_dir = os.getcwd()
Data_folder = os.path.join(current_dir, "Data")

# --- NEW: Dynamically find the latest file ---
latest_cleaned_file = get_latest_cleaned_file(current_dir)

# Check if a file was found
if latest_cleaned_file is None:
    st.warning("Wait for the files to be uploaded!")

    # Create the folder
    os.makedirs(Data_folder, exist_ok=True)

    # List the files in the folder
    files = os.listdir(Data_folder)

    # Check if the files exist inside Data folder
    if len(files) == 0:
        # Upload the files to save it in Data folder if it doesn't exist
        uploaded_files1 = st.file_uploader("Upload Files", accept_multiple_files=True, type=["xlsx"], key="upload1")
        if uploaded_files1:
            save_files(uploaded_files1, Data_folder)
    else:
        # Extract the data from the files and save it Dictionary
        with st.spinner("Loading files..."):
            cleaner = Cleaner()
            marks = {}
            sections = {}
            for file in files:
                # Extract the number from the file name
                found_numbers = findall(r'\d+', file)
                if found_numbers:
                    number = found_numbers[0]

                    path = os.path.join(Data_folder, file)
                    # cut the path to be relative to the Data folder
                    # Fixed the f-string quote issue here as well
                    path = rf"Data{path.split('Data', 1)[1]}" 

                    if "نتائج" in file:
                        marks[number] = pd.read_excel(path, engine='openpyxl')
                    elif "الشعب" in file:
                        sections[number] = pd.read_excel(path, engine='openpyxl')
                    else:
                        pass
        with st.spinner("Cleaning Files...."):
        # clean the data and concatenate...
            mark_df = pd.DataFrame()
            section_df = pd.DataFrame()

            for key, value in marks.items():
                mark_df = pd.concat([mark_df, cleaner.file_extract_marks(value, key)], ignore_index=True)

            for key, value in sections.items():
                section_df = pd.concat([section_df, cleaner.file_extract_sections(value, key)], ignore_index=True)
                
            cleaner.extract_cleaned_file(mark_df, section_df)
            st.success("Files Uploaded and Processed Successfully!")
            
        st.rerun()

else:
    # --- NEW: Load the dynamically found file ---
    # Load the data if it exists 
    df = load_data(latest_cleaned_file)
    
    st.success(f"Loaded File Semseter {latest_cleaned_file[5:9]}") # Optional: Show user which file loaded

    if "df" not in st.session_state:
        st.session_state.df = df
    st.dataframe(df)

#Upload more Data to Dataframe
st.title("Upload More Data")
uploaded_files2 = st.file_uploader("Upload Files", accept_multiple_files=True,type=["xlsx"],key="upload2")
if uploaded_files2:
    save_files(uploaded_files2,Data_folder)


st.divider()
st.title("📊 Plan File Editor")

# Initialize session state
if 'plan_df' not in st.session_state:
    st.session_state.plan_df = None
if 'file_path' not in st.session_state:
    st.session_state.file_path = None

def find_latest_file(folder_path):
    """Find the file with the maximum number in the pattern: {number}Full_Cur.csv"""
    try:
        # Check if folder exists
        if not os.path.exists(folder_path):
            return None, f"Folder '{folder_path}' does not exist"
        
        # Pattern to match files like 462Full_Cur.csv
        pattern = re.compile(r'(\d{3})Full_Cur\.csv$')
        
        max_num = -1
        latest_file = None
        
        # List all files in the folder
        for filename in os.listdir(folder_path):
            match = pattern.match(filename)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
                    latest_file = filename
        
        if latest_file:
            full_path = os.path.join(folder_path, latest_file)
            return full_path, None
        else:
            return None, "No files matching pattern '*Full_Cur.csv' found"
    
    except Exception as e:
        return None, f"Error: {str(e)}"

def load_csv(file_path):
    """Load CSV file into a DataFrame"""
    try:
        plan_data = pd.read_csv(file_path)
        return plan_data, None
    except Exception as e:
        return None, f"Error loading file: {str(e)}"

def save_csv(plan_data, file_path):
    """Save DataFrame to CSV file"""
    try:
        plan_data.to_csv(file_path, index=False)
        return True, "File saved successfully!"
    except Exception as e:
        return False, f"Error saving file: {str(e)}"

# Auto-load latest file on startup
if st.session_state.plan_df is None:
    folder_path = "Plans"
    file_path, error = find_latest_file(folder_path)
    
    if not error:
        plan_data, load_error = load_csv(file_path)
        if not load_error:
            st.session_state.plan_df = plan_data
            st.session_state.file_path = file_path

# Main area
if st.session_state.plan_df is not None:
    st.subheader(f"Editing According to {os.path.basename(st.session_state.file_path)[:3]} semester")
    with st.expander("➕ Import and Add New Plan Data"):
        uploaded_file = st.file_uploader("Upload CSV file to add to existing plan", type=['xlsx'])
        duplicated = st.checkbox("Remove duplicated?")
        
        if uploaded_file is not None:
            col_upload1, col_upload2 = st.columns([1, 3])
            
            with col_upload1:
                if st.button("🔄 Process & Add", use_container_width=True, type="primary"):
                    try:
                        # Read uploaded file as dataframe
                        new_plan = pd.read_excel(uploaded_file,engine="openpyxl")
                        st.info(f"Loaded {len(new_plan)} rows from uploaded file")
                        
                        # Import and use the cleaner
                        from cleaner import PlanCleaner
                        
                        # Clean the new plan data
                        plan_cleaner = PlanCleaner()
                        cleaned_plan = plan_cleaner.get_plans(pdf=new_plan)
                        st.success(f"Cleaned data: {len(cleaned_plan)} rows")
                        
                        # Add to existing plan
                        st.session_state.plan_df = pd.concat([st.session_state.plan_df, cleaned_plan], ignore_index=True)
                        if duplicated:
                            st.session_state.plan_df = st.session_state.plan_df.drop_duplicates()
                        st.success("✅ New data added to existing plan!")
                        st.rerun()
                        
                    except Exception as e:
                        st.error(f"Error processing file: {str(e)}")
            
            with col_upload2:
                # Preview uploaded data
                try:
                    preview_data = pd.read_csv(uploaded_file)
                    st.caption(f"Preview of uploaded file ({len(preview_data)} rows):")
                    st.dataframe(preview_data.head(5), use_container_width=True)
                except:
                    pass
    
    
    st.divider()
    
    # Editable data editor
    edited_df = st.data_editor(
        st.session_state.plan_df,
        use_container_width=True,
        num_rows="dynamic",
        height=500
    )
    
    # Save button
    col1, col2, col3 = st.columns([1, 1, 4])
    with col1:
        if st.button("💾 Save Changes", use_container_width=True, type="primary"):
            st.session_state.plan_df = edited_df
            success, message = save_csv(edited_df, st.session_state.file_path)
            if success:
                st.success(message)
            else:
                st.error(message)
    
    with col2:
        if st.button("🔄 Reset", use_container_width=True):
            # Reload original file
            plan_data, error = load_csv(st.session_state.file_path)
            if not error:
                st.session_state.plan_df = plan_data
                st.rerun()
    

else:
    st.info("⏳ Loading latest plan file...")
