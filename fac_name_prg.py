import pandas as pd
import mysql.connector

def update_faculty_names_from_excel():
    # Path to the Excel file
    file_path = "/home/admin/hpc_utility_site/groups_faculty.xlsx"

    # Load the Excel file and extract the mapping
    try:
        df = pd.read_excel(file_path, sheet_name="Groups")
    except Exception as e:
        print(f"Error loading Excel file: {e}")
        return

    # Drop rows where 'Group_Name' or 'Faculty_Name' is missing
    df = df.dropna(subset=["Group_Name", "Faculty_Name"])

    # Create a mapping of group_name to faculty_name
    group_to_faculty = df[["Group_Name", "Faculty_Name"]].set_index("Group_Name").to_dict()["Faculty_Name"]

    # Connect to MariaDB database
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="prg_db"
        )
        cursor = connection.cursor()
    except mysql.connector.Error as err:
        print(f"Error connecting to the database: {err}")
        return

    try:
        # Insert or update the group_name and faculty_name into fac_name table
        for group, faculty in group_to_faculty.items():
            if pd.isna(faculty):  # Skip if faculty_name is NaN
                continue
            cursor.execute("""
                INSERT INTO fac_name (group_name, faculty_name)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE faculty_name = VALUES(faculty_name);
            """, (group, faculty))

        connection.commit()
        print("✅ Faculty names updated successfully in fac_name table.")

    except mysql.connector.Error as err:
        print(f"Error during insert/update: {err}")
        connection.rollback()
    finally:
        cursor.close()
        connection.close()

if __name__ == "__main__":
    update_faculty_names_from_excel()
