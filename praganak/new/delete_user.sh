#!/bin/bash

# LDAP Configuration
LDAP_BINDDN="cn=Manager,dc=iitb,dc=ac,dc=in"
LDAP_PASS="root"
LDAP_BASE_PEOPLE="ou=People,dc=iitb,dc=ac,dc=in"
LDAP_BASE_GROUPS="ou=Groups,dc=iitb,dc=ac,dc=in"

# PBS Nodes
PBS_NODES=("wlm01" "wlm02")

# Prompt for username
read -p "Enter username to delete: " USER
if [[ -z "$USER" ]]; then
  echo "❌ No username entered."
  exit 1
fi

echo "🧹 Deleting user '$USER' from OpenLDAP..."

# Check if user exists
if ldapsearch -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" -b "$LDAP_BASE_PEOPLE" "uid=$USER" | grep -q "^dn:"; then
  ldapdelete -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" "uid=$USER,$LDAP_BASE_PEOPLE"
  echo "✅ User '$USER' deleted from LDAP."
else
  echo "⚠️ User '$USER' not found in LDAP."
fi

# Remove user from 'manager' group
echo "➖ Removing user '$USER' from 'manager' group..."
ldapmodify -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" <<EOF
dn: cn=manager,$LDAP_BASE_GROUPS
changetype: modify
delete: memberUid
memberUid: $USER
EOF

# PBS Job Deletion
echo "🟢 Deleting any pending PBS jobs for user '$USER'..."
qstat -u "$USER" 2>/dev/null | awk 'NR>5 {print $1}' | xargs -r qdel
echo "📋 Pending PBS jobs deleted."

# Optional: Remove user-related files on compute nodes (if applicable)
for NODE in "${PBS_NODES[@]}"; do
  echo "🧽 [Optional] Checking node $NODE for user files..."
  ssh "$NODE" "sudo pkill -u $USER; sudo userdel -r $USER 2>/dev/null || true"
done

echo "✅ Done: User '$USER' removed from LDAP, PBS jobs cleaned, and user accounts removed from compute nodes."
