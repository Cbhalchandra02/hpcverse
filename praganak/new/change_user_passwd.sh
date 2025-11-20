#!/bin/bash
# Change LDAP user password

# ===========================
# LDAP Configuration
# ===========================
LDAP_URI="ldap://server.iitb.ac.in"
LDAP_BINDDN="cn=Manager,dc=iitb,dc=ac,dc=in"   # same as delete_user.sh
LDAP_BASE_PEOPLE="ou=People,dc=iitb,dc=ac,dc=in"
LDAP_PASS="root"   # ⚠️ if you want interactive input, comment this line and uncomment below

# ===========================
# Prompt for credentials if not hardcoded
# ===========================
# read -s -p "Enter LDAP admin password: " LDAP_PASS
# echo

read -p "Enter LDAP username to change password: " USERNAME

# ===========================
# Check if user exists
# ===========================
ldapsearch -x -H "$LDAP_URI" \
    -D "$LDAP_BINDDN" \
    -w "$LDAP_PASS" \
    -b "$LDAP_BASE_PEOPLE" "(uid=$USERNAME)" | grep -q "^dn:"

if [ $? -ne 0 ]; then
    echo "⚠️ User '$USERNAME' does not exist in LDAP."
    exit 1
fi

# ===========================
# Ask for new password
# ===========================
read -s -p "Enter new password for $USERNAME: " NEWPASS
echo
read -s -p "Confirm new password: " CONFIRM
echo

if [[ "$NEWPASS" != "$CONFIRM" ]]; then
    echo "❌ Passwords do not match."
    exit 1
fi

# ===========================
# Change password
# ===========================
ldappasswd -H "$LDAP_URI" \
    -D "$LDAP_BINDDN" \
    -w "$LDAP_PASS" \
    -s "$NEWPASS" \
    "uid=$USERNAME,$LDAP_BASE_PEOPLE"

if [ $? -eq 0 ]; then
    echo "✅ Password changed successfully for LDAP user '$USERNAME'."
else
    echo "❌ Failed to change password."
fi

