-- db/init/01-base-de-test.sql
-- Exécuté par l'image postgres à la PREMIÈRE création du volume pgdata seulement
-- (dossier /docker-entrypoint-initdb.d), en tant que POSTGRES_USER.
-- Crée la base des tests (TEST_DATABASE_URL de .env.example) : sans elle, pytest échoue
-- sur un clone neuf ou après un « docker compose down -v ».
-- Les tests créent eux-mêmes leurs tables : aucune migration à lancer sur cette base.
CREATE DATABASE gearshare_test;
