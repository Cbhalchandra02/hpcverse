import pandas as pd
import mysql.connector
from datetime import datetime

# =========================
# Helper functions
# =========================

def hms_to_hours(hms):
    """Convert Slurm Elapsed (DD-HH:MM:SS or HH:MM:SS) into hours"""
    if pd.isna(hms) or hms in ("None", "00:00:00"):
        return 0.0
    
    parts = hms.split("-")
    if len(parts) == 2:
        days = int(parts[0])
        hms = parts[1]
    else:
        days = 0
    
    h, m, s = map(int, hms.split(":"))
    return days * 24 + h + m/60 + s/3600

def get_gpus(tres):
    """Extract GPU count from AllocTRES string"""
    if pd.isna(tres):
        return 0
    for part in str(tres).split(","):
        if "gres/gpu" in part:
            return int(part.split("=")[1])
    return 0

def insert_cpu_log(cursor, row):
    """Insert CPU hours into MySQL"""
    cursor.execute("""
        INSERT INTO cpu_logs (
            day_date, queue, group_name, user, cpu_hours
        ) VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE cpu_hours = cpu_hours + VALUES(cpu_hours)
    """, row)

def insert_gpu_log(cursor, row):
    """Insert GPU hours into MySQL"""
    cursor.execute("""
        INSERT INTO gpu_logs (
            day_date, queue, group_name, user, gpu_hours
        ) VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE gpu_hours = gpu_hours + VALUES(gpu_hours)
    """, row)

# =========================
# Main logic
# =========================

def main():
    print("=== Starting Prajna DB Insert Script ===")

    # Load sacct CSV (pipe-delimited)
    print("Loading all_jobs.csv ...")
    df = pd.read_csv("/home/admin/hpc_utility_site/prajna/all_jobs.csv", sep="|")
    print(f"Loaded {len(df)} job records.")

    # Convert elapsed walltime
    print("Converting Elapsed to WalltimeHours ...")
    df["WalltimeHours"] = df["Elapsed"].apply(hms_to_hours)

    # Extract GPUs from AllocTRES
    print("Extracting GPU allocations ...")
    df["GPUs"] = df["AllocTRES"].apply(get_gpus)

    # CPU/GPU hours
    print("Calculating CPU_Hours and GPU_Hours ...")
    df["CPU_Hours"] = df["NCPUS"] * df["WalltimeHours"]
    df["GPU_Hours"] = df["GPUs"] * df["WalltimeHours"]

    # Add "day_date" from Start column
    print("Extracting job start date ...")
    df["day_date"] = pd.to_datetime(df["Start"], errors="coerce").dt.date

    # Per-(user, group, day, queue) totals
    print("Aggregating per (day, queue, group, user) ...")
    cpu_summary = (
        df.groupby(["day_date", "Partition", "Group", "User"])[["CPU_Hours"]]
        .sum()
        .reset_index()
    )

    gpu_summary = (
        df.groupby(["day_date", "Partition", "Group", "User"])[["GPU_Hours"]]
        .sum()
        .reset_index()
    )

    print(f"CPU summary rows: {len(cpu_summary)}")
    print(f"GPU summary rows: {len(gpu_summary)}")

    # Connect to MySQL
    connection = None
    cursor = None
    try:
        print("Connecting to MySQL ...")
        connection = mysql.connector.connect(
            user="root",          # Your DB username
            password="021003",    # Your DB password
            host="localhost",
            database="prajna_db"  # Your DB name
        )
        cursor = connection.cursor()
        print("Connected to MySQL successfully.")

        # Insert CPU logs
        print("Inserting CPU logs ...")
        for _, row in cpu_summary.iterrows():
            if float(row["CPU_Hours"]) <= 0:
                continue
            db_row = [
                row["day_date"].strftime("%Y-%m-%d") if pd.notna(row["day_date"]) else "0000-00-00",
                row["Partition"],   # queue
                row["Group"],
                row["User"],
                float(row["CPU_Hours"])
            ]
            try:
                insert_cpu_log(cursor, db_row)
                print(f"Inserted CPU log: {db_row}")
            except Exception as e:
                print(f"Error inserting CPU row {db_row}: {e}")

        # Insert GPU logs
        print("Inserting GPU logs ...")
        for _, row in gpu_summary.iterrows():
            if float(row["GPU_Hours"]) <= 0:
                continue
            db_row = [
                row["day_date"].strftime("%Y-%m-%d") if pd.notna(row["day_date"]) else "0000-00-00",
                row["Partition"],   # queue
                row["Group"],
                row["User"],
                float(row["GPU_Hours"])
            ]
            try:
                insert_gpu_log(cursor, db_row)
                print(f"Inserted GPU log: {db_row}")
            except Exception as e:
                print(f"Error inserting GPU row {db_row}: {e}")

        connection.commit()
        print("All inserts committed successfully.")

        # Debugging counts
        cursor.execute("SELECT COUNT(*) FROM cpu_logs")
        cpu_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM gpu_logs")
        gpu_count = cursor.fetchone()[0]

        print(f"Total rows in cpu_logs: {cpu_count}")
        print(f"Total rows in gpu_logs: {gpu_count}")

    except mysql.connector.Error as e:
        print(f"Error connecting to MySQL: {e}")
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
        print("MySQL connection closed.")

    print("=== Script Finished ===")

if __name__ == "__main__":
    main()
