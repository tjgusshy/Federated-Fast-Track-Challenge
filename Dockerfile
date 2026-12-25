
##currently need to install psycopg2-binary for PostgreSQL connection
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY ./footballapiextract.py ./
COPY ./loadapi.py ./

CMD [ "python", "./footballapiextract.py" && "./loadapi.py"]
