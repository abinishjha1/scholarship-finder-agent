FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home scholar && mkdir private && chown scholar private
COPY *.py *.csv dashboard.html profile.example.json ./
COPY fixtures fixtures
USER scholar
EXPOSE 8765
CMD ["python","app.py","--container"]
