FROM python:3.14-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
		gcc \
		libc-dev \
	&& rm -rf /var/lib/apt/lists/*

ADD . /
RUN pip3 install --no-cache-dir -r requirements.txt
RUN pip3 install --no-cache-dir --no-deps -e .

EXPOSE 9181

ENTRYPOINT ["python3", "-m", "rq_dashboard"]
