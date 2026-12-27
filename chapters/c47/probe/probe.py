import os
os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"]="YES"
from deepeval.models import DeepEvalBaseLLM
from deepeval.metrics import FaithfulnessMetric, AnswerRelevancyMetric, GEval, ToolCorrectnessMetric
from deepeval.test_case import LLMTestCase, SingleTurnParams, ToolCall
class Rec(DeepEvalBaseLLM):
    def __init__(self): super().__init__("rec")
    def load_model(self): return self
    def get_model_name(self): return "rec"
    def generate(self, prompt, schema=None, **kw):
        print("=====", schema.__name__ if schema else None, kw.keys()); print(prompt[-1500:])
        name = schema.__name__
        data = {"Claims":{"claims":["a"]},"Truths":{"truths":["t"]},"Verdicts":{"verdicts":[{"verdict":"yes"}]},
          "FaithfulnessScoreReason":{"reason":"r"},"Statements":{"statements":["s"]},"AnswerRelevancyScoreReason":{"reason":"r"},
          "Steps":{"steps":["x"]},"ReasonScore":{"reason":"r","score":7},"ToolSelectionScore":{"score":1.0,"reason":"r"}}[name]
        return schema(**data)
    async def a_generate(self, prompt, schema=None, **kw): return self.generate(prompt, schema, **kw)
m=Rec()
tc=LLMTestCase(input="How many leave days?", actual_output="Employees get 18 days. Carry over 12.", retrieval_context=["Employees get 18 working days of annual leave."], expected_output="18 days", tools_called=[ToolCall(name="search_docs")], expected_tools=[ToolCall(name="search_docs")])
for met in [FaithfulnessMetric(model=m, async_mode=False), AnswerRelevancyMetric(model=m, async_mode=False),
            GEval(name="Correctness", criteria="Is it correct vs expected?", evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT], model=m, async_mode=False),
            ToolCorrectnessMetric(model=m, async_mode=False)]:
    met.measure(tc); print(">>>", type(met).__name__, met.score, met.reason)
