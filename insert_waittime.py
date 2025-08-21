import os
import mysql.connector
from datetime import datetime
from collections import defaultdict

def format_time(seconds):
    """Convert seconds into a human-readable format."""
    if seconds < 60:
        return f"{seconds:.2f} sec"
    elif seconds < 3600:
        return f"{seconds / 60:.2f} min"
    elif seconds < 86400:
        return f"{seconds / 3600:.2f} hrs"
    else:
        return f"{seconds / 86400:.2f} days"

def save_queue_wait_time_to_db(log_directory, db_name):
    # Establish the database connection
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="021003",
        database=db_name
    )
    cursor = connection.cursor()

    # Clear the table before inserting new data
    cursor.execute("DELETE FROM queue_avg_wt")
    connection.commit()

    queue_wait_times = defaultdict(list)  # Dictionary to track wait times per queue

    for log_file in os.listdir(log_directory):
        file_path = os.path.join(log_directory, log_file)
        if os.path.isfile(file_path):
            with open(file_path, 'r', errors='ignore') as f:  # Handle encoding issues
                logs = f.readlines()
            
            job_times = {}  # Track Q (queued) and S (start) times for each job

            for line in logs:
                fields = line.strip().split(";")
                if len(fields) < 4:
                    continue  # Ensure correct format (timestamp, state, job_id, queue)

                timestamp, state, job_id, queue = fields[0], fields[1], fields[2], fields[3]

                try:
                    log_time = datetime.strptime(timestamp, "%m/%d/%Y %H:%M:%S")
                except ValueError:
                    continue  # Skip invalid timestamps

                # Remove "queue=" if present and trim spaces
                queue = queue.replace("queue=", "").strip()

                if state == "Q":  # Job queued
                    # Store only the **earliest** queue time
                    if job_id not in job_times or log_time < job_times[job_id]["queued_time"]:
                        job_times[job_id] = {"queued_time": log_time, "queue": queue}
                elif state == "S":  # Job started
                    if job_id in job_times and "queued_time" in job_times[job_id]:
                        job_times[job_id]["start_time"] = log_time

            # Compute wait time per queue
            for job_id, times in job_times.items():
                if "queued_time" in times and "start_time" in times:
                    queued_time = times["queued_time"]
                    start_time = times["start_time"]
                    queue = times["queue"]

                    wait_time_seconds = (start_time - queued_time).total_seconds()
                    queue_wait_times[queue].append(wait_time_seconds)

                    # Debugging output
                    # print(f"Job {job_id}: {queue} -> Q: {queued_time}, S: {start_time}, Wait: {wait_time_seconds / 3600:.2f} hrs")

    # Insert queue-wise average wait time into the database
    for queue, wait_times in queue_wait_times.items():
        avg_wait_time_seconds = sum(wait_times) / len(wait_times) if wait_times else 0
        readable_wait_time = format_time(avg_wait_time_seconds)

        cursor.execute("""
            INSERT INTO queue_avg_wt (queue_name, avg_wait_time)
            VALUES (%s, %s)
        """, (queue, readable_wait_time))

        print(f"Queue {queue}: {readable_wait_time}")

    # Commit and close database connection
    connection.commit()
    cursor.close()
    connection.close()
    print(f"Queue wait times saved to {db_name}")

# Example usage:
# save_queue_wait_time_to_db("/home/admin/hpc_utility_site/accounting - spacetimeX", "hn1_wt")
# save_queue_wait_time_to_db("/home/admin/hpc_utility_site/accounting-spacetime2", "st2_wt")
save_queue_wait_time_to_db("/home/admin/hpc_utility_site/accounting-praganak", "prg_wt")