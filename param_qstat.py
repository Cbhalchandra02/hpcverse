import mysql.connector

FILE_PATH = "/home/admin/hpc_utility_site/param_qstat/qstat_data.txt"


def fetch_qstat_output(file_path=FILE_PATH):
    try:
        with open(file_path, "r") as f:
            lines = f.readlines()

        print("Read qstat file successfully.")
        return lines

    except FileNotFoundError:
        print(f"Error: File {file_path} not found.")
        return []


def parse_and_store_data(lines):
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="nsm_qstat"
        )
        cursor = conn.cursor()

        # clear old data
        cursor.execute("DELETE FROM qstat_data")

        data_started = False

        for line in lines:
            line = line.strip()

            # skip header
            if line.startswith("Queue"):
                data_started = True
                continue

            if line.startswith("----") or not line:
                continue

            if data_started:
                parts = line.split()

                if len(parts) != 5:
                    continue

                queue = parts[0]
                que = int(parts[1])
                run = int(parts[2])
                hld = int(parts[3])
                tot = int(parts[4])

                cursor.execute("""
                    INSERT INTO qstat_data (Queue, Que, Run, Hld, Tot)
                    VALUES (%s, %s, %s, %s, %s)
                """, (queue, que, run, hld, tot))

                print(f"Inserted: {queue} | Que={que} Run={run} Tot={tot}")

        conn.commit()
        print("All data inserted successfully.")

    except mysql.connector.Error as e:
        print("Database error:", e)

    finally:
        try:
            if conn.is_connected():
                cursor.close()
                conn.close()
        except:
            pass


def main():
    lines = fetch_qstat_output()
    if lines:
        parse_and_store_data(lines)


if __name__ == "__main__":
    main()


    