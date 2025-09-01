import pandas as pd
import mysql.connector

def update_faculty_names_from_excel():
    # Path to the Excel file
    file_path = "/home/admin/hpc_utility_site/param_fac_list.xlsx"

    # Load the Excel file
    try:
        df = pd.read_excel(file_path, sheet_name="Sheet1")
        print("Excel loaded successfully. Columns:", df.columns.tolist())
    except Exception as e:
        print(f"Error loading Excel file: {e}")
        return

    # Normalize column names (strip spaces)
    df.columns = df.columns.str.strip()

    # Rename columns to match DB schema
    if "Faculty_Name" in df.columns and "Group_Name" in df.columns:
        df = df.rename(columns={"Faculty_Name": "Faculty", "Group_Name": "Group"})
    else:
        print("Expected columns not found in Excel. Found:", df.columns.tolist())
        return

    # Drop missing values
    df = df.dropna(subset=["Group", "Faculty"])

    # Create mapping
    group_to_faculty = df.set_index("Group")["Faculty"].to_dict()
    print("Group-to-Faculty mapping:", group_to_faculty)

    # Connect to MariaDB
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="param_db"
        )
        cursor = connection.cursor()
    except mysql.connector.Error as err:
        print(f"Error connecting to the database: {err}")
        return

    try:
        # Insert or update records
        for group, faculty in group_to_faculty.items():
            cursor.execute("""
                INSERT INTO fac_name (group_name, faculty_name)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE faculty_name = VALUES(faculty_name);
            """, (group, faculty))
            print(f"Upserted: {group} -> {faculty}")

        connection.commit()
        print("✅ Faculty names updated successfully in fac_name table.")

    except mysql.connector.Error as err:
        print(f"Error: {err}")
        connection.rollback()
    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    update_faculty_names_from_excel()
