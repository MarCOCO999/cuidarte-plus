// Bloqueo temporal ante fuerza bruta en el login (OWASP A07, OWASP API4 – consumo de recursos).
//
// - Solo cuentan los intentos FALLIDOS (contraseña incorrecta o usuario inexistente). Un login
//   correcto no consume cupo y además reinicia el contador, por lo que la carga legítima,
//   incluso muchos logins simultáneos de la misma cuenta, no se ve afectada.
//   (Se descartó express-rate-limit: cuenta las peticiones en curso, y 200 logins correctos
//   simultáneos de una cuenta superaban el límite; lo detectó la prueba de pico de JMeter.)
// - La clave es IP + nombre de usuario: probar muchas claves contra una cuenta queda limitado,
//   pero un atacante no puede bloquear a otros usuarios desde su IP.
// - Al llegar al límite, la cuenta queda bloqueada para esa IP durante la ventana (429),
//   incluso con la clave correcta, y se registra una alerta en la auditoría.
// - El contador vive en memoria: sirve para una instancia del backend. Con varias réplicas
//   habría que moverlo a Redis o a la base de datos.
const { pool } = require("../db");
const { LOGIN_MAX_FALLIDOS, LOGIN_VENTANA_MIN } = require("../config");

const VENTANA_MS = LOGIN_VENTANA_MIN * 60 * 1000;
const intentos = new Map(); // clave -> { fallidos, expira }

function clave(req) {
  return `${req.ip}|${String(req.body?.nombre_usuario || "").toLowerCase()}`;
}

function vigente(k) {
  const reg = intentos.get(k);
  if (reg && reg.expira <= Date.now()) {
    intentos.delete(k);
    return null;
  }
  return reg;
}

// Middleware: corta la petición antes de consultar la BD o calcular bcrypt si la cuenta está bloqueada.
function verificarBloqueo(req, res, next) {
  const reg = vigente(clave(req));
  if (reg && reg.fallidos >= LOGIN_MAX_FALLIDOS) {
    const segundos = Math.ceil((reg.expira - Date.now()) / 1000);
    res.set("Retry-After", String(segundos));
    return res.status(429).json({
      error: "Demasiados intentos",
      glosa: `Cuenta bloqueada temporalmente. Intente nuevamente en ${Math.ceil(segundos / 60)} minutos.`,
    });
  }
  next();
}

function registrarFallo(req) {
  const k = clave(req);
  const reg = vigente(k) || { fallidos: 0, expira: Date.now() + VENTANA_MS };
  reg.fallidos += 1;
  intentos.set(k, reg);
  if (reg.fallidos === LOGIN_MAX_FALLIDOS) {
    pool
      .query("INSERT INTO auditoria (usuario_id, accion) VALUES ($1, $2)", [
        null,
        `ALERTA_LOGIN_BLOQUEADO: ${LOGIN_MAX_FALLIDOS} intentos fallidos para "${String(req.body?.nombre_usuario || "").slice(0, 50)}" desde ${req.ip}`,
      ])
      .catch(() => {});
  }
}

function registrarExito(req) {
  intentos.delete(clave(req));
}

// Limpieza periódica para que el Map no crezca indefinidamente.
setInterval(() => {
  const ahora = Date.now();
  for (const [k, reg] of intentos) if (reg.expira <= ahora) intentos.delete(k);
}, 60 * 1000).unref();

module.exports = { verificarBloqueo, registrarFallo, registrarExito };
