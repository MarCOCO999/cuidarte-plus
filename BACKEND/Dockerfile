FROM node:18-alpine

WORKDIR /app

# Copiar archivos de dependencias
COPY package*.json ./

# Instalar dependencias
RUN npm ci --only=production

# Copiar código de la aplicación
COPY src/ ./src/
COPY sql/ ./sql/
COPY uploads/ ./uploads/

# Crear directorio para uploads si no existe
RUN mkdir -p uploads/contracts

# bcrypt nativo usa el pool de hilos de libuv (4 por defecto): se amplía para atender más logins en paralelo
ENV UV_THREADPOOL_SIZE=8

# Exponer puerto
EXPOSE 3000

# Comando para iniciar la aplicación
CMD ["node", "src/app.js"]

