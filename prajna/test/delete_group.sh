#!/bin/bash

read -p "Enter LDAP group CN to delete: " GROUP

if [ -z "$GROUP" ]; then
    echo "No group name entered."
    exit 1
fi

GROUP_DN="cn=$GROUP,ou=Groups,dc=prajna,dc=iitb,dc=ac,dc=in"

ldapdelete -x -D "cn=admin,dc=prajna,dc=iitb,dc=ac,dc=in" -W "$GROUP_DN"
