FROM golang:1.27.4-alpine3.24@sha256:70bd7ddea8b6cbe5d6943cde279d6b67feb10cc924fb9100d1d8757c1575b280 AS build
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY main.go fixture.go ./
COPY resources/views ./resources/views
RUN CGO_ENABLED=0 go build -mod=readonly -trimpath -o /reading-lab .

FROM alpine:3.24.2@sha256:294b683cb724975bec92580e1e685676bd4b50bda910ddb8c51d4cabeaec77e6
COPY --from=build /reading-lab /usr/local/bin/reading-lab
USER 65534:65534
CMD ["reading-lab", "serve", "--host=0.0.0.0", "--port=8080"]
