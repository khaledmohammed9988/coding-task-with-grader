# Grades a submission as a user that cannot open the grader's files. Run it with --network none.
FROM python:3.12-slim
WORKDIR /opt/grader
COPY grader grader
COPY task/examples.json task/examples.json
RUN chmod -R go= /opt/grader
ENTRYPOINT ["python", "-B", "-m", "grader"]
