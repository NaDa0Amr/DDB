# HAProxy Test Results

## 1. SQL Connection String

postgresql://root@localhost:26257/defaultdb?sslmode=disable

## 2. Healthy Round Robin Test

All three CockroachDB nodes were UP.

Record the six connection results here.

## 3. Failover Test

Node 2 was stopped using:

docker compose stop roach2

HAProxy detected Node 2 as DOWN.

Record the connection results here.

## 4. Recovery Test

Node 2 was restarted using:

docker compose start roach2

HAProxy detected Node 2 as UP again.

Record the connection results here.

## 5. HAProxy Logs

Paste relevant DOWN and UP log messages here.