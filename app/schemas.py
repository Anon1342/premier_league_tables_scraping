from pydantic import BaseModel

from datetime import date

#schema for reading
class Item(BaseModel):
    Position:int
    Club: str
    Played:int
    Won:int
    Drawn:int
    Lost:int
    GF:int
    GA:int
    GD:int
    Points:int
    Form:str 
    


class Config:
        orm_mode = True