from app.models.role import RoleCode
from app.schemas.common import OutputModel


class RoleRead(OutputModel):
    code: RoleCode
    label: str
