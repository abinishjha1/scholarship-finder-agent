from typing import Literal
from pathlib import Path
import json,os
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Profile(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,str_min_length=1,str_max_length=120,allow_inf_nan=False,extra="forbid")
    citizenship:str
    study:str
    degree:str
    institution:str
    year:int=Field(ge=1900,le=2100)
    scale:float=Field(gt=0,le=1000)
    gpa:float=Field(ge=0)
    moi:bool=False
    ielts:float|None=Field(default=None,ge=0,le=9,multiple_of=0.5)
    max_usd:float=Field(ge=0,le=100000)
    show_partial:bool=False
    countries:list[str]=Field(default_factory=list,max_length=100)
    target:Literal["Both","Master","PhD"]="Both"
    round:Literal["Unknown","EU","Non-EU"]="Unknown"
    slots:list[str]=["09:00","19:00"]

    @model_validator(mode="after")
    def valid(self):
        if self.gpa>self.scale or len(self.slots)!=2:
            raise ValueError("Check your GPA scale and schedule")
        return self


def save_profile(root,values):
    p=Profile.model_validate(values)
    temp=root/"profile.tmp"
    temp.write_text(p.model_dump_json(indent=2))
    os.chmod(temp,0o600)
    temp.replace(root/"profile.json")
    return p
