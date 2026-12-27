from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)

from tests.fakes import scripted

BREAKPOINTS = [
    (9.0, "Good"),
    (35.4, "Moderate"),
    (55.4, "Unhealthy for Sensitive Groups"),
    (125.4, "Unhealthy"),
    (225.4, "Very Unhealthy"),
]


def pm25_category(value: float) -> str:
    return next((name for limit, name in BREAKPOINTS if value <= limit), "Hazardous")


prompt = ChatPromptTemplate.from_template(
    "PM2.5 in {city} is {pm25} µg/m³ ({category}). Write a one-line public advisory."
)
model = scripted(
    "Kathmandu: air is unhealthy for sensitive groups; limit long outdoor exertion."
)

enrich = RunnablePassthrough.assign(
    category=RunnableLambda(lambda x: pm25_category(x["pm25"]))
)
advisory = enrich | prompt | model | StrOutputParser()
print(enrich.invoke({"city": "Kathmandu", "pm25": 38.4}))

both = RunnableParallel(inputs=enrich, advisory=advisory)
result = both.invoke({"city": "Kathmandu", "pm25": 38.4})
print(list(result))
print(result["advisory"])
