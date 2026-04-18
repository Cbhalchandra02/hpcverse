from flask import Flask, render_template, request, jsonify
import mysql.connector
from datetime import datetime, timedelta
from flask import send_from_directory

app = Flask(__name__, static_url_path='/st2manuals')

# Function to fetch data for the charts
def get_group_data(database_name, table_name, is_cpu=True):
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='021003',
        database=database_name
    )
    cursor = conn.cursor(dictionary=True)

    # Select CPU or GPU usage based on the is_cpu flag
    if is_cpu:
        query = f"""
        SELECT group_name AS groupname, SUM(cpu_hours) AS total_cpu_hours
        FROM {table_name}
        WHERE day_date BETWEEN DATE_SUB(CURDATE(), INTERVAL 7 DAY) AND CURDATE()
        GROUP BY group_name
        ORDER BY total_cpu_hours DESC
        LIMIT 5
        """
    else:
        query = f"""
        SELECT group_name AS groupname, SUM(gpu_hours) AS total_gpu_hours
        FROM {table_name}
        WHERE day_date BETWEEN DATE_SUB(CURDATE(), INTERVAL 7 DAY) AND CURDATE()
        GROUP BY group_name
        ORDER BY total_gpu_hours DESC
        LIMIT 5
        """



    cursor.execute(query)
    data = cursor.fetchall()
    conn.close()

    # Convert data into dictionary format for charting
    group_data = {row['groupname']: row['total_cpu_hours'] if is_cpu else row['total_gpu_hours'] for row in data}
    return group_data

def get_empty_group_data():
    return {}  # Returns an empty dictionary

# Function to fetch data for qstat charts
def get_data_from_db(database_name, table_name):
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='021003',
        database=database_name
    )
    cursor = conn.cursor(dictionary=True)

    query = f"SELECT * FROM {table_name}"
    cursor.execute(query)
    data = cursor.fetchall()
    conn.close()

    queue = []
    que_values = []
    run_values = []
    hld_values = []

    for row in data:
        queue.append(row['Queue'])
        que_values.append(row['Que'])
        run_values.append(row['Run'])
        hld_values.append(row['Hld'])

    return queue, que_values, run_values, hld_values

# Function to create a grouped bar chart from qstat data (for Que, Run, Hld)
def create_grouped_bar_chart(labels, que_values, run_values, hld_values):
    chart = {
        'type': 'bar',
        'data': {
            'labels': labels,
            'datasets': [
                {
                    'label': 'Queued',
                    'data': que_values,
                    'backgroundColor': 'rgba(75, 192, 192, 0.6)',
                    'borderColor': 'rgba(75, 192, 192, 1)',
                    'borderWidth': 1
                },
                {
                    'label': 'Running',
                    'data': run_values,
                    'backgroundColor': 'rgba(153, 102, 255, 0.6)',
                    'borderColor': 'rgba(153, 102, 255, 1)',
                    'borderWidth': 1
                },
                {
                    'label': 'On Hold',
                    'data': hld_values,
                    'backgroundColor': 'rgba(255, 159, 64, 0.6)',
                    'borderColor': 'rgba(255, 159, 64, 1)',
                    'borderWidth': 1
                }
            ]
        },
        'options': {
            'scales': {
                'x': {
                    'stacked': False
                },
                'y': {
                    'beginAtZero': True,
                    'stacked': False
                }
            },
            'responsive': True
        }
    }
    return chart

def create_empty_grouped_bar_chart():
    chart = {
        'type': 'bar',
        'data': {
            'labels': [],  # No labels
            'datasets': [
                {
                    'label': 'Queued',
                    'data': [],  # Empty data
                    'backgroundColor': 'rgba(75, 192, 192, 0.6)',
                    'borderColor': 'rgba(75, 192, 192, 1)',
                    'borderWidth': 1
                },
                {
                    'label': 'Running',
                    'data': [],  # Empty data
                    'backgroundColor': 'rgba(153, 102, 255, 0.6)',
                    'borderColor': 'rgba(153, 102, 255, 1)',
                    'borderWidth': 1
                },
                {
                    'label': 'On Hold',
                    'data': [],  # Empty data
                    'backgroundColor': 'rgba(255, 159, 64, 0.6)',
                    'borderColor': 'rgba(255, 159, 64, 1)',
                    'borderWidth': 1
                }
            ]
        },
        'options': {
            'scales': {
                'x': {
                    'stacked': False
                },
                'y': {
                    'beginAtZero': True,
                    'stacked': False
                }
            },
            'responsive': True
        }
    }
    return chart

# Function to create a single bar chart (for users)
def create_single_bar_chart(labels, values, title):
    chart = {
        'type': 'bar',
        'data': {
            'labels': labels,
            'datasets': [{
                'label': title,
                'data': values,
                'backgroundColor': 'rgba(54, 162, 235, 0.6)',
                'borderColor': 'rgba(54, 162, 235, 1)',
                'borderWidth': 1
            }]
        },
        'options': {
            'scales': {
                'y': {
                    'beginAtZero': True
                }
            },
            'responsive': True
        }
    }
    return chart

def create_empty_single_bar_chart():
    chart = {
        'type': 'bar',
        'data': {
            'labels': [],  # No labels
            'datasets': [{
                'label': '',
                'data': [],  # Empty data
                'backgroundColor': 'rgba(54, 162, 235, 0.6)',
                'borderColor': 'rgba(54, 162, 235, 1)',
                'borderWidth': 1
            }]
        },
        'options': {
            'scales': {
                'y': {
                    'beginAtZero': True
                }
            },
            'responsive': True
        }
    }
    return chart


