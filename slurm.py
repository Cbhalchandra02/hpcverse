import mysql.connector
from collections import defaultdict

# Database connection
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="021003",
    database="hpcverse"
)

cursor = conn.cursor()

# Run query
query = """
SELECT p.group_name, gm.ldap_id
FROM app_pragya p
LEFT JOIN app_userrequest ur
    ON p.group_name = ur.group_name
LEFT JOIN app_groupmember gm
    ON gm.user_request_id = ur.id
WHERE gm.ldap_id IS NOT NULL
GROUP BY p.group_name, gm.ldap_id
ORDER BY p.group_name, gm.ldap_id;
"""
cursor.execute(query)

# Collect results
groups = defaultdict(set)
for group_name, ldap_id in cursor.fetchall():
    groups[group_name].add(ldap_id)

cursor.close()
conn.close()

# Save in required format
with open("groups_output.txt", "w", encoding="utf-8") as f:
    for group, users in groups.items():
        users_str = " ".join(sorted(users))
        f.write(f'groups["{group}"]="{users_str}"\n')

print("✅ groups_output.txt saved successfully")
