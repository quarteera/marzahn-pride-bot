#!/bin/bash

docker build -t marzahn-pride-bot:latest .

docker save -o marzahn-pride-bot.tar marzahn-pride-bot:latest