# Function to get total running jobs for both SpaceTime-X and SpaceTime-2
def get_total_running_jobs(database_name, table_name):
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='021003',
        database=database_name
    )
    cursor = conn.cursor(dictionary=True)

    query = f"""
        SELECT SUM(Tot) AS total_running_jobs FROM {table_name}
    """
    
    cursor.execute(query)
    result = cursor.fetchone()
    conn.close()

    #print(result)  # Add this to inspect the result

    return result['total_running_jobs'] if result and 'total_running_jobs' in result else 0


def get_empty_total_running_jobs():
    return 0  # Returns 0 for total running jobs


# Function to fetch average wait time from queue_avg_wt table
def get_avg_wait_times(db_name):
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="021003",
        database=db_name
    )
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT queue_name, avg_wait_time FROM queue_avg_wt")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


def get_cpu_hours_data_from_db():
    # Database connection details
    host = 'localhost'
    user = 'root'
    password = '021003'
    database = 'hn1_db'
    
    # Connect to the MySQL database
    conn = mysql.connector.connect(host=host, user=user, password=password, database=database)
    cursor = conn.cursor()

    # Define time frames (relative to the current date)
    def get_time_frame_dates(time_frame):
        today = datetime.today()
        
        if time_frame == 'last_week':
            start_date = today - timedelta(weeks=1)
        elif time_frame == 'last_month':
            start_date = today - timedelta(weeks=4)
        elif time_frame == 'last_6_months':
            start_date = today - timedelta(weeks=26)
        elif time_frame == 'last_year':
            start_date = today - timedelta(weeks=52)
        elif time_frame == 'last_3_years':
            start_date = today - timedelta(weeks=156)
        elif time_frame == 'last_5_years':
            start_date = today - timedelta(weeks=260)
        elif time_frame == 'all_time':
            start_date = None  # For all time, no date restriction
        
        return start_date

    # Fetch the sum of cpu_hours based on time frame
    def get_cpu_hours(user, group, time_frame):
        start_date = get_time_frame_dates(time_frame)
        
        # Prepare the SQL query
        if start_date:
            query = f"""
            SELECT SUM(cpu_hours) 
            FROM cpu_logs
            WHERE user = %s AND group_name = %s AND day_date >= %s;
            """
            cursor.execute(query, (user, group, start_date))
        else:
            query = f"""
            SELECT SUM(cpu_hours) 
            FROM cpu_logs
            WHERE user = %s AND group_name = %s;
            """
            cursor.execute(query, (user, group))
        
        # Fetch the result
        result = cursor.fetchone()
        return result[0] if result[0] is not None else 0

    # Function to get unique users and groups from the database
    def get_unique_users_and_groups():
        cursor.execute("SELECT DISTINCT user, group_name FROM cpu_logs;")
        return cursor.fetchall()

    # Function to store the cpu_hours for each user-group pair and time frame
    def fetch_cpu_hours_data():
        unique_users_groups = get_unique_users_and_groups()
        cpu_hours_data = {}  # Dictionary to store CPU hours data
        
        for user, group in unique_users_groups:
            cpu_hours_data[(user, group)] = {}
            time_frames = ['last_week', 'last_month', 'last_6_months', 'last_year', 'last_3_years', 'last_5_years' , 'all_time']
            for time_frame in time_frames:
                cpu_hours = get_cpu_hours(user, group, time_frame)
                cpu_hours_data[(user, group)][time_frame] = cpu_hours
        
        return cpu_hours_data

    # Run the function to get the CPU hours data
    cpu_hours_data = fetch_cpu_hours_data()

    # Close the cursor and connection
    cursor.close()
    conn.close()

    # Return the data
    return cpu_hours_data

# Example usage
cpu_hours_data = get_cpu_hours_data_from_db()

