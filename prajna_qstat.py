import mysql.connector

# Function to read qstat output from local file
def fetch_qstat_output(file_path="/home/admin/hpc_utility_site/prajna_qstat/qstat_data.txt"):
    try:
        with open(file_path, "r") as f:
            data = f.read()
        print("Read qstat output from file successfully.")
        return data
    except FileNotFoundError:
        print(f"Error: File {file_path} not found.")
        return ""

# Function to parse and insert into MariaDB
def parse_and_store_data(qstat_output):
    lines = qstat_output.strip().splitlines()

    # skip header/separator lines
    data_lines = []
    start = False
    for line in lines:
        if line.startswith("-"):  # start after separator
            start = True
            continue
        if start and line.strip():
            if line.strip().startswith("-----"):  # stop at footer if any
                break
            data_lines.append(line)

    try:
        # Connect to MariaDB
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",   # update if needed
            database="pj_qstat"
        )
        cursor = conn.cursor()

        # Clear old data
        cursor.execute("DELETE FROM qstat_data")

        # Parse each queue line
        for line in data_lines:
            parts = line.split()

            # Expect format: Queue  Que  Run  Hld  Tot
            queue = parts[0]
            que   = int(parts[1])
            run   = int(parts[2])
            hld   = int(parts[3])
            tot   = int(parts[4])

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
    qstat_output = fetch_qstat_output("/home/admin/hpc_utility_site/prajna_qstat/qstat_data.txt")
    if qstat_output:
        parse_and_store_data(qstat_output)

if __name__ == "__main__":
    main()
