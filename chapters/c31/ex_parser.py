from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel


class CityMention(BaseModel):
    city: str
    pm25: float


parser = PydanticOutputParser(pydantic_object=CityMention)
prompt = ChatPromptTemplate.from_template(
    "Extract the city and PM2.5 value.\n{format_instructions}\n\nText: {text}"
).partial(format_instructions=parser.get_format_instructions())

print(prompt.invoke({"text": "..."}).to_string()[:200])
print(parser.invoke('```json\n{"city": "Pokhara", "pm25": 41.2}\n```'))
