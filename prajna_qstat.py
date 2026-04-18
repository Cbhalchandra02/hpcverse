import mysql.connector
import subprocess
from datetime import datetime

# Fetch SLURM data
def fetch_slurm_data():
    try:
        ssh_cmd = [
            "/usr/bin/ssh",
            "root@prajna.iitb.ac.in",
            "/opt/slurm/bin/squeue -h -o '%P %T'"
        ]

        output = subprocess.check_output(ssh_cmd, text=True)

        stats = {}

        for line in output.strip().splitlines():
            part, state = line.split()

            if part not in stats:
                stats[part] = {"RUNNING": 0, "PENDING": 0}

            if state == "RUNNING":
                stats[part]["RUNNING"] += 1
            elif state == "PENDING":
                stats[part]["PENDING"] += 1

        return stats

    except subprocess.CalledProcessError as e:
        print("Error fetching SLURM data:", e)
        return {}


# Store in MariaDB
def store_slurm_data(stats):
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="pj_qstat"
        )
        cursor = conn.cursor()

        # Clear old data
        cursor.execute("TRUNCATE TABLE slurm_partition_stats")

        timestamp = datetime.now()

        for partition, values in stats.items():
            run = values["RUNNING"]
            hld = values["PENDING"]

            cursor.execute("""
                INSERT INTO slurm_partition_stats 
                (Que, Run, Hld, timestamp)
                VALUES (%s, %s, %s, %s)
            """, (partition, run, hld, timestamp))

            print(f"Inserted: {partition} | RUN={run} | PEND={hld}")

        conn.commit()
        print("All data inserted successfully.")

    except mysql.connector.Error as e:
        print("Database error:", e)

    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


# Main
def main():
    stats = fetch_slurm_data()
    if stats:
        store_slurm_data(stats)


if __name__ == "__main__":
    main()