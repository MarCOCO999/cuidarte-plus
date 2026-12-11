// Configuración sensible leída SOLO desde variables de entorno.
// Corrección INC-05 (Gitleaks) y Blocker de SonarQube en db.js:
// no existen valores por defecto en el código; si falta un secreto, la API no arranca.
require("dotenv").config();

function requerido(nombre) {
  const valor = process.env[nombre];
  if (!valor) {
    console.error(`[config] Falta la variable de entorno obligatoria ${nombre}. Revise el archivo .env (ver .env.example).`);
    process.exit(1);
  }
  return valor;
}

const JWT_SECRET = requerido("JWT_SECRET");
if (JWT_SECRET.length < 32) {
  console.error("[config] JWT_SECRET debe tener al menos 32 caracteres aleatorios.");
  process.exit(1);
}

module.exports = {
  JWT_SECRET,
  DATABASE_URL: requerido("DATABASE_URL"),
  BCRYPT_COST: 12,
  // Límite de intentos fallidos de login por IP + nombre de usuario (OWASP A07).
  LOGIN_MAX_FALLIDOS: Number(process.env.LOGIN_MAX_FALLIDOS || 5),
  LOGIN_VENTANA_MIN: Number(process.env.LOGIN_VENTANA_MIN || 15),
};
