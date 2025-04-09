import pandas as pd
import mysql.connector

def update_faculty_names_from_excel():
    # Path to the Excel file
    file_path = "/home/admin/hpc_utility_site/FacDeptGrp.xlsx"

    # Load the Excel file and extract the mapping
    try:
        df = pd.read_excel(file_path, sheet_name="Sheet1")
    except Exception as e:
        print(f"Error loading Excel file: {e}")
        return

    # Drop rows where 'Group' or 'Faculty' is missing
    df = df.dropna(subset=["Group", "Faculty"])

    # Create a mapping of group_name to faculty_name
    group_to_faculty = df[["Group", "Faculty"]].set_index("Group").to_dict()["Faculty"]

    # Connect to MariaDB database
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="hpcutilitydb",
            database="st2_db"
        )
        cursor = connection.cursor()
    except mysql.connector.Error as err:
        print(f"Error connecting to the database: {err}")
        return

    try:
        # Create or update the fac_name table with the faculty information
        for group, faculty in group_to_faculty.items():
            if pd.isna(faculty):  # Skip if faculty_name is NaN
                continue
            # Insert or update the group_name and faculty_name into fac_name table
            cursor.execute("""
                INSERT INTO fac_name (group_name, faculty_name)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE faculty_name = VALUES(faculty_name);
            """, (group, faculty))

        connection.commit()  # Commit after all updates are completed
        print("Faculty names updated successfully in fac_name table.")

    except mysql.connector.Error as err:
        print(f"Error: {err}")
        connection.rollback()
    finally:
        # Close the database connection
        cursor.close()
        connection.close()

if __name__ == "__main__":
    # Update faculty names by calling the function
    update_faculty_names_from_excel()
