// Autenticación y autorización centralizadas, validadas en el servidor
// (NFR-SEG-4, OWASP A01). Los roles se leen desde la BD en cada petición,
// no desde el token, para que un cambio de rol tenga efecto inmediato.
const jwt = require("jsonwebtoken");
const { pool } = require("../db");
const { JWT_SECRET } = require("../config");

function getUserFromAuthHeader(req) {
  const auth = req.headers.authorization || "";
  if (!auth.startsWith("Bearer ")) return null;
  try {
    return jwt.verify(auth.substring(7), JWT_SECRET, { algorithms: ["HS256"] });
  } catch {
    return null;
  }
}

async function getRoles(usuarioId) {
  const result = await pool.query(
    `SELECT r.nombre
       FROM usuario_roles ur
       JOIN roles r ON r.id = ur.rol_id
      WHERE ur.usuario_id = $1`,
    [usuarioId]
  );
  return result.rows.map((r) => r.nombre);
}

// Exige un token válido. Deja el usuario en req.authUser.
function verifyToken(req, res, next) {
  const authUser = getUserFromAuthHeader(req);
  if (!authUser) {
    return res.status(401).json({ error: "No autorizado", glosa: "Token ausente o inválido" });
  }
  req.authUser = authUser;
  next();
}

// Exige token válido y al menos uno de los roles indicados. Deja los roles en req.userRoles.
function checkRole(allowedRoles) {
  return [
    verifyToken,
    async (req, res, next) => {
      try {
        const roles = await getRoles(req.authUser.usuarioId);
        if (!allowedRoles.some((r) => roles.includes(r))) {
          return res.status(403).json({
            error: "No autorizado",
            glosa: "No tiene permisos para realizar esta acción",
          });
        }
        req.userRoles = roles;
        next();
      } catch (err) {
        console.error(err);
        res.status(500).json({ error: "Error al verificar permisos" });
      }
    },
  ];
}

module.exports = { getUserFromAuthHeader, getRoles, verifyToken, checkRole, JWT_SECRET };
