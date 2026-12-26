FROM docker.io/library/eclipse-temurin:25-jre
WORKDIR /app
COPY target/app.jar app.jar
EXPOSE 8080
USER 1001
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
