from sqlalchemy import Column, Integer, Float, String,Date
from .database import Base

from datetime import date


class Item(Base): #This allows SQLAlchemy to track the class and map it to a table in the database.
    __tablename__ = 'pl_season_2023_24'
    Position = Column(Integer, primary_key=True)
    Club = Column(String)
    Played = Column(Integer)
    Won = Column(Integer)
    Drawn = Column(Integer)
    Lost = Column(Integer)
    GF = Column(Integer)
    GA = Column(Integer)
    GD = Column(Integer)
    Points = Column(Integer)
    Form = Column(String)
   