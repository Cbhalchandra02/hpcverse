import subprocess
import mysql.connector

# Function to fetch qstat output directly via ssh
def fetch_qstat_output():
    remote_server = "root@praganak.iitb.ac.in"
    try:
        # Run qstat -q on remote server and capture output
        result = subprocess.run(
            ["ssh", remote_server, "qstat -q"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        print("Fetched qstat output successfully.")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error fetching qstat output: {e.stderr}")
        return ""

# Function to parse and insert into MariaDB
def parse_and_store_data(qstat_output):
    lines = qstat_output.strip().splitlines()

    # skip header/separator lines
    data_lines = []
    start = False
    for line in lines:
        if line.startswith("-"):
            start = True
            continue
        if start and line.strip():
            if line.strip().startswith("-----"):
                break
            data_lines.append(line)

    try:
        # Connect to MariaDB
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="prg_qstat"
        )
        cursor = conn.cursor()

        # Clear old data
        cursor.execute("DELETE FROM qstat_data")

        # Parse each queue line
        for line in data_lines:
            parts = line.split()
            queue = parts[0]
            run = int(parts[-5])
            que = int(parts[-4])
            hld = 0   # not shown in qstat -q
            tot = run + que

            cursor.execute('''
                INSERT INTO qstat_data (Queue, Que, Run, Hld, Tot)
                VALUES (%s, %s, %s, %s, %s)
            ''', (queue, que, run, hld, tot))

            print(f"Inserting data: Queue={queue}, Que={que}, Run={run}, Hld={hld}, Tot={tot}")

        conn.commit()
        print("Data inserted successfully.")

    except mysql.connector.Error as e:
        print(f"Database error: {e}")
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

def main():
    qstat_output = fetch_qstat_output()
    if qstat_output:
        parse_and_store_data(qstat_output)

if __name__ == "__main__":
    main()
