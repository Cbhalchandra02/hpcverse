#!/bin/bash

# LDAP Configuration
BASE_DN="dc=iitb,dc=ac,dc=in"
PEOPLE_OU="ou=People,$BASE_DN"
GROUPS_OU="ou=Groups,$BASE_DN"
BINDDN="cn=Manager,$BASE_DN"
BINDPW="root"
USER_FILE="/root/new/users/alankar_alankar.txt"  # Provide path to your text file

# Check user file exists
if [[ ! -f "$USER_FILE" ]]; then
    echo "❌ User file '$USER_FILE' not found."
    exit 1
fi

# Loop through file: groupname:user1 user2 user3
while IFS=: read -r groupname users; do
    groupname=$(echo "$groupname" | xargs)
    users=$(echo "$users" | xargs)

    if [[ -z "$groupname" || -z "$users" ]]; then
        echo "⚠️  Skipping invalid line: $groupname:$users"
        continue
    fi

    # Check if group exists
    existing_gid=$(ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$GROUPS_OU" "cn=$groupname" gidNumber | awk '/gidNumber:/ {print $2}')
    if [[ -z "$existing_gid" ]]; then
        echo "➕ Group '$groupname' does not exist. Creating..."
        last_gid=$(ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$GROUPS_OU" "(gidNumber=*)" gidNumber | awk '/gidNumber:/ {print $2}' | sort -n | tail -1)
        next_gid=$((last_gid + 1))
        cat <<EOF | ldapadd -x -D "$BINDDN" -w "$BINDPW"
dn: cn=$groupname,$GROUPS_OU
objectClass: top
objectClass: posixGroup
cn: $groupname
gidNumber: $next_gid
EOF
        gid="$next_gid"
    else
        echo "✅ Group '$groupname' already exists with gidNumber=$existing_gid"
        gid="$existing_gid"
    fi

    # Process each user in the group
    for username in $users; do
        # Check if user already exists
        if ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$PEOPLE_OU" "(uid=$username)" | grep -q "^dn:"; then
            echo "⚠️  User '$username' already exists. Skipping..."
            continue
        fi

        # Get next available UID
        last_uid=$(ldapsearch -x -D "$BINDDN" -w "$BINDPW" -b "$PEOPLE_OU" "(uidNumber=*)" uidNumber | awk '/uidNumber:/ {print $2}' | sort -n | tail -1)
        next_uid=$((last_uid + 1))

        echo "➕ Adding user '$username' with uidNumber=$next_uid and gidNumber=$gid..."
        cat <<EOF | ldapadd -x -D "$BINDDN" -w "$BINDPW"
dn: uid=$username,$PEOPLE_OU
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: shadowAccount
cn: $username
sn: User
uid: $username
uidNumber: $next_uid
gidNumber: $gid
homeDirectory: /home/$groupname/$username
loginShell: /bin/bash
userPassword: {SSHA}rhorMBM9AhaIMXImUDLg21k9X0xX78al
EOF

        # Add user to group
        echo "➕ Adding user '$username' to group '$groupname'..."
        cat <<EOF | ldapmodify -x -D "$BINDDN" -w "$BINDPW"
dn: cn=$groupname,$GROUPS_OU
changetype: modify
add: memberUid
memberUid: $username
EOF

        echo "✅ User '$username' created and added to group '$groupname'."

        # Create user's home directory
        homedir="/home/$groupname/$username"
        if [[ ! -d "$homedir" ]]; then
            echo "📁 Creating home directory at '$homedir'..."
            mkdir -p "$homedir"
            chown "$username:$groupname" "$homedir"
            chmod 700 "$homedir"

            # Optional: copy default config files
            cp -r /etc/skel/. "$homedir/"
            chown -R "$username:$groupname" "$homedir"

            echo "✅ Home directory created for '$username'."
        else
            echo "📁 Home directory '$homedir' already exists."
        fi

    done

done < "$USER_FILE"

