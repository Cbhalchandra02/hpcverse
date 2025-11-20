#!/bin/bash

LDAP_BINDDN="cn=admin,dc=prajna,dc=iitb,dc=ac,dc=in"
LDAP_PASS="F00tB@11"
LDAP_BASE_PEOPLE="ou=People,dc=prajna,dc=iitb,dc=ac,dc=in"
LDAP_BASE_GROUPS="ou=Groups,dc=prajna,dc=iitb,dc=ac,dc=in"
SLURM_HOST="slurm"

read -p "Enter username to delete: " USER
if [[ -z "$USER" ]]; then
  echo "❌ No username entered."
  exit 1
fi

echo "🧹 Deleting user '$USER' from OpenLDAP..."

# Check if user exists in LDAP
if ldapsearch -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" -b "$LDAP_BASE_PEOPLE" "uid=$USER" | grep -q "^dn:"; then
  ldapdelete -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" "uid=$USER,$LDAP_BASE_PEOPLE"
else
  echo "⚠️ User '$USER' not found in LDAP."
fi

# Remove user from known group(s) like 'admin'
echo "➖ Removing user '$USER' from 'admin' group..."
ldapmodify -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" <<EOF
dn: cn=admin,$LDAP_BASE_GROUPS
changetype: modify
delete: memberUid
memberUid: $USER
EOF

# Run sacctmgr via SSH
echo "🟢 Running Slurm sacctmgr commands on controller..."
ssh "$SLURM_HOST" <<EOF
sacctmgr delete user name=$USER -i
EOF

echo "✅ Done: User '$USER' removed from OpenLDAP and Slurm (if present)."
