# Multi-stage React build
# Stage 1: build (node + npm + vite) -> outputs static files
# Stage 2: serve (nginx) -> static files + minimal server footprint (under 60MB)

# ---------------------------------------------------------------------------
# Stage 1: Builder
# ---------------------------------------------------------------------------
FROM node:22-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# ---------------------------------------------------------------------------
# Stage 2: Dev (Development Target)
# ---------------------------------------------------------------------------
# Use this target to maintain HMR and source-mapping during development
# (compose.override.yaml points to this).
FROM node:22-alpine AS dev
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
CMD ["npm", "run", "dev"]

# ---------------------------------------------------------------------------
# Stage 3: Serve (Production Target — <60MB)
# ---------------------------------------------------------------------------
FROM nginx:alpine3.24-slim AS serve

# The actual built static React files from the builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Hardened nginx config for static assets
COPY nginx/prod-site.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
