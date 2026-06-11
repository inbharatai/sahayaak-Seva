FROM node:20-alpine AS builder
WORKDIR /app

# Railway injects env vars as build args — declare them so NEXT_PUBLIC_* are
# available during `next build` (they get baked into the client bundle).
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_ALLOW_DEMO_MODE
ARG NEXT_PUBLIC_SHOW_EXPERIMENTAL
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY

COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static

EXPOSE 3000
ENV PORT=3000
CMD ["node", "server.js"]
