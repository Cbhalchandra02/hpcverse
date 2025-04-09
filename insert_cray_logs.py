import mysql.connector
import re
import os
from datetime import datetime

# Function to convert string values (kb, mb, gb) to float
def convert_to_float(value):
    try:
        return float(value.replace('kb', '').replace('mb', '').replace('gb', '').strip())
    except ValueError:
        return 0.0

# Function to format date string to 'YYYY-MM-DD'
def format_date(date_str):
    try:
        date_obj = datetime.strptime(date_str, '%m/%d/%Y %H:%M:%S')
        return date_obj.strftime('%Y-%m-%d')  # Only keep the date part
    except ValueError:
        print(f"Error formatting date: {date_str}")
        return '0000-00-00'

# Function to parse walltime into hours
def parse_walltime(walltime_str):
    """Converts walltime in HH:MM:SS format to total hours as a float."""
    try:
        hours, minutes, seconds = map(int, walltime_str.split(':'))
        total_hours = hours + minutes / 60 + seconds / 3600
        return total_hours
    except ValueError:
        print(f"Error parsing walltime: {walltime_str}")
        return 0.0

# Function to insert GPU log data into MariaDB
def insert_gpu_log_data(cursor, row):
    """Inserts log data into the gpu_logs table."""
    try:
        insert_query = """
        INSERT INTO gpu_logs (day_date, queue, group_name, user, gpu_hours)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE gpu_hours = gpu_hours + VALUES(gpu_hours)
        """
        cursor.execute(insert_query, row)
        print(f"Inserted GPU row count: {cursor.rowcount}")
    except mysql.connector.Error as e:
        print(f"Error inserting GPU data into MariaDB: {e}")

# Function to insert CPU log data into MariaDB
def insert_cpu_log_data(cursor, row):
    """Inserts log data into the cpu_logs table."""
    try:
        insert_query = """
        INSERT INTO cpu_logs (day_date, queue, group_name, user, cpu_hours)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE cpu_hours = cpu_hours + VALUES(cpu_hours)
        """
        cursor.execute(insert_query, row)
        print(f"Inserted CPU row count: {cursor.rowcount}")
    except mysql.connector.Error as e:
        print(f"Error inserting CPU data into MariaDB: {e}")

# Function to parse a single log line and insert data into the database
def log_line(line, cursor):
    if 'user' in line.lower():
        fields = line.split(";")
        if len(fields) >= 4:
            try:
                day_date = format_date(fields[0].strip())

                # Extract user and group information
                user_match = re.search(r'user=([\w]+)', fields[3])
                user = user_match.group(1) if user_match else None
                print(f"Extracted user: {user}")

                group_match = re.search(r'group=([\w]+)', fields[3])
                group_name = group_match.group(1) if group_match else None

                # Extract queue information
                queue_match = re.search(r'queue=([\w]+)', fields[3])
                queue = queue_match.group(1) if queue_match else None
                print(f"Extracted queue: {queue}")

                # Extract number of CPUs used
                ncpus_field = re.search(r'resources_used\.ncpus=(\d+)', fields[3])
                ncpus = int(ncpus_field.group(1)) if ncpus_field else 0

                # Extract walltime and convert to hours
                walltime_field = re.search(r'resources_used\.walltime=([\d:]+)', fields[3])
                walltime = walltime_field.group(1) if walltime_field else '0:00:00'
                walltime_hours = parse_walltime(walltime)

                # Calculate CPU or GPU hours
                cpu_hours, gpu_hours = 0.0, 0.0
                if queue == "gpuq":
                    gpu_hours = walltime_hours
                    row = (day_date, queue, group_name, user, gpu_hours)
                    print(f"Inserting into GPU: {row}")
                    insert_gpu_log_data(cursor, row)
                else:
                    cpu_hours = walltime_hours * ncpus
                    row = (day_date, queue, group_name, user, cpu_hours)
                    print(f"Inserting into CPU: {row}")
                    insert_cpu_log_data(cursor, row)

            except (IndexError, ValueError) as e:
                print(f"Error parsing the log line: {line.strip()} - {e}")

# Function to process log files and insert data into database
def process_log_files(log_directory, cursor):
    for filename in os.listdir(log_directory):
        if re.match(r'^\d{8}$', filename):  # Ensures the filename is in the correct format (yyyymmdd)
            log_file = os.path.join(log_directory, filename)
            print(f"Processing file: {log_file}")
            try:
                with open(log_file, 'r', encoding='ISO-8859-1') as file:
                    for line in file:
                        log_line(line, cursor)
            except IOError as e:
                print(f"Error opening file {log_file}: {e}")

def main():
    log_directory = "/home/admin/hpc_utility_site/accounting-spacetime2"  # Update this path
    connection = None
    cursor = None

    try:
        # Connect to MariaDB
        connection = mysql.connector.connect(
            user="root",
            password="hpcutilitydb",
            host="localhost",
            database="st2_db",
            autocommit=True  # Enables auto-commit for transaction safety
        )
        cursor = connection.cursor()

        # Process log files
        process_log_files(log_directory, cursor)

        # Final check of row counts in both tables
        cursor.execute("SELECT COUNT(*) FROM gpu_logs")
        gpu_row_count = cursor.fetchone()[0]
        print(f"Total rows in gpu_logs after insert: {gpu_row_count}")

        cursor.execute("SELECT COUNT(*) FROM cpu_logs")
        cpu_row_count = cursor.fetchone()[0]
        print(f"Total rows in cpu_logs after insert: {cpu_row_count}")

    except mysql.connector.Error as e:
        print(f"Error connecting to MySQL: {e}")
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

if __name__ == "__main__":
    main()