# Route for the home page
@app.route('/')
def index():
    # Fetching data for qstat charts (Que, Run, Hld) for hn1_qstat
    hn1_queues, hn1_que_values, hn1_run_values, hn1_hld_values = get_data_from_db('hn1_qstat', 'qstat_data')

    # Fetching data for qstat charts (Que, Run, Hld) for st2_qstat and praganak
    st2_queues, st2_que_values, st2_run_values, st2_hld_values = get_data_from_db('st2_qstat', 'qstat_data')

    prg_queues, prg_que_values, prg_run_values, prg_hld_values = get_data_from_db('prg_qstat', 'qstat_data')

    pj_queues, pj_que_values, pj_run_values, pj_hld_values = get_data_from_db('pj_qstat', 'slurm_partition_stats')

    nsm_queues, nsm_que_values, nsm_run_values, nsm_hld_values = get_data_from_db('nsm_qstat', 'qstat_data')


    # Create grouped bar charts for hn1_qstat and st2_qstat data and praganak
    chart_hn1_qstat = create_grouped_bar_chart(hn1_queues, hn1_que_values, hn1_run_values, hn1_hld_values)
    
    chart_st2_qstat = create_grouped_bar_chart(st2_queues, st2_que_values, st2_run_values, st2_hld_values)

    chart_prg_qstat = create_grouped_bar_chart(prg_queues, prg_que_values, prg_run_values, prg_hld_values)

    chart_prajna_qstat = create_grouped_bar_chart(pj_queues, pj_que_values, pj_run_values, pj_hld_values)

    chart_param_qstat = create_grouped_bar_chart(nsm_queues, nsm_que_values, nsm_run_values, nsm_hld_values)

    # Fetch other data as before (CPU, GPU, etc.)
    hn1_data = get_group_data('hn1_db', 'cpu_logs', is_cpu=True)

    st2_cpu_data = get_group_data('st2_db', 'cpu_logs', is_cpu=True)
    st2_gpu_data = get_group_data('st2_db', 'gpu_logs', is_cpu=False)

    prg_cpu_data = get_group_data('prg_db', 'cpu_logs', is_cpu=True)
    prg_gpu_data = get_group_data('prg_db', 'gpu_logs', is_cpu=False)

    pj_cpu_data = get_group_data('prajna_db', 'cpu_logs', is_cpu=True)
    pj_gpu_data = get_group_data('prajna_db', 'gpu_logs', is_cpu=False)

    param_cpu_data = get_group_data('param_db', 'cpu_logs', is_cpu=True)
    param_gpu_data = get_group_data('param_db', 'gpu_logs', is_cpu=False)
    

    # Create single bar charts for the other datasets
    chart_hn1 = create_single_bar_chart(list(hn1_data.keys()), list(hn1_data.values()), "HN1 CPU Usage")

    chart_st2_cpu = create_single_bar_chart(list(st2_cpu_data.keys()), list(st2_cpu_data.values()), "CPU Usage (in hrs)")
    chart_st2_gpu = create_single_bar_chart(list(st2_gpu_data.keys()), list(st2_gpu_data.values()), "GPU Usage (in hrs)")

    chart_prg_cpu = create_single_bar_chart(list(prg_cpu_data.keys()), list(prg_cpu_data.values()), "CPU Usage (in hrs)")
    chart_prg_gpu = create_single_bar_chart(list(prg_gpu_data.keys()), list(prg_gpu_data.values()), "GPU Usage (in hrs)")

    chart_prajna_cpu = create_single_bar_chart(list(pj_cpu_data.keys()), list(pj_cpu_data.values()), "CPU Usage (in hrs)")
    chart_prajna_gpu = create_single_bar_chart(list(pj_gpu_data.keys()), list(pj_gpu_data.values()), "GPU Usage (in hrs)")

    chart_param_cpu = create_single_bar_chart(list(param_cpu_data.keys()), list(param_cpu_data.values()), "CPU Usage (in hrs)")
    chart_param_gpu = create_single_bar_chart(list(param_gpu_data.keys()), list(param_gpu_data.values()), "GPU Usage (in hrs)")

        # Rendering the template with the data
    return render_template(
        'index.html',
        chart_hn1_qstat=chart_hn1_qstat,

        chart_st2_qstat=chart_st2_qstat,

        chart_prg_qstat=chart_prg_qstat,

        chart_prajna_qstat=chart_prajna_qstat,

        chart_param_qstat=chart_param_qstat,

        chart_hn1=chart_hn1,

        chart_st2_cpu=chart_st2_cpu,
        chart_st2_gpu=chart_st2_gpu,

        chart_prajna_cpu=chart_prajna_cpu,
        chart_prajna_gpu=chart_prajna_gpu,

        chart_prg_cpu=chart_prg_cpu,
        chart_prg_gpu=chart_prg_gpu,

        chart_param_cpu=chart_param_cpu,
        chart_param_gpu=chart_param_gpu

    )


@app.route('/dashboard2')
def dashboard2():
    # Ensure cpu_hours_data is defined or obtained from your application logic
    cpu_hours_data = get_cpu_hours_data_from_db()  # Replace with actual function to get the data
    return render_template('dashboard2.html', cpu_hours_data=cpu_hours_data)

# Database connection
db_config = {
    'user': 'root',
    'password': '021003',
    'host': 'localhost',
    'database': 'st2_db'
}

# dashboard3: Show top 5 users and search bar
@app.route('/spacetime2')
def spacetime2():
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    
    st2_cpu_data = get_group_data('st2_db', 'cpu_logs', is_cpu=True)
    st2_gpu_data = get_group_data('st2_db', 'gpu_logs', is_cpu=False)

    st2_total_jobs = get_total_running_jobs('st2_qstat', 'qstat_data')

    chart_st2_cpu = create_single_bar_chart(list(st2_cpu_data.keys()), list(st2_cpu_data.values()), "CPU Usage (in hrs)")
    chart_st2_gpu = create_single_bar_chart(list(st2_gpu_data.keys()), list(st2_gpu_data.values()), "GPU Usage (in hrs)")

    # Fetch average wait time for st2_wt
    space_time_2 = get_avg_wait_times("st2_wt")  # Fetch queue data for SpaceTime-2
    len_2 = len(space_time_2)
    max_length = len_2
    print("Max length:", max_length)
    
    cursor.close()
    conn.close()
    return render_template('spacetime2.html', chart_st2_cpu=chart_st2_cpu, chart_st2_gpu=chart_st2_gpu, st2_total_jobs=st2_total_jobs,space_time_2=space_time_2, max_length=max_length,)

# Search suggestion for faculty name
@app.route('/get_faculty_names', methods=['GET'])
def get_faculty_names():
    query = request.args.get('query', '')
    connection = mysql.connector.connect(**db_config)
    cursor = connection.cursor()
    
    # Use a LIKE clause to enable partial matches for suggestions
    cursor.execute("SELECT faculty_name FROM fac_name WHERE faculty_name LIKE %s LIMIT 10", (f"%{query}%",))
    faculty_names = cursor.fetchall()
    connection.close()
    
    # Return faculty names as a JSON list
    return jsonify([name[0] for name in faculty_names])

# Search suggestion for faculty name in Praganak DB
@app.route('/get_prg_faculty_names', methods=['GET'])
def get_prg_faculty_names():
    query = request.args.get('query', '')
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="prg_db"   # explicitly use prg_db
        )
        cursor = connection.cursor()

        cursor.execute(
            "SELECT faculty_name FROM fac_name WHERE faculty_name LIKE %s LIMIT 10",
            (f"%{query}%",)
        )
        faculty_names = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Database error (Praganak): {err}")
        return jsonify([])
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return jsonify([name[0] for name in faculty_names])

