import os
import openpyxl

def fetch_groups_to_excel(users_dir, output_file):
    # Create a new workbook and sheet
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Groups"
    
    # Write header row
    ws.append(["Faculty_Name", "Group_Name"])
    
    # Process each .txt file in users_dir
    for filename in os.listdir(users_dir):
        if filename.endswith(".txt"):
            faculty_name = os.path.splitext(filename)[0]  # file name without .txt
            file_path = os.path.join(users_dir, filename)
            
            try:
                with open(file_path, "r") as f:
                    for line in f:
                        if ":" in line:
                            group_name = line.split(":")[0].strip()
                            ws.append([faculty_name, group_name])
            except Exception as e:
                print(f"Error reading {file_path}: {e}")
    
    # Save Excel file
    wb.save(output_file)
    print(f"Excel file created: {output_file}")

if __name__ == "__main__":
    users_dir = "/root/new/users/"   # update path
    output_file = "groups_faculty.xlsx"
    fetch_groups_to_excel(users_dir, output_file)

