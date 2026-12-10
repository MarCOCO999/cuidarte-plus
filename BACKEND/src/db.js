const { Pool } = require("pg");
const { DATABASE_URL } = require("./config");

// La cadena de conexión (con su contraseña) se obtiene solo del entorno.
const pool = new Pool({ connectionString: DATABASE_URL });

module.exports = { pool };