@app.route('/prajna_fac', methods=['GET'])
def prajna_fac():
    query = request.args.get('query', '')
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="prajna_db"   # explicitly use prajna_db
        )
        cursor = connection.cursor()

        cursor.execute(
            "SELECT faculty_name FROM fac_name WHERE faculty_name LIKE %s LIMIT 10",
            (f"%{query}%",)
        )
        faculty_names = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Database error (Prajna): {err}")
        return jsonify([])
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return jsonify([name[0] for name in faculty_names])

@app.route('/nsm_fac_names', methods=['GET'])
def nsm_fac_names():
    query = request.args.get('query', '')
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="021003",
            database="param_db"   # explicitly use param_db
        )
        cursor = connection.cursor()

        cursor.execute(
            "SELECT faculty_name FROM fac_name WHERE faculty_name LIKE %s LIMIT 10",
            (f"%{query}%",)
        )
        faculty_names = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Database error (Param): {err}")
        return jsonify([])
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return jsonify([name[0] for name in faculty_names])


# Results page: Show faculty CPU usage over different time periods
from flask import request
from datetime import datetime, timedelta

@app.route('/results/<faculty_name>')
def results(faculty_name):
    time_frame = request.args.get('time_frame', 'all_time')

    now = datetime.now()
    time_periods = {
        "last_week": (now - timedelta(days=7), now),
        "last_month": (now - timedelta(days=30), now),
        "last_3_months": (now - timedelta(days=90), now),
        "last_6_months": (now - timedelta(days=180), now),
        "last_year": (now - timedelta(days=365), now),
        "last_3_years": (now - timedelta(days=365 * 3), now),
        "last_5_years": (now - timedelta(days=365 * 5), now),
        "all_time": (datetime.min, now),
    }

    start_date, end_date = time_periods.get(time_frame, (datetime.min, now))

    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)

    # Fetch group_name for the given faculty_name
    cursor.execute("SELECT group_name FROM fac_name WHERE faculty_name = %s", (faculty_name,))
    group = cursor.fetchone()
    if not group:
        cursor.close()
        conn.close()
        return f"No group found for faculty name '{faculty_name}'.", 404
    group_name = group['group_name']

    # Query CPU usage data for the selected time frame (grouping by user)
    cursor.execute("""
        SELECT user, SUM(cpu_hours) AS total_hours 
        FROM cpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    cpu_data = cursor.fetchall()

    # Query GPU usage data for the selected time frame (grouping by user)
    cursor.execute("""
        SELECT user, SUM(gpu_hours) AS total_hours 
        FROM gpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    gpu_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'results.html',
        faculty_name=faculty_name,
        group_name=group_name,  # Now passing group_name to the template
        time_frame=time_frame.replace("_", " ").title(),
        results={'CPU': cpu_data, 'GPU': gpu_data}
    )

@app.route('/applicationst2')
def applicationst2():
    return render_template('applicationst2.html')

@app.route('/platformst2') 
def platformst2():
    return render_template('platformst2.html')

@app.route('/tncst2')
def tncst2():
    return render_template('tncst2.html')

@app.route('/quespolicyst2')
def quespolicyst2():
    return render_template('quespolicyst2.html')

@app.route('/contacts')
def contacts():
    return render_template('contacts.html')

@app.route('/st2manuals')
def st2manuals():
    return render_template('st2manuals.html')

@app.route('/manuals/<filename>')
def manuals(filename):
    manual_path = "/home/yash-pc/Desktop/my_spacetime_pro/manuals"
    return send_from_directory(manual_path, filename)

@app.route('/our-team')
def our_team():
    team_members = [
        {"name": "Prof. Shivasubramanian Gopalakrishnan", "role": "Head, Computer Centre", "phone": "+91-22-2576-7524", "email": "head.cc@iitb.ac.in", "image": "sgopal.jpg"},
        {"name": "Prof. R B Sunoj", "role": "Convener, HPC Committee", "phone": "+91-22-2576-7173", "email": "sunoj@chem.iitb.ac.in", "image": "sunoj.jpg"},
        {"name": "Prof. Ashutosh Mahajan", "role": "Committee Member", "phone": "+91-22-2576-9418", "email": "amahajan@iitb.ac.in", "image": "mahajan.jpg"},
        {"name": "Prof. Ateeque Malani", "role": "Committee Member", "phone": "+91-22-2576-7205", "email": "malani@che.iitb.ac.in", "image": "malani.jpg"},
        {"name": "Dr. Jyotiprasad Maharana", "role": "Sr Technical Officer", "phone": "+91-22-2576-7753", "email": "jyoti@iitb.ac.in", "image": "maharana.jpg"},
        {"name": "Trirag Chowdhury", "role": "System Administrator", "phone": "+91-22-2159-6474", "email": "trirag.chowdhury@iitb.ac.in", "image": "trirag.jpg"},
        {"name": "Akhilesh Dubey", "role": "Technical Superintendent", "phone": "+91-22-2159-3883", "email": "akhileshd@iitb.ac.in", "image": "akhilesh.jpg"},
        {"name": "Sarthak Gaikwad", "role": "Sr. Project Tech. Assistant", "phone": "+91-22-2576-2678", "email": "30006141@iitb.ac.in", "image": "sarthak.jpg"},
        {"name": "Bhalchandra Chaudhari", "role": "Project Tech. Assistant", "phone": "+91-22-2576-2678", "email": "30006150@iitb.ac.in", "image": "bhalchandra.jpg"}
    ]

         #   {"name": "Prof. Prabhu Ramachandran", "role": "Committee Member", "phone": "+91-22-2576-7750", "email": "prabhu@iitb.ac.in", "image": "prabhu.jpg"},

    return render_template('team.html', team_members=team_members)

