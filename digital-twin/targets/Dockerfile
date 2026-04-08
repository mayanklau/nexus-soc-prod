FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi==0.115.0 uvicorn==0.30.6
COPY app.py /app/app.py
EXPOSE 80
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","80"]
