#!/bin/bash
# Roda só na PRIMEIRA vez que o container sobe (volume vazio).
#
# A aplicação usa o usuário MYSQL_USER, que não é root e só tem acesso ao banco
# MYSQL_DATABASE. O "python manage.py test" cria um banco separado chamado
# test_<MYSQL_DATABASE>, então damos permissão a esse usuário apenas nesse banco
# de teste (e não em todos os bancos do servidor).
set -e

mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
GRANT ALL PRIVILEGES ON \`test_${MYSQL_DATABASE}\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
SQL
