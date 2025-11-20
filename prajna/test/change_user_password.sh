#!/bin/bash
# Change LDAP user password

LDAP_URI="ldap://openldap.prajna.iitb.ac.in"
BIND_DN="cn=admin,dc=prajna,dc=iitb,dc=ac,dc=in"

read -s -p "Enter LDAP admin password: " LDAP_PASS
echo
read -p "Enter LDAP username to change password: " USERNAME

# Check if user exists in LDAP
ldapsearch -x -H "$LDAP_URI" -D "$BIND_DN" -w "$LDAP_PASS" -b "dc=prajna,dc=iitb,dc=ac,dc=in" "(uid=$USERNAME)" | grep -q "^dn:"
if [ $? -ne 0 ]; then
    echo "⚠️ User '$USERNAME' does not exist in LDAP."
    exit 1
fi

read -s -p "Enter new password for $USERNAME: " NEWPASS
echo
read -s -p "Confirm new password: " CONFIRM
echo

if [[ "$NEWPASS" != "$CONFIRM" ]]; then
    echo "❌ Passwords do not match."
    exit 1
fi

# Change password in LDAP
ldappasswd -H "$LDAP_URI" \
    -D "$BIND_DN" \
    -w "$LDAP_PASS" \
    -s "$NEWPASS" \
    "uid=$USERNAME,ou=People,dc=prajna,dc=iitb,dc=ac,dc=in"

if [ $? -eq 0 ]; then
    echo "✅ Password changed successfully for LDAP user '$USERNAME'."
else
    echo "❌ Failed to change password."
fi
