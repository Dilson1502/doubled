# Check the types and build the page.
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npx tsc && npm run build

FROM nginx:1.27-alpine
# Fill in these variables of the template when the image starts.
ENV BACKEND_URL=http://backend:8000 \
    NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 \
    NGINX_ENVSUBST_FILTER="^(BACKEND_URL|NGINX_LOCAL_RESOLVERS)$"
COPY templates/ /etc/nginx/templates/
COPY --from=build /app/dist/ /usr/share/nginx/html/
