import mysql.connector
import re
import os
from datetime import datetime

def convert_to_float(value):
    try:
        return float(value.replace('kb', '').replace('mb', '').replace('gb', '').strip())
    except ValueError:
        return 0.0

def format_date(date_str):
    try:
        date_obj = datetime.strptime(date_str, '%m/%d/%Y %H:%M:%S')
        return date_obj.strftime('%Y-%m-%d')  # Only keep the date part
    except ValueError:
        print(f"Error formatting date: {date_str}")
        return '0000-00-00'

def insert_log_data(cursor, row):
    try:
        cursor.execute("""
        INSERT INTO cpu_logs (
            day_date, queue, group_name, user, cpu_hours
        ) VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE cpu_hours = cpu_hours + VALUES(cpu_hours)""", row)
        print(f"Inserted row count: {cursor.rowcount}")
    except mysql.connector.Error as e:
        print(f"Error inserting data into MySQL: {e}")

def parse_walltime(walltime_str):
    """Converts walltime in HH:MM:SS format to total hours as a float."""
    try:
        hours, minutes, seconds = map(int, walltime_str.split(':'))
        total_hours = hours + minutes / 60 + seconds / 3600
        return total_hours
    except ValueError:
        print(f"Error parsing walltime: {walltime_str}")
        return 0.0

def log_line(line, cursor):
    if 'user' in line.lower():
        fields = line.split(";")
        if len(fields) >= 4:
            try:
                day_date = format_date(fields[0].strip())
                
                # Extract queue, user and group information
                queue = 'gpuq' if 'gpuq' in line.lower() else 'workq'  # Example: Check if 'gpuq' is present
                user_match = re.search(r'user=([\w]+)', fields[3])
                user = user_match.group(1) if user_match else None
                
                group_match = re.search(r'group=([\w]+)', fields[3])
                group = group_match.group(1) if group_match else None
                
                # Extract number of CPUs used
                ncpus_field = re.search(r'resources_used\.ncpus=(\d+)', fields[3])
                ncpus = int(ncpus_field.group(1)) if ncpus_field else 0
                print(f"Extracted ncpus: {ncpus}")  # Debugging statement
                
                # Extract walltime and convert to hours
                walltime_field = re.search(r'resources_used\.walltime=([\d:]+)', fields[3])
                walltime = walltime_field.group(1) if walltime_field else '0:00:00'
                walltime_hours = parse_walltime(walltime)
                print(f"Extracted walltime (in hours): {walltime_hours}")  # Debugging statement

                # Calculate CPU hours
                cpuhrs = walltime_hours * ncpus
                print(f"Calculated CPU hours: {cpuhrs}")  # Debugging statement

                # Insert data into the table
                row = [day_date, queue, group, user, cpuhrs]
                print(f"Preparing to insert: {row}")  # Debugging statement
                insert_log_data(cursor, row)
            except (IndexError, ValueError) as e:
                print(f"Error parsing the log line: {line.strip()} - {e}")
                return None

def process_log_files(log_directory, cursor):
    for filename in os.listdir(log_directory):
        if re.match(r'^\d{8}$', filename):
            log_file = os.path.join(log_directory, filename)
            print(f"Processing file: {log_file}")
            try:
                with open(log_file, 'r', encoding='ISO-8859-1') as file:
                    for line in file:
                        log_line(line, cursor)
            except IOError as e:
                print(f"Error opening file {log_file}: {e}")

def main():
    log_directory = "/home/admin/hpc_utility_site/accounting - spacetimeX"  # Update this path
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            user="root",          # Your database username
            password="hpcutilitydb",  # Your database password
            host="localhost",
            database="hn1_db"   # Your database name (use the correct one here)
        )
        cursor = connection.cursor()
        
        process_log_files(log_directory, cursor)
        connection.commit()
        print("Data inserted successfully.")

        cursor.execute("SELECT COUNT(*) FROM cpu_logs")
        row_count = cursor.fetchone()[0]
        print(f"Total rows in cpu_logs after insert: {row_count}")

    except mysql.connector.Error as e:
        print(f"Error connecting to MySQL: {e}")
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

if __name__ == "__main__":
    main()
