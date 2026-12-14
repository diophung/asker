# Build context is the REPO ROOT:
#   docker build -f services/index-writer/Dockerfile .

FROM golang:1.26.12@sha256:5f240956f965ebed294243ca174e775f8357e25d3a7bce8923d69c0909b08f7f AS builder
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY platform/ platform/
COPY services/index-writer/ services/index-writer/
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/index-writer ./services/index-writer

# Distroless: no shell, no curl. The compose healthcheck runs the binary
# itself: ["CMD", "/index-writer", "-healthcheck"].
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=builder /out/index-writer /index-writer
EXPOSE 9701
ENTRYPOINT ["/index-writer"]
