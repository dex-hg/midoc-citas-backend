from app.routes.personal_routes import crear_blueprint_personal


promotor_bp = crear_blueprint_personal(
    nombre="promotor",
    rol="PROMOTOR_BCP"
)