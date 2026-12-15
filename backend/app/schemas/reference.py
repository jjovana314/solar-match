from pydantic import BaseModel


class UsState(BaseModel):
    code: str
    name: str