@app.route('/praganak')
def praganak():
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    
    prg_cpu_data = get_group_data('prg_db', 'cpu_logs', is_cpu=True)
    prg_gpu_data = get_group_data('prg_db', 'gpu_logs', is_cpu=False)

    prg_total_jobs = get_total_running_jobs('prg_qstat', 'qstat_data')

    chart_prg_cpu = create_single_bar_chart(list(prg_cpu_data.keys()), list(prg_cpu_data.values()), "CPU Usage (in hrs)")
    chart_prg_gpu = create_single_bar_chart(list(prg_gpu_data.keys()), list(prg_gpu_data.values()), "GPU Usage (in hrs)")

    # Fetch average wait time for prg_wt
    praganak = get_avg_wait_times("prg_wt")  # Fetch queue data for Praganak
    len_2 = len(praganak)
    max_length = len_2
    print("Max length:", max_length)
    
    cursor.close()
    conn.close()
    return render_template('praganak.html', chart_prg_cpu=chart_prg_cpu, chart_prg_gpu=chart_prg_gpu, prg_total_jobs=prg_total_jobs,praganak=praganak, max_length=max_length,)

@app.route('/prg_results/<faculty_name>')
def prg_results(faculty_name):
    time_frame = request.args.get('time_frame', 'all_time')

    now = datetime.now()
    time_periods = {
        "last_week": (now - timedelta(days=7), now),
        "last_month": (now - timedelta(days=30), now),
        "last_3_months": (now - timedelta(days=90), now),
        "last_6_months": (now - timedelta(days=180), now),
        "last_year": (now - timedelta(days=365), now),
        "last_3_years": (now - timedelta(days=365 * 3), now),
        "last_5_years": (now - timedelta(days=365 * 5), now),
        "all_time": (datetime.min, now),
    }

    start_date, end_date = time_periods.get(time_frame, (datetime.min, now))

    # 🔥 Explicitly connect to prg_db
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="021003",
        database="prg_db"
    )
    cursor = conn.cursor(dictionary=True)

    # 🔥 Case-insensitive + trimmed faculty name match
    cursor.execute("""
        SELECT group_name FROM fac_name 
        WHERE TRIM(LOWER(faculty_name)) = TRIM(LOWER(%s))
    """, (faculty_name,))
    group = cursor.fetchone()

    if not group:
        cursor.close()
        conn.close()
        return f"No group found for faculty name '{faculty_name}'.", 404

    group_name = group['group_name']

    # CPU usage
    cursor.execute("""
        SELECT user, SUM(cpu_hours) AS total_hours 
        FROM cpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    cpu_data = cursor.fetchall()

    # GPU usage
    cursor.execute("""
        SELECT user, SUM(gpu_hours) AS total_hours 
        FROM gpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    gpu_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
    'prg_results.html',
    faculty_name=faculty_name,
    group_name=group_name,
    time_frame=time_frame.replace("_", " ").title(),
    results={'CPU': cpu_data, 'GPU': gpu_data}   # 🔥 changed key name
)


@app.route('/prajna_results/<faculty_name>')
def prajna_results(faculty_name):
    time_frame = request.args.get('time_frame', 'all_time')

    now = datetime.now()
    time_periods = {
        "last_week": (now - timedelta(days=7), now),
        "last_month": (now - timedelta(days=30), now),
        "last_3_months": (now - timedelta(days=90), now),
        "last_6_months": (now - timedelta(days=180), now),
        "last_year": (now - timedelta(days=365), now),
        "last_3_years": (now - timedelta(days=365 * 3), now),
        "last_5_years": (now - timedelta(days=365 * 5), now),
        "all_time": (datetime.min, now),
    }

    start_date, end_date = time_periods.get(time_frame, (datetime.min, now))

    # 🔥 Explicitly connect to prajna_db
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="021003",
        database="prajna_db"
    )
    cursor = conn.cursor(dictionary=True)

    # 🔥 Case-insensitive + trimmed faculty name match
    cursor.execute("""
        SELECT group_name FROM fac_name 
        WHERE TRIM(LOWER(faculty_name)) = TRIM(LOWER(%s))
    """, (faculty_name,))
    group = cursor.fetchone()

    if not group:
        cursor.close()
        conn.close()
        return f"No group found for faculty name '{faculty_name}'.", 404

    group_name = group['group_name']

    # CPU usage
    cursor.execute("""
        SELECT user, SUM(cpu_hours) AS total_hours 
        FROM cpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    cpu_data = cursor.fetchall()

    # GPU usage
    cursor.execute("""
        SELECT user, SUM(gpu_hours) AS total_hours 
        FROM gpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    gpu_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'prajna_results.html',
        faculty_name=faculty_name,
        group_name=group_name,
        time_frame=time_frame.replace("_", " ").title(),
        results={'CPU': cpu_data, 'GPU': gpu_data}
    )

