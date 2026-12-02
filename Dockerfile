FROM python:3.12-slim

RUN pip install "psycopg[binary,pool]" "fastapi[standard]" pint

WORKDIR /app

COPY . .

CMD sh -c "fastapi run"

