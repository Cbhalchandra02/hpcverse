#!/bin/bash

# LDAP Configuration
BASE_DN="dc=iitb,dc=ac,dc=in"
PEOPLE_OU="ou=People,$BASE_DN"
GROUPS_OU="ou=Groups,$BASE_DN"
BINDDN="cn=Manager,$BASE_DN"
BINDPW="root"

if [[ $# -ne 2 ]]; then
    echo "Usage: $0 <username> <groupname>"
    exit 1
fi

USERNAME="$1"
GROUPNAME="$2"

# Check if user exists
if ! ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$PEOPLE_OU" "(uid=$USERNAME)" | grep -q "^dn:"; then
    echo "❌ User '$USERNAME' does not exist in LDAP."
    exit 1
fi

# Check if group exists
if ! ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$GROUPS_OU" "(cn=$GROUPNAME)" | grep -q "^dn:"; then
    echo "❌ Group '$GROUPNAME' does not exist in LDAP."
    exit 1
fi

# Check if user already in group
if ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "cn=$GROUPNAME,$GROUPS_OU" "(memberUid=$USERNAME)" | grep -q "^memberUid:"; then
    echo "⚠️  User '$USERNAME' is already a member of group '$GROUPNAME'. Skipping..."
else
    # Add user to group
    echo "➕ Adding user '$USERNAME' to group '$GROUPNAME'..."
    cat <<EOF | ldapmodify -x -D "$BINDDN" -w "$BINDPW"
dn: cn=$GROUPNAME,$GROUPS_OU
changetype: modify
add: memberUid
memberUid: $USERNAME
EOF

    if [[ $? -eq 0 ]]; then
        echo "✅ User '$USERNAME' successfully added to group '$GROUPNAME'."
    else
        echo "❌ Failed to add user '$USERNAME' to group '$GROUPNAME'."
        exit 1
    fi
fi

# Create home directory if not exists
HOMEDIR="/home/$GROUPNAME/$USERNAME"
if [[ ! -d "$HOMEDIR" ]]; then
    echo "📁 Creating home directory $HOMEDIR ..."
    mkdir -p "$HOMEDIR"
    chown "$USERNAME:$GROUPNAME" "$HOMEDIR"
    chmod 770 "$HOMEDIR"

    # Copy default files from /etc/skel
    cp -r /etc/skel/. "$HOMEDIR/"
    chown -R "$USERNAME:$GROUPNAME" "$HOMEDIR"

    echo "✅ Home directory created for '$USERNAME'."
else
    echo "📁 Home directory $HOMEDIR already exists."
    # Ensure ownership is correct
    chown -R "$USERNAME:$GROUPNAME" "$HOMEDIR"
fi

