FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home service && mkdir /data && chown service /data
COPY app.py models.py ./
USER service
ENV DATABASE_URL=sqlite:////data/assets.db
EXPOSE 5002
CMD ["gunicorn", "--bind", "0.0.0.0:5002", "--workers", "1", "--threads", "4", "app:app"]
