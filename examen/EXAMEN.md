# Primer Examen Final - Arquitectura Web / CNA

## 1. Datos del estudiante

- Estudiante: Diego Castillo
- Variante seleccionada: C - JWT
- Proyecto: Healthchecks
- Rama: Primer-Final-CNA
- Fecha: 03/12/2026

## 2. Repositorio y proyecto base

Repositorio grupal del TP II:

https://github.com/alonjaz/tp-arquiweb-p2

Commit base grupal: 72f4143

Repositorio individual:

https://github.com/diegocst1/healthchecks-tp-final-diego

Rama del examen:

https://github.com/diegocst1/healthchecks-tp-final-diego/tree/Primer-Final-CNA

Commit base individual: 34dae12

La base individual incorpora los tres microservicios del TP II
(checks-svc, ping-svc y alerts-svc), los ajustes de integracion
y el monolito Healthchecks v4.0.

El desarrollo del examen se realiza sobre la rama Primer-Final-CNA,
manteniendo el historial del proyecto grupal.

## 3. Objetivo

Incorporar autenticacion centralizada mediante JWT y autorizacion
por scopes a la arquitectura de microservicios de Healthchecks,
sin modificar el codigo del monolito.

Se implementa un nuevo microservicio denominado auth-svc y se
integra con el gateway Nginx.

## 4. Arquitectura

Componentes principales:

- Healthchecks v4.0: monolito original.
- Nginx: gateway, terminacion TLS y control de acceso.
- auth-svc: emision, validacion y revocacion de JWT.
- checks-svc: gestion de checks.
- ping-svc: recepcion y procesamiento de pings.
- alerts-svc: servicio de alertas del TP II.
- PostgreSQL: base de datos compartida de Healthchecks.
- SQLite: almacenamiento de clientes y tokens revocados.

El gateway consulta a auth-svc antes de enviar una solicitud
protegida a checks-svc o ping-svc.

No se aplica cache de autorizacion.

## 5. Requisitos implementados

### R1 - Emision de JWT

- Autenticacion mediante client_id y client_secret.
- Secretos almacenados mediante bcrypt.
- Firma JWT mediante HS256.
- Vigencia de 900 segundos.
- Claims obligatorios: sub, scope, iat, exp y jti.

Endpoint:

POST /v2/auth/token

### R2 - Proteccion de endpoints

