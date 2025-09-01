#!/usr/bin/env python3
import pandas as pd
import mysql.connector
from mysql.connector import Error
import sys

# ==============================
# Config
# ==============================
CSV_FILE = "/home/admin/hpc_utility_site/param-rudra/sacct_jobs.csv"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",         # change if needed
    "password": "021003",  # change if needed
    "database": "param_db"
}

# ==============================
# DB Insert Functions
# ==============================
def insert_cpu_log(cursor, row):
    try:
        cursor.execute("""
            INSERT INTO cpu_logs (job_date, queue, group_name, user_name, cpu_hours)
            VALUES (%s, %s, %s, %s, %s)
        """, row)
    except Error as e:
        print(f"Error inserting CPU row {row}: {e}")

def insert_gpu_log(cursor, row):
    try:
        cursor.execute("""
            INSERT INTO gpu_logs (job_date, queue, group_name, user_name, gpu_hours)
            VALUES (%s, %s, %s, %s, %s)
        """, row)
    except Error as e:
        print(f"Error inserting GPU row {row}: {e}")

# ==============================
# Main
# ==============================
def main():
    print("Reading CSV file ...")
    try:
        df = pd.read_csv(CSV_FILE, sep="|")
    except FileNotFoundError:
        print(f"CSV file not found: {CSV_FILE}")
        sys.exit(1)

    # Handle missing columns
    required_cols = ["JobID", "User", "Account", "Partition", "Start", "Elapsed", "AllocCPUS", "ReqGRES"]
    for col in required_cols:
        if col not in df.columns:
            df[col] = None

    # Convert Elapsed (DD-HH:MM:SS or HH:MM:SS) → Hours
    def elapsed_to_hours(val):
        try:
            if pd.isna(val):
                return 0.0
            parts = str(val).split("-")
            if len(parts) == 2:  # format DD-HH:MM:SS
                days = int(parts[0])
                h, m, s = map(int, parts[1].split(":"))
                return days*24 + h + m/60 + s/3600
            else:  # format HH:MM:SS
                h, m, s = map(int, parts[0].split(":"))
                return h + m/60 + s/3600
        except Exception:
            return 0.0

    print("Converting Elapsed to WalltimeHours ...")
    df["WalltimeHours"] = df["Elapsed"].apply(elapsed_to_hours)

    print("Calculating CPU_Hours and GPU_Hours ...")
    df["AllocCPUS"] = pd.to_numeric(df["AllocCPUS"], errors="coerce").fillna(0)
    df["CPU_Hours"] = df["WalltimeHours"] * df["AllocCPUS"]

    def extract_gpu_count(val):
        try:
            if pd.isna(val):
                return 0
            if "gpu" in str(val):
                return int("".join(filter(str.isdigit, str(val))))
            return 0
        except Exception:
            return 0

    df["GPU_Count"] = df["ReqGRES"].apply(extract_gpu_count)
    df["GPU_Hours"] = df["WalltimeHours"] * df["GPU_Count"]

    print("Extracting job start date ...")
    df["JobDate"] = pd.to_datetime(df["Start"], errors="coerce").dt.date

    print("Aggregating per (day, queue, group, user) ...")
    summary = df.groupby(
        ["JobDate", "Partition", "Account", "User"], dropna=False
    ).agg(
        {"CPU_Hours": "sum", "GPU_Hours": "sum"}
    ).reset_index()

    cpu_rows = []
    gpu_rows = []

    for _, r in summary.iterrows():
        job_date = r["JobDate"]
        queue = r["Partition"] if pd.notna(r["Partition"]) else "UNKNOWN"
        group = r["Account"] if pd.notna(r["Account"]) else "UNKNOWN"
        user = r["User"] if pd.notna(r["User"]) else "UNKNOWN"

        if r["CPU_Hours"] > 0:
            cpu_rows.append([job_date, queue, group, user, r["CPU_Hours"]])
        if r["GPU_Hours"] > 0:
            gpu_rows.append([job_date, queue, group, user, r["GPU_Hours"]])

    print(f"CPU summary rows: {len(cpu_rows)}")
    print(f"GPU summary rows: {len(gpu_rows)}")

    # ==============================
    # DB Connection
    # ==============================
    print("Connecting to MySQL ...")
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("Connected to MySQL successfully.")

        print("Inserting CPU logs ...")
        for row in cpu_rows:
            insert_cpu_log(cursor, row)

        print("Inserting GPU logs ...")
        for row in gpu_rows:
            insert_gpu_log(cursor, row)

        conn.commit()
        print("All inserts committed successfully.")

        cursor.execute("SELECT COUNT(*) FROM cpu_logs")
        print("Total rows in cpu_logs:", cursor.fetchone()[0])

        cursor.execute("SELECT COUNT(*) FROM gpu_logs")
        print("Total rows in gpu_logs:", cursor.fetchone()[0])

        cursor.close()
        conn.close()
        print("MySQL connection closed.")

    except Error as e:
        print("Error while connecting to MySQL:", e)

    print("=== Script Finished ===")

if __name__ == "__main__":
    main()
