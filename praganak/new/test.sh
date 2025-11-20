#!/bin/bash

# Script: get_ldap_users.sh
# Description: Executes an ldapsearch command to retrieve 'uid' attributes 
#              from the 'ou=People' container and saves the output to a file.
#
# NOTE: This script passes the LDAP password ('root') directly on the command line,
#       which is insecure. For production environments, use the '-W' flag for
#       a secure password prompt, or store it in a secure location.

OUTPUT_FILE="ldap_users_data.txt"

echo "Starting LDAP search..."
echo "--------------------------------------------------------"

# Execute the ldapsearch command and redirect the entire output (including 
# result codes and the LLLL format data) into the specified file.
ldapsearch -x -LLL \
  -H ldap://localhost \
  -D "cn=Manager,dc=iitb,dc=ac,dc=in" \
  -w root \
  -b "ou=People,dc=iitb,dc=ac,dc=in" \
  -s sub \
  "(&(objectClass=person)(uid=*))" \
  uid > "${OUTPUT_FILE}" 2>&1

# Check the exit status of the previous command
if [ $? -eq 0 ]; then
  echo "LDAP search completed successfully."
  echo "Output saved to: ${OUTPUT_FILE}"
else
  echo "Error: LDAP search failed."
  echo "Check ${OUTPUT_FILE} for any connection or authentication errors."
fi

# Example of how to print just the clean list of usernames in email format:
echo ""
echo "--- Extracted Usernames (uid@iitb.ac.in format) ---"
# Modified awk command to append '@iitb.ac.in' to the extracted UID ($2)
grep "^uid:" "${OUTPUT_FILE}" | awk '{print $2 "@iitb.ac.in"}'
echo "---------------------------------------------------"

