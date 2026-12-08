#!/bin/bash
# Creates the three database accounts of database design §12.1 (first start only).
# The app account receives table-level privileges from each migration, so that
# audit_event can be granted SELECT and INSERT only (AC-34.2).
set -euo pipefail

sql="SET sql_log_bin = 0;"
sql+="CREATE USER IF NOT EXISTS 'app'@'%' IDENTIFIED BY '${ARGOS_DB_APP_PASSWORD}';"
sql+="CREATE USER IF NOT EXISTS 'migrate'@'%' IDENTIFIED BY '${ARGOS_DB_MIGRATE_PASSWORD}';"
sql+="CREATE USER IF NOT EXISTS 'backup'@'%' IDENTIFIED BY '${ARGOS_DB_BACKUP_PASSWORD}';"
for db in ${ARGOS_DB_NAMES}; do
  sql+="CREATE DATABASE IF NOT EXISTS \`${db}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
  # DDL for migrations. GRANT OPTION lets each migration grant the app account
  # exactly the privileges it needs on the tables it creates.
  sql+="GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES, TRIGGER, CREATE ROUTINE, ALTER ROUTINE, EXECUTE, CREATE VIEW, SHOW VIEW, CREATE TEMPORARY TABLES, LOCK TABLES ON \`${db}\`.* TO 'migrate'@'%' WITH GRANT OPTION;"
  sql+="GRANT SELECT, SHOW VIEW, TRIGGER, LOCK TABLES ON \`${db}\`.* TO 'backup'@'%';"
done
mysql -uroot -p"${MYSQL_ROOT_PASSWORD}" -e "${sql}"
