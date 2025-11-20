#!/bin/bash

BASE_DN="dc=prajna,dc=iitb,dc=ac,dc=in"
PEOPLE_OU="ou=People"
GROUP_OU="ou=Groups"
LDAP_URI="ldap://localhost"
BIND_DN="cn=admin,$BASE_DN"
BIND_PW="F00tB@11"

read -p "Enter username: " USERNAME
read -p "Enter full name: " FULLNAME
read -p "Enter group name: " GROUPNAME

# === Find or create group ===
LAST_GID=$(ldapsearch -x -D "$BIND_DN" -w "$BIND_PW" -b "$GROUP_OU,$BASE_DN" \
  -s sub "(objectClass=posixGroup)" gidNumber | awk '/gidNumber/ {print $2}' | sort -n | tail -1)

GROUP_ENTRY=$(ldapsearch -x -D "$BIND_DN" -w "$BIND_PW" -b "$GROUP_OU,$BASE_DN" \
  -s one "(&(objectClass=posixGroup)(cn=$GROUPNAME))" dn)

if [ -z "$GROUP_ENTRY" ]; then
  GID=$((LAST_GID + 1))
  echo "➕ Adding group '$GROUPNAME' with gidNumber=$GID"
  cat <<EOF | ldapadd -x -D "$BIND_DN" -w "$BIND_PW"
dn: cn=$GROUPNAME,$GROUP_OU,$BASE_DN
objectClass: top
objectClass: posixGroup
cn: $GROUPNAME
gidNumber: $GID
EOF
else
  GID=$(ldapsearch -x -D "$BIND_DN" -w "$BIND_PW" -b "$GROUP_OU,$BASE_DN" \
    -s one "(&(objectClass=posixGroup)(cn=$GROUPNAME))" gidNumber | awk '{print $2}')
  echo "✅ Group '$GROUPNAME' exists with gidNumber=$GID"
fi

# === Create user ===
LAST_UID=$(ldapsearch -x -D "$BIND_DN" -w "$BIND_PW" -b "$PEOPLE_OU,$BASE_DN" \
  -s sub "(objectClass=posixAccount)" uidNumber | awk '/uidNumber/ {print $2}' | sort -n | tail -1)
NEW_UID=$((LAST_UID + 1))

HASHED_PASS=$(slappasswd -s changeme)

echo "➕ Adding user '$USERNAME' with uidNumber=$NEW_UID and gidNumber=$GID"
cat <<EOF | ldapadd -x -D "$BIND_DN" -w "$BIND_PW"
dn: uid=$USERNAME,$PEOPLE_OU,$BASE_DN
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: shadowAccount
uid: $USERNAME
sn: $FULLNAME
cn: $FULLNAME
uidNumber: $NEW_UID
gidNumber: $GID
homeDirectory: /home/$GROUPNAME/$USERNAME
loginShell: /bin/bash
userPassword: $HASHED_PASS
EOF

# === Add user to group ===
ldapmodify -x -D "$BIND_DN" -w "$BIND_PW" <<EOF
dn: cn=$GROUPNAME,$GROUP_OU,$BASE_DN
changetype: modify
add: memberUid
memberUid: $USERNAME
EOF

# Add Slurm user and account
echo "🟢 Running Slurm sacctmgr commands on controller..."
ssh slurm <<EOF
sacctmgr add account $GROUPNAME Description="Group for $GROUPNAME" --immediate || true
sacctmgr modify account $GROUPNAME set qos=a40,l40,l4,dgx,dgx-mpi,gh200 --immediate || true
sacctmgr add user $USERNAME account=$GROUPNAME --immediate || true
