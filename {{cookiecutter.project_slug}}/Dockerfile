FROM python:3.13
ENV PYTHONUNBUFFERED 1
RUN apt-get update

RUN mkdir /requirements
ADD /requirements/base.txt /requirements/
ADD /requirements/prod.txt /requirements/
RUN pip3 install -r /requirements/prod.txt

WORKDIR /web
COPY web /web/

CMD [""]

