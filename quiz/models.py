from pydantic import BaseModel, Field, field_validator


class Question(BaseModel):
    question: str = Field(max_length=300)
    options: list[str] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3)

    @field_validator("options")
    @classmethod
    def all_different(cls, options):
        if len({option.strip().lower() for option in options}) != len(options):
            raise ValueError("the four options must all be different")
        return options


class Answer(BaseModel):
    choice: int = Field(ge=0, le=3)
    reason: str = Field(max_length=300)


class HostLine(BaseModel):
    line: str = Field(max_length=300)
