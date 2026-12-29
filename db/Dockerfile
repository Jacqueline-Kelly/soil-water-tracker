FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY create_tables.py load_soil.py ./

CMD ["sh", "-c", "python -u create_tables.py && python -u load_soil.py"]