Las rutas /v2/* requieren JWT, excepto el endpoint de emision
de tokens.

Tambien se protegen las rutas originales /api/v3/checks/
y /ping/ utilizadas por los microservicios.

Los tokens ausentes, expirados, manipulados, revocados o
con algoritmo no permitido se rechazan con HTTP 401.

Respuesta:

{"detail":"invalid_token"}

Cabecera:

WWW-Authenticate: Bearer

Las rutas protegidas requieren HTTPS.

### R3 - Politica fail-closed

Cuando auth-svc no esta disponible, las solicitudes protegidas
se rechazan con HTTP 503.

Respuesta:

{"detail":"auth_service_unavailable"}

El monolito permanece disponible.

No se utiliza cache, por lo que no existe una ventana de
autorizacion basada en decisiones almacenadas.

### R4 - Scopes y revocacion

Se configuraron tres clientes:

| Cliente | Scopes |
|---|---|
| reader | checks:read |
| editor | checks:read, checks:write |
| admin | checks:read, checks:write, checks:delete, ping:write |

Los permisos insuficientes se rechazan con HTTP 403.

Respuesta:

{"detail":"insufficient_scope"}

Endpoint de revocacion:

POST /v2/auth/revoke

Cuerpo:

{"jti":"identificador-del-token"}

Cada cliente puede revocar su propio token.

El identificador jti se almacena en SQLite y se verifica
en cada solicitud posterior.

### R5 - Observabilidad

Metricas Prometheus:

- auth_requests_total{result}
- auth_tokens_issued_total

Endpoint:

GET /auth/metrics

Los logs estructurados en JSON incluyen:

- timestamp
- service
- result
- client_id
- jti

No se registran los JWT completos ni los secretos de clientes.

## 6. Ejecucion de las pruebas

Requisitos:

- Docker.
- Docker Compose.
- Python 3.12.
- Make.
- OpenSSL.

Clonar el repositorio:

    git clone -b Primer-Final-CNA https://github.com/diegocst1/healthchecks-tp-final-diego.git
    cd healthchecks-tp-final-diego

Ejecutar pruebas unitarias y de contrato:

    make examen-test

Las pruebas se ejecutan dentro de un contenedor sin acceso
a la red externa.

Ejecutar pruebas de extremo a extremo:

    make examen-e2e

Ejecutar la verificacion completa:

    make examen-verify

Eliminar el entorno temporal:

    make examen-down

El entorno de pruebas utiliza credenciales ficticias y una
base PostgreSQL independiente.

No requiere acceso a la VM ni a la base de datos real.

Se ejecutan auth-svc, checks-svc, ping-svc, Nginx y PostgreSQL
reales. Unicamente el monolito se sustituye por un stub.

## 7. Pruebas automatizadas

| Prueba | Escenario | Resultado local |
|---|---|---|
| T1 | JWT valido y ausencia de JWT | Aprobado |
| T2 | JWT expirado, manipulado y sin firma | Aprobado |
| T3 | Caida de auth-svc y disponibilidad del monolito | Aprobado |
| T4 | Scopes insuficientes y revocacion | Aprobado |

Tambien se incluyen pruebas de persistencia en PostgreSQL,
logs JSON, proteccion de rutas originales, rutas sin barra
final y obligatoriedad de HTTPS.

Resultado de la ejecucion completa:

- 17 pruebas unitarias y de contrato aprobadas.
- 24 pruebas E2E aprobadas.
- Total: 41 pruebas aprobadas.
- R1, R2, R3, R4 y R5: PASS.

## 8. Integracion continua

Workflow:

.github/workflows/examen.yml

El workflow se ejecuta con cada push a Primer-Final-CNA.

Genera el artefacto resultados-examen, que contiene:

- unitarias.xml
- e2e.xml
- verificacion.json

Los reportes XML utilizan el formato JUnit.

El archivo verificacion.json contiene el resultado individual
de los requisitos R1 a R5.

GitHub Actions:

https://github.com/diegocst1/healthchecks-tp-final-diego/actions

## 9. Evidencias de ejecucion E1

Las pruebas de integracion se realizaron utilizando la VM
de Healthchecks, con solicitudes HTTPS al gateway real.

Resultados obtenidos:

| Medicion | Resultado |
|---|---|
| Solicitudes con JWT para medicion de latencia | 100 |
| Solicitudes sin validacion JWT para comparacion | 100 |
| HTTP 200 en ambas mediciones | 100% |
| Latencia p95 con JWT | 71.14 ms |
| Latencia p95 sin JWT | 76.91 ms |
| Latencia media con JWT | 40.63 ms |
| Latencia media sin JWT | 37.79 ms |
| Revocacion en entorno integrado | 140 ms |
| Revocacion en ultima prueba CI local | 35 ms |
| Duracion de prueba de caida | 62 segundos |
| Solicitudes protegidas exitosas durante la caida | 0 |
| Disponibilidad del monolito durante la caida | HTTP 200 |
| Recuperacion observada de auth-svc | Aproximadamente 1.53 s |

La medicion sin validacion JWT utilizo un gateway temporal
de acceso restringido, eliminado al finalizar la prueba.

Las diferencias de latencia estan sujetas a la variabilidad
del entorno de ejecucion. Un p95 inferior con JWT no implica
que la autenticacion reduzca la latencia.

La medicion de recuperacion es aproximada, debido al intervalo
de sondeo y al uso de relojes de dos equipos.

Las evidencias se encuentran en examen/evidencias/.

## 10. Documentacion de arquitectura

- ADR-011: adr/ADR-011.md
- Contrato OpenAPI: contratos/gateway.openapi.yaml
- Diagrama de revocacion: diagramas/revocacion-jwt.mmd

El contrato utiliza OpenAPI 3.1.0 y define los mecanismos
BearerAuth y ApiKeyAuth.

Los scopes requeridos se documentan mediante la extension
x-required-scopes.

El contrato fue validado con openapi-spec-validator.

## 11. Decisiones y limitaciones

- Se mantiene intacto el codigo del monolito.
- Se utiliza autenticacion JWT centralizada en auth-svc.
- Se conserva X-Api-Key para identificar el proyecto en checks-svc.
- La emision de JWT utiliza credenciales JSON de cliente;
  no se implementa un servidor OAuth2 completo.
- La revocacion se limita al propio token del cliente.
- No se utiliza cache de autorizacion.
- SQLite se utiliza para clientes y tokens revocados.
- El despliegue no contempla multiples replicas de auth-svc.
- Los JWT no se vinculan directamente a un proyecto.
- El certificado TLS del entorno de pruebas es autofirmado.
- Los clientes deben utilizar directamente HTTPS.
- El monolito se sustituye por un stub solamente en las pruebas CI.
- Las credenciales reales no forman parte del repositorio.
- alerts-svc conserva su funcionamiento previo y no forma parte
  de las nuevas operaciones protegidas mediante JWT.

Las decisiones arquitectonicas y alternativas descartadas
se detallan en el ADR-011.
