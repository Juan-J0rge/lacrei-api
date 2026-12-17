from rest_framework.permissions import IsAuthenticated


class IsAuthenticatedAndStaffToDelete(IsAuthenticated):
    """Exige autenticação (401). Somente a equipe (is_staff) pode excluir (403)."""

    message = "Apenas pessoas da equipe podem excluir registros."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method != "DELETE" or request.user.is_staff
