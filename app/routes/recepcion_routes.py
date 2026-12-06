from app.routes.personal_routes import crear_blueprint_personal


recepcion_bp = crear_blueprint_personal(
    nombre="recepcion",
    rol="RECEPCION",
    es_recepcion=True
)