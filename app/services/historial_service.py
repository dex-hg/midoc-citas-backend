from app.repositories.historial_repository import HistorialRepository


class HistorialService:

    @staticmethod
    def listar_pagos():
        return HistorialRepository.listar_pagos()
