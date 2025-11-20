#!/bin/bash

CPU_THRESHOLD=20
LOCAL_BASE_DIR="./logs"

mkdir -p "$LOCAL_BASE_DIR"

run_check() {
    local NODE="$1"

    DATE_HOUR=$(date +"%Y-%m-%d_%H")
    LOCAL_LOG_DIR="$LOCAL_BASE_DIR/$DATE_HOUR"
    mkdir -p "$LOCAL_LOG_DIR"

    LOCAL_LOGFILE="$LOCAL_LOG_DIR/${NODE}.log"

    echo "[INFO] Checking $NODE ..."

    # Correct double SSH
    ssh prajna "
        ssh $NODE ps -eo user:40,pid,pcpu,comm,args --sort=-pcpu
    " 2>/dev/null | awk -v th="$CPU_THRESHOLD" '
        NR>1 {
            user=$1
            pid=$2
            cpu=$3
            cmd=$4

            # Collect full command-line arguments
            args=""
            for (i=5; i<=NF; i++) args = args $i " "

            # Detect python or CPU over threshold
            if (cmd == "python" || cmd == "python3" || cpu > th)
                print user "|" pid "|" cpu "|" cmd "|" args
        }
    ' | while IFS="|" read USER PID CPU CMD ARGS; do

        # Correct SLURM mapping lookup using double ssh
        SJOB=$(ssh prajna "
            ssh $NODE scontrol listpids $PID 2>/dev/null
        " | awk '{print $1}')

        [[ -z "$SJOB" ]] && SJOB="N/A"

        {
            echo "--------------------------------------------------"
            echo "$(date +"%Y-%m-%d %H:%M:%S") ALERT on '$NODE'"
            echo "USER: $USER"
            echo "PID : $PID"
            echo "CPU : ${CPU}%"
            echo "CMD : $CMD $ARGS"
            echo "SLURM JobID: $SJOB"
            echo "--------------------------------------------------"
        } >> "$LOCAL_LOGFILE"
    done

    echo "[INFO] Completed: $NODE → $LOCAL_LOGFILE"
}

echo "[INFO] PRAJNA HPC: Local Login Node Monitoring"
echo "--------------------------------------------------"

run_check login1
run_check login2

echo "[INFO] All logs saved under: ./logs/YYYY-MM-DD_HH/"
