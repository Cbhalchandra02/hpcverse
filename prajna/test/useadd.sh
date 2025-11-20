#!/bin/bash

# LDAP Config
BASE_DN="dc=prajna,dc=iitb,dc=ac,dc=in"
BIND_DN="cn=admin,$BASE_DN"
BIND_PW="F00tB@11"

GROUP_OU="ou=groups,$BASE_DN"
USER_OU="ou=people,$BASE_DN"

PASSWD_HASH='{SSHA}zD2A6FJYuYUx9PV1cfHKkXpUtKOvZ6+S'  # Replace with actual SSHA hash
USER_LDIF="users.ldif"
GROUP_LDIF="groups.ldif"

> "$USER_LDIF"
> "$GROUP_LDIF"

declare -A GROUP_MAP

# Read input and collect unique groups
while read -r uid uidnum group gidnum fullname; do
    GROUP_MAP[$group]=$gidnum
done < users.txt

# Generate group LDIFs
for group in "${!GROUP_MAP[@]}"; do
cat >> "$GROUP_LDIF" <<EOF

dn: cn=$group,$GROUP_OU
objectClass: top
objectClass: posixGroup
cn: $group
gidNumber: ${GROUP_MAP[$group]}
EOF
done

# Apply group LDIFs
ldapadd -x -D "$BIND_DN" -w "$BIND_PW" -f "$GROUP_LDIF"

# Generate user LDIFs
while read -r uid uidnum group gidnum fullname; do
    # Sanity check: confirm group exists
    FOUND_GID=$(ldapsearch -x -D "$BIND_DN" -w "$BIND_PW" -b "$GROUP_OU" "(cn=$group)" gidNumber | awk '/gidNumber:/ { print $2 }')
    if [ -z "$FOUND_GID" ]; then
        echo "Skipping $uid — group $group not found"
        continue
    fi

cat >> "$USER_LDIF" <<EOF

dn: uid=$uid,$USER_OU
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: shadowAccount
cn: $fullname
sn: ${fullname##* }
uid: $uid
uidNumber: $uidnum
gidNumber: $FOUND_GID
homeDirectory: /home/$group/$uid
loginShell: /bin/bash
userPassword: $PASSWD_HASH
EOF

done < users.txt

# Apply user LDIFs
ldapadd -x -D "$BIND_DN" -w "$BIND_PW" -f "$USER_LDIF"
