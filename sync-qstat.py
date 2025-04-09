import subprocess
import mysql.connector

# Function to fetch the qstat file from the remote server
def fetch_qstat_file():
    # Replace with your remote server details
    remote_server = "crayadm@10.195.1.102:/cray_home/crayadm/qstat_output.txt"
    local_path = "/home/admin/hpc_utility_site/st2_qstat/qstat_output.txt"
    
    try:
        # Use scp to copy the file from the remote server
        subprocess.run(["scp", remote_server, local_path], check=True)
        print("File fetched successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error fetching the file: {e}")

# Function to parse the file and store the data in MariaDB
def parse_and_store_data():
    local_file_path = "/home/admin/hpc_utility_site/st2_qstat/qstat_output.txt"
    
    try:
        # Open the local file
        with open(local_file_path, "r") as file:
            lines = file.readlines()
    except FileNotFoundError as e:
        print(f"Error opening the file: {e}")
        return
    
    try:
        # Connect to MariaDB
        conn = mysql.connector.connect(
            host="localhost", 
            user="root", 
            password="hpcutilitydb", 
            database="st2_qstat"
        )
        cursor = conn.cursor()

        # Clear existing data before inserting new data
        cursor.execute("DELETE FROM qstat_data")
        
        # Process the lines, assuming the first two lines are headers
        for line in lines[2:]:  # Skip header lines
            fields = line.split("\t")
            if len(fields) == 5:  # Ensure the line has the correct number of fields
                queue = fields[0].strip()
                que = int(fields[1].strip())
                run = int(fields[2].strip())
                hld = int(fields[3].strip())
                total_jobs = int(fields[4].strip())
                
                # Insert the data into the database
                cursor.execute('''
                    INSERT INTO qstat_data (Queue, Que, Run, Hld, Tot) 
                    VALUES (%s, %s, %s, %s, %s)
                ''', (queue, que, run, hld, total_jobs))
                
                # Print the data to confirm it's being parsed correctly
                print(f"Inserting data: Queue={queue}, Que={que}, Run={run}, Hld={hld}, Total_Jobs={total_jobs}")
        
        # Commit the transaction
        conn.commit()
        print("Data inserted successfully.")

    except mysql.connector.Error as e:
        print(f"Database error: {e}")
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

# Main function to run the entire process
def main():
    fetch_qstat_file()  # Fetch the file from the remote server
    parse_and_store_data()  # Parse the file and store the data in the database

if __name__ == "__main__":
    main()
