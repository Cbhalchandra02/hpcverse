import subprocess
import mysql.connector

# Function to fetch the qstat file from the remote server
def fetch_qstat_file():
    # Replace with your remote server details
    remote_server = "root@10.195.20.101:/root/qstat_output.txt"
    local_path = "/home/admin/hpc_utility_site/hn1_qstat/qstat_output.txt"
    
    # Use scp to copy the file from the remote server
    subprocess.run(["scp", remote_server, local_path])

# Function to parse the file and store the data in MariaDB
def parse_and_store_data():
    # Open the local file
    with open("/home/admin/hpc_utility_site/hn1_qstat/qstat_output.txt", "r") as file:
        lines = file.readlines()

    # Connect to MariaDB
    conn = mysql.connector.connect(
        host="localhost", 
        user="root", 
        password="hpcutilitydb", 
        database="hn1_qstat"
    )
    cursor = conn.cursor()

    # Clear existing data before inserting new data
    cursor.execute("DELETE FROM qstat_data")
    
    # Process the lines, skipping the first two lines (header and separator)
    for line in lines[2:]:  # Skip header and separator lines
        fields = line.split("\t")
        
        # Ensure the line has the correct number of fields and is not empty
        if len(fields) == 5:  # Queue, Que, Run, Hld, Tot
            queue = fields[0].strip()
            que = int(fields[1].strip())
            run = int(fields[2].strip())
            hld = int(fields[3].strip())
            total_jobs = int(fields[4].strip())  # Tot column value

            # Print the data to confirm it's being parsed correctly
            print(f"Inserting data: Queue={queue}, Que={que}, Run={run}, Hld={hld}, Total_Jobs={total_jobs}")
            
            # Insert the data into the MariaDB table
            cursor.execute('''
                INSERT INTO qstat_data (Queue, Que, Run, Hld, Tot) 
                VALUES (%s, %s, %s, %s, %s)
            ''', (queue, que, run, hld, total_jobs))
    
    # Commit the transaction to the database
    conn.commit()
    conn.close()

# Main function to run the entire process
def main():
    fetch_qstat_file()  # Fetch the file from the remote server
    parse_and_store_data()  # Parse the file and store the data in the database

if __name__ == "__main__":
    main()
