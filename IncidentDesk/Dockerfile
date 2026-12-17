FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY Study/extra.joblib Study/tickets.joblib Study/sample.json ./Study/
COPY triage.py options.json ./
COPY tags.py tag_model.json launch.py learning.py worker.py agent.py dashboard.html ./
USER 10001
ENV BIND=0.0.0.0 DB_PATH=/data/incidents.db
EXPOSE 8000
CMD ["python","launch.py"]
