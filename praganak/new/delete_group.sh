#!/bin/bash

# LDAP Configuration
LDAP_BINDDN="cn=Manager,dc=iitb,dc=ac,dc=in"
LDAP_PASS="root"
LDAP_BASE_GROUPS="ou=Groups,dc=iitb,dc=ac,dc=in"

# Prompt for group name
read -p "Enter LDAP group CN to delete: " GROUP

# Validate input
if [ -z "$GROUP" ]; then
    echo "❌ No group name entered."
    exit 1
fi

GROUP_DN="cn=$GROUP,$LDAP_BASE_GROUPS"

echo "🧹 Attempting to delete group '$GROUP' from LDAP..."

# Check if group exists
if ldapsearch -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" -b "$LDAP_BASE_GROUPS" "(cn=$GROUP)" | grep -q "^dn:"; then
    ldapdelete -x -D "$LDAP_BINDDN" -w "$LDAP_PASS" "$GROUP_DN"
    echo "✅ Group '$GROUP' deleted from LDAP."
else
    echo "⚠️ Group '$GROUP' not found in LDAP."
fi
