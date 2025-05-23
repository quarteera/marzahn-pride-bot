FROM python:3.11-slim
LABEL authors="eggcitedraccoon"

WORKDIR /app

# Copy only what's needed
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy only essential code files
COPY add_frame.py .
COPY bot.py .
COPY db.py .
COPY i18n.py .
COPY mylogger.py .

# Copy static resources (unchanging)
COPY resources/ resources/

CMD ["python", "bot.py"]
