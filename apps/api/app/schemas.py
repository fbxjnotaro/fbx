# -*- encoding: utf-8 -*-
"""
Copyright (c) 2023 - present fbxapi.com
"""

from pydantic import BaseModel

class ProductBase(BaseModel):
    name: str
    price: int
    currency: str
    info: str
    short_description: str
    full_description: str
    

class Product(ProductBase):
    slug: str
    class Config:
        orm_mode = True

class Event(ProductBase):
    slug: str
    limit: int
    # event fields to be added