@app.route("/param-rudra-results/<faculty_name>")
def param_rudra_results(faculty_name):
    time_frame = request.args.get('time_frame', 'all_time')

    now = datetime.now()
    time_periods = {
        "last_week": (now - timedelta(days=7), now),
        "last_month": (now - timedelta(days=30), now),
        "last_3_months": (now - timedelta(days=90), now),
        "last_6_months": (now - timedelta(days=180), now),
        "last_year": (now - timedelta(days=365), now),
        "last_3_years": (now - timedelta(days=365 * 3), now),
        "last_5_years": (now - timedelta(days=365 * 5), now),
        "all_time": (datetime.min, now),
    }

    start_date, end_date = time_periods.get(time_frame, (datetime.min, now))

    # 🔥 Explicitly connect to prajna_db
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="021003",
        database="param_db"
    )
    cursor = conn.cursor(dictionary=True)

    # 🔥 Case-insensitive + trimmed faculty name match
    cursor.execute("""
        SELECT group_name FROM fac_name 
        WHERE TRIM(LOWER(faculty_name)) = TRIM(LOWER(%s))
    """, (faculty_name,))
    group = cursor.fetchone()

    if not group:
        cursor.close()
        conn.close()
        return f"No group found for faculty name '{faculty_name}'.", 404

    group_name = group['group_name']

    # CPU usage
    cursor.execute("""
        SELECT user, SUM(cpu_hours) AS total_hours 
        FROM cpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    cpu_data = cursor.fetchall()

    # GPU usage
    cursor.execute("""
        SELECT user, SUM(gpu_hours) AS total_hours 
        FROM gpu_logs 
        WHERE group_name = %s 
        AND day_date BETWEEN %s AND %s 
        GROUP BY user;
    """, (group_name, start_date, end_date))
    gpu_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "param-rudra-results.html",
        faculty_name=faculty_name,
        group_name=group_name,
        time_frame=time_frame.replace("_", " ").title(),
        results={'CPU': cpu_data, 'GPU': gpu_data}
    )

@app.route('/prajna')
def prajna():
    # Connect to database
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    
    # Fetch CPU and GPU data for Prajna
    prj_cpu_data = get_group_data('prajna_db', 'cpu_logs', is_cpu=True)
    prj_gpu_data = get_group_data('prajna_db', 'gpu_logs', is_cpu=False)

    # Fetch total running jobs for Prajna (from pj_qstat)
    prj_total_jobs = get_total_running_jobs('pj_qstat', 'slurm_partition_stats')

    # Create charts from the fetched data
    chart_prajna_cpu = create_single_bar_chart(
        list(prj_cpu_data.keys()), 
        list(prj_cpu_data.values()), 
        "CPU Usage (in hrs)"
    )

    chart_prajna_gpu = create_single_bar_chart(
        list(prj_gpu_data.keys()), 
        list(prj_gpu_data.values()), 
        "GPU Usage (in hrs)"
    )

    # Fetch average wait time for Prajna queue
    prajna_data = get_avg_wait_times("prajna_wt")  
    max_length = len(prajna_data)

    # Close DB connection
    cursor.close()
    conn.close()

    # Pass the **correct chart variables** to the template
    return render_template(
        'prajna.html',
        chart_prajna_cpu=chart_prajna_cpu,  # was chart_prj_cpu before
        chart_prajna_gpu=chart_prajna_gpu,  # was chart_prj_gpu before
        prj_total_jobs=prj_total_jobs,
        prajna=prajna_data,
        max_length=max_length
    )

@app.route('/param-rudra')
def param_rudra():
    # Connect to database
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor(dictionary=True)
    
    # Fetch CPU and GPU data for Prajna
    param_cpu_data = get_group_data('param_db', 'cpu_logs', is_cpu=True)
    param_gpu_data = get_group_data('param_db', 'gpu_logs', is_cpu=False)

    # Fetch total running jobs for Prajna (from nsm_qstat)
    param_total_jobs = get_total_running_jobs('nsm_qstat', 'qstat_data')

    # Create charts from the fetched data
    chart_param_cpu = create_single_bar_chart(
        list(param_cpu_data.keys()), 
        list(param_cpu_data.values()), 
        "CPU Usage (in hrs)"
    )

    chart_param_gpu = create_single_bar_chart(
        list(param_gpu_data.keys()), 
        list(param_gpu_data.values()), 
        "GPU Usage (in hrs)"
    )

    # Fetch average wait time for Prajna queue
    param_data = get_avg_wait_times("nsm_wt")  
    max_length = len(param_data)

    # Close DB connection
    cursor.close()
    conn.close()

    # Pass the **correct chart variables** to the template
    return render_template(
        'param-rudra.html',
        chart_param_cpu=chart_param_cpu,  # was chart_prj_cpu before
        chart_param_gpu=chart_param_gpu,  # was chart_prj_gpu before
        param_total_jobs=param_total_jobs,
        param=param_data,
        max_length=max_length
    )


@app.route('/queue-policy')
def queue_policy():
    return render_template('quespolicynsm.html')

@app.route('/platform-nsm')
def platform_nsm():
    return render_template('platformnsm.html')

@app.route('/platform-hpc2')
def platform_hpc2():
    return render_template('platformhpc2.html')

@app.route('/platform-aiml')
def platform_aiml():
    return render_template('platformaiml.html')

@app.route('/queue-policy/prajna')
def quespolicyprajna():
    return render_template('quespolicyprajna.html')

@app.route('/prajna-manuals')
def prajna_manuals():
    return render_template('pj-aiml-man.html')

@app.route('/praganak-manuals')
def praganak_manuals():
    return render_template('praganak-manual.html')

@app.route('/param-rudra-manual')
def param_rudra_manual():
    return render_template("param_rudra_manual.html")

@app.route('/praganak-queue-policies')
def praganak_queue_policies():
    return render_template("praganakqp.html")

from flask import Flask, render_template, request, redirect, url_for, session
from functools import wraps

import os
app.secret_key = os.environ.get("SECRET_KEY", "fallback-secret-key")


ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123*"

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated_function

# Admin login page
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            error = "Invalid username or password"
    
    return render_template("admin_login.html", error=error)

# Admin dashboard
@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    return render_template("admin_dashboard.html")

# Logout
@app.route("/admin/logout")
@login_required
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/admin/praganak")
def admin_praganak():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    return render_template("admin_praganak.html")

import shlex
import subprocess

@app.route("/admin/praganak/create-users", methods=["GET", "POST"])
def praganak_create_users():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        import subprocess, shlex, re

        # -----------------------------
        # 1. Read form inputs
        # -----------------------------
        group = request.form.get("group", "").strip()
        users_raw = request.form.get("users", "").strip()

        # -----------------------------
        # 2. Validate
        # -----------------------------
        if not group:
            return render_template("action_result.html",
                                   output="❌ Error: Group name cannot be empty.")

        if not users_raw:
            return render_template("action_result.html",
                                   output="❌ Error: User list cannot be empty.")

        # -----------------------------
        # 3. Clean users input
        #    Remove [, ], commas → space
        # -----------------------------
        cleaned = re.sub(r'[\[\],]', ' ', users_raw)  # remove symbols
        users_list = cleaned.split()                  # split by spaces
        users_str = " ".join(users_list)              # final cleaned string

        # Example:
        # "[testuser, testfac]" -> "testuser testfac"

        # -----------------------------
        # 4. Escape safely
        # -----------------------------
        safe_group = shlex.quote(group)
        safe_users_list = [shlex.quote(u) for u in users_list]
        safe_users_str = " ".join(safe_users_list)

        # -----------------------------
        # 5. Build SSH command
        # -----------------------------
        ssh_cmd = (
            f"ssh praganak '/root/new/createUserGroup.sh {safe_group} {safe_users_str}'"
        )

        # -----------------------------
        # 6. Execute command
        # -----------------------------
        try:
            completed = subprocess.run(
                ssh_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300
            )

            output = completed.stdout
            if completed.stderr:
                output += "\n" + completed.stderr

            if completed.returncode != 0:
                output = f"❗ Script exited with code {completed.returncode}\n\n{output}"

            return render_template("action_result.html", output=output)

        except subprocess.TimeoutExpired:
            return render_template("action_result.html",
                                   output="⏳ Error: Command timed out.")

        except Exception as e:
            return render_template("action_result.html",
                                   output=f"Unexpected error: {e}")

    # GET request → display form
    return render_template("praganak_create_user.html")


@app.route("/admin/praganak/delete-user", methods=["GET", "POST"])
def praganak_delete_user():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        import subprocess, shlex

        username = request.form.get("username", "").strip()

        if not username:
            return render_template("action_result.html",
                                   output="❌ Error: Username cannot be empty.")

        # Clean any commas/brackets accidentally entered
        username = username.replace(",", " ").replace("[", "").replace("]", "")
        username = username.split()[0]  # ensure only 1 username
        safe_user = shlex.quote(username)

        # Build SSH command
        ssh_cmd = f"ssh praganak '/root/new/delete_user.sh {safe_user}'"

        try:
            completed = subprocess.run(
                ssh_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300
            )

            output = completed.stdout
            if completed.stderr:
                output += "\n" + completed.stderr

            if completed.returncode != 0:
                output = f"❗ Script exited with code {completed.returncode}\n\n{output}"

            return render_template("action_result.html", output=output)

        except subprocess.TimeoutExpired:
            return render_template("action_result.html",
                                   output="⏳ Error: Command timed out.")
        except Exception as e:
            return render_template("action_result.html",
                                   output=f"Unexpected error: {e}")

    return render_template("praganak_delete_user.html")

@app.route("/admin/praganak/delete-group", methods=["GET", "POST"])
def praganak_delete_group():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        group = request.form.get("group", "").strip()

        if not group:
            return render_template("action_result.html",
                                   output="Error: Group name cannot be empty.")

        ssh_cmd = f"ssh praganak '/root/new/delete_group.sh \"{group}\"'"

        try:
            completed = subprocess.run(
                ssh_cmd, shell=True, capture_output=True, text=True, timeout=60
            )
            output = completed.stdout + ("\n" + completed.stderr if completed.stderr else "")

            return render_template("action_result.html", output=output)

        except Exception as e:
            return render_template("action_result.html", output=f"Unexpected error: {e}")

    return render_template("praganak_delete_group.html")


@app.route("/admin/praganak/change-password", methods=["GET", "POST"])
def praganak_change_password():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        import subprocess, shlex

        username = request.form.get("username", "").strip()
        newpass = request.form.get("newpass", "").strip()
        confirm = request.form.get("confirm", "").strip()

        if not username or not newpass or not confirm:
            return render_template("action_result.html",
                                   output="❌ Error: All fields are required.")

        if newpass != confirm:
            return render_template("action_result.html",
                                   output="❌ Error: Passwords do not match.")

        safe_username = shlex.quote(username)
        safe_newpass = shlex.quote(newpass)

        # SSH command to run the change password script on the server
        ssh_cmd = f"ssh praganak '/root/new/change_user_passwd.sh {safe_username} {safe_newpass}'"

        try:
            completed = subprocess.run(
                ssh_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=120
            )

            output = completed.stdout
            if completed.stderr:
                output += "\n" + completed.stderr

            if completed.returncode != 0:
                output = f"❗ Script exited with code {completed.returncode}\n\n{output}"

            return render_template("action_result.html", output=output)

        except subprocess.TimeoutExpired:
            return render_template("action_result.html",
                                   output="⏳ Error: Command timed out.")

        except Exception as e:
            return render_template("action_result.html",
                                   output=f"Unexpected error: {e}")

    # GET → show form
    return render_template("praganak_change_password.html")


@app.route("/admin/praganak/add-to-group", methods=["GET", "POST"])
def praganak_add_to_group():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        import subprocess, shlex, re

        group = request.form.get("group", "").strip()
        users_raw = request.form.get("users", "").strip()

        if not group or not users_raw:
            return render_template("action_result.html",
                                   output="❌ Error: Group and Users cannot be empty.")

        # Clean users input: remove [, ], commas → space
        cleaned = re.sub(r'[\[\],]', ' ', users_raw)
        users_list = cleaned.split()

        if not users_list:
            return render_template("action_result.html",
                                   output="❌ Error: No valid usernames provided.")

        # Escape all usernames safely
        safe_users_list = [shlex.quote(u) for u in users_list]
        safe_group = shlex.quote(group)

        # Build SSH command with multiple usernames + group at the end
        ssh_cmd = f"ssh praganak '/root/new/add_existing_users_to_group.sh {' '.join(safe_users_list)} {safe_group}'"

        try:
            completed = subprocess.run(
                ssh_cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300
            )

            output = completed.stdout
            if completed.stderr:
                output += "\n" + completed.stderr

            if completed.returncode != 0:
                output = f"❗ Script exited with code {completed.returncode}\n\n{output}"

            return render_template("action_result.html", output=output)

        except subprocess.TimeoutExpired:
            return render_template("action_result.html",
                                   output="⏳ Error: Command timed out.")

        except Exception as e:
            return render_template("action_result.html",
                                   output=f"Unexpected error: {e}")

    return render_template("praganak_add_to_group.html")


@app.route("/admin/prajna")
def admin_prajna():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    return render_template("prajna_admin.html")

@app.route("/admin/param_rudra")
def admin_param_rudra():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    return render_template("param_rudra_admin.html")

from flask import render_template, request, redirect, url_for, flash
import subprocess

@app.route('/prajna/create_user', methods=['GET', 'POST'])
def prajna_create_user():
    if request.method == 'POST':
        usernames = request.form['username']
        fullnames = request.form['fullname']
        groupname = request.form['groupname']

        # Convert comma-separated values into lists
        user_list = [u.strip() for u in usernames.split(",")]
        name_list = [n.strip() for n in fullnames.split(",")]

        if len(user_list) != len(name_list):
            return render_template("action_result.html",
                                   output="<h2>Error!</h2><br>Username count and Fullname count do not match!")

        all_output = ""

        for username, fullname in zip(user_list, name_list):
            try:
                cmd = f"ssh prajna 'cd /root/test && bash add_user_next_uid.sh {username} \"{fullname}\" {groupname}'"
                result = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True)

                all_output += f"<h3>✔ User: {username} created successfully</h3><br>"
                all_output += result.replace("\n", "<br>") + "<br><hr>"

            except subprocess.CalledProcessError as e:
                all_output += f"<h3>❌ Error creating user: {username}</h3><br>"
                all_output += e.output.replace("\n", "<br>") + "<br><hr>"

            except Exception as e:
                all_output += f"<h3>❌ Unexpected error for {username}</h3><br>{str(e)}<br><hr>"

        return render_template("action_result.html", output=all_output)

    return render_template('create_user_prajna.html')


@app.route('/prajna/change_password', methods=['GET', 'POST'])
def prajna_change_password():
    if request.method == 'POST':
        username = request.form['username']
        new_pass = request.form['new_password']
        confirm_pass = request.form['confirm_password']

        if new_pass != confirm_pass:
            output = "<h2>Error:</h2>Passwords do not match!"
            return render_template("action_result.html", output=output)

        # SSH to prajna and run script
        cmd = (
            f"ssh prajna 'cd /root/test && "
            f"bash change_user_password.sh \"{username}\" \"{new_pass}\"'"
        )

        try:
            result = subprocess.check_output(cmd, shell=True,
                                             stderr=subprocess.STDOUT,
                                             text=True)
            output = f"<h2>Password Change Result:</h2><br>{result.replace(chr(10), '<br>')}"

        except subprocess.CalledProcessError as e:
            output = f"<h2>Error changing password!</h2><br>{e.output.replace(chr(10), '<br>')}"

        except Exception as e:
            output = f"<h2>Unexpected error occurred:</h2><br>{str(e)}"

        # Render output in a separate page
        return render_template("action_result.html", output=output)

    return render_template('prajna_change_password.html')


@app.route('/prajna/delete_group', methods=['GET', 'POST'])
def prajna_delete_group():
    if request.method == 'POST':
        group_name = request.form['group_name']

        if not group_name:
            flash("Group name cannot be empty!", "danger")
            return redirect(url_for('prajna_delete_group'))

        # Command to run script on Prajna
        cmd = (
            f"ssh prajna 'cd /root/test && "
            f"bash delete_group.sh \"{group_name}\"'"
        )

        try:
            result = subprocess.check_output(
                cmd, shell=True,
                stderr=subprocess.STDOUT,
                text=True
            )
            return render_template(
                "action_result.html",
                title="Delete Group Result",
                output=result.replace("\n", "<br>")
            )

        except subprocess.CalledProcessError as e:
            return render_template(
                "action_result.html",
                title="Delete Group Error",
                output=e.output.replace("\n", "<br>")
            )

    return render_template('prajna_delete_group.html')


@app.route('/prajna/delete_user', methods=['GET', 'POST'])
def prajna_delete_user():
    if request.method == 'POST':
        username = request.form['username']

        cmd = f"ssh prajna 'cd /root/test && bash delete_user.sh \"{username}\"'"

        try:
            result = subprocess.check_output(cmd, shell=True,
                                             stderr=subprocess.STDOUT,
                                             text=True)

            return render_template(
                "action_result.html",
                title="Delete User Output",
                output=result.replace("\n", "<br>"),
                back_url=url_for('prajna_delete_user')
            )

        except subprocess.CalledProcessError as e:
            return render_template(
                "action_result.html",
                title="Delete User Error",
                output=e.output.replace("\n", "<br>"),
                back_url=url_for('prajna_delete_user')
            )

    return render_template("prajna_delete_user.html")

@app.route('/user_dashboard')
def user_dashboard():
    return render_template('user_dashboard.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
