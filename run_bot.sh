#!/bin/bash

docker load -i marzahn-pride-bot.tar

docker volume create bot_metrics
docker volume create bot_logs
docker volume create bot_user_data

docker run -d \
  --name marzahn_pride_bot \
  -v bot_metrics:/app/metrics \
  -v bot_logs:/app/logs \
  -v bot_user_data:/app/user_data \
  --env-file .env \
  marzahn-pride-bot:latest
